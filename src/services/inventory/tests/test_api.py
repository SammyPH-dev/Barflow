"""
Inventory API Tests Module

This module tests the HTTP routes of the inventory service: roles, status codes,
JSON responses and commit / rollback of the changes.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

import unittest
import warnings
from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SAWarning
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from services.inventory.database_connection import get_session
from services.inventory.models import Base, Ingredient, MesureUnit, SupplierOrder
from services.inventory.routers import router

warnings.simplefilter('ignore', SAWarning)

URL = '/api/v1/inventory'
MANAGER = {'X-User-Id': '1', 'X-User-Role': 'manager'}
EMPLOYEE = {'X-User-Id': '2', 'X-User-Role': 'employee'}


class ApiTests(unittest.TestCase):
    def setUp(self):
        # StaticPool: every request uses the same in-memory database
        self.engine = create_engine(
            'sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.factory = sessionmaker(self.engine, expire_on_commit=False)

        def test_session():
            with self.factory() as session:
                yield session

        app = FastAPI()
        app.include_router(router)
        # the routes use the test database instead of MariaDB
        app.dependency_overrides[get_session] = test_session
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def add_ingredient(self, name, mesure_unit=MesureUnit.ML, package_size='1', package_price='0.05',
                       reorder_threshold=0, shelf_life_days=None):
        # V1 has no route to create an ingredient: it is added to the test database directly
        with self.factory() as session:
            ingredient = Ingredient(_name=name, _mesure_unit=mesure_unit, _reorder_threshold=reorder_threshold,
                                    _shelf_life_days=shelf_life_days, _package_size=Decimal(package_size),
                                    _package_price=Decimal(package_price))
            session.add(ingredient)
            session.commit()
            return ingredient._id

    def seed_vodka(self, quantity='500'):
        # packages of 1 ml at 0.05 $, so the test can receive any quantity of ml
        ingredient_id = self.add_ingredient('Vodka', reorder_threshold=100)
        # every restock is a supplier order (one lot per line)
        self.client.post(f'{URL}/supplier-orders', headers=MANAGER, json={
            'lines': [{'ingredient_id': ingredient_id, 'packages': int(quantity)}]})
        return ingredient_id

    def stock_of(self, ingredient_id):
        stock = self.client.get(f'{URL}/stock', headers=EMPLOYEE).json()['stock']
        return next(level for level in stock if level['ingredient_id'] == ingredient_id)

    def usable(self, ingredient_id):
        return self.stock_of(ingredient_id)['usable_quantity']

    def test_requires_authentication(self):
        self.assertEqual(self.client.get(f'{URL}/stock').status_code, 401)
        bad_role = {'X-User-Id': '1', 'X-User-Role': 'X'}
        self.assertEqual(self.client.get(f'{URL}/stock', headers=bad_role).status_code, 401)
        # the API Gateway always sends the role in lowercase
        uppercase = {'X-User-Id': '1', 'X-User-Role': 'MANAGER'}
        self.assertEqual(self.client.get(f'{URL}/stock', headers=uppercase).status_code, 401)

    def test_employee_cannot_use_manager_endpoints(self):
        for method, url, body in [
            ('post', '/supplier-orders', {'lines': []}),
        ]:
            response = getattr(self.client, method)(
                URL + url, headers=EMPLOYEE, **({'json': body} if body else {}))
            self.assertEqual(response.status_code, 403, url)

    def test_employee_can_read_stock_and_ingredients(self):
        ingredient_id = self.seed_vodka()
        response = self.client.get(f'{URL}/stock', headers=EMPLOYEE)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.usable(ingredient_id), '500.000')  # text, never a float
        ingredients = self.client.get(f'{URL}/ingredients', headers=EMPLOYEE).json()['ingredients']
        self.assertEqual([i['name'] for i in ingredients], ['Vodka'])
        # the package and its price are sent as text: the size with 3 decimals, the price with 2
        self.assertEqual((ingredients[0]['package_size'], ingredients[0]['package_price']), ('1.000', '0.05'))

    def test_add_then_remove_item_over_http(self):
        ingredient_id = self.seed_vodka()
        body = {'order_id': 1, 'button_press_id': 'd1',
                'items': [{'ingredient_id': ingredient_id, 'quantity': '450'}]}
        response = self.client.post(f'{URL}/deductions', headers=EMPLOYEE, json=body)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertEqual(len(response.json()['alerts']), 1)  # 50 < threshold 100
        self.assertEqual(self.usable(ingredient_id), '50.000')

        response = self.client.post(f'{URL}/returns', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'r1',
            'items': [{'ingredient_id': ingredient_id, 'quantity': '450'}]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.usable(ingredient_id), '500.000')

        # removing it a second time: the order no longer holds that vodka
        again = self.client.post(f'{URL}/returns', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'r2',
            'items': [{'ingredient_id': ingredient_id, 'quantity': '450'}]})
        self.assertEqual(again.status_code, 409)

    def test_shortage_returns_200_success_false_and_changes_nothing(self):
        ingredient_id = self.seed_vodka('100')
        response = self.client.post(f'{URL}/deductions', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'd1',
            'items': [{'ingredient_id': ingredient_id, 'quantity': '101'}]})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['success'])
        self.assertEqual(response.json()['shortages'][0]['available'], '100.000')
        self.assertEqual(self.usable(ingredient_id), '100.000')

    def test_error_codes(self):
        ingredient_id = self.seed_vodka('10')
        too_much = self.client.post(f'{URL}/returns', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'r1',
            'items': [{'ingredient_id': ingredient_id, 'quantity': '1'}]})
        self.assertEqual(too_much.status_code, 409)  # the order took nothing
        self.assertEqual(list(too_much.json()), ['detail'])  # {"detail": "message"} only
        unknown = self.client.post(f'{URL}/deductions', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'd1',
            'items': [{'ingredient_id': 999, 'quantity': '1'}]})
        self.assertEqual(unknown.status_code, 404)
        negative = self.client.post(f'{URL}/deductions', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'k',
            'items': [{'ingredient_id': ingredient_id, 'quantity': '-1'}]})
        self.assertEqual(negative.status_code, 422)

    def test_failed_request_changes_nothing(self):
        ingredient_id = self.seed_vodka('10')
        # the second ingredient is unknown: the whole deduction is refused, the vodka is not deducted
        response = self.client.post(f'{URL}/deductions', headers=EMPLOYEE, json={
            'order_id': 1, 'button_press_id': 'd1',
            'items': [{'ingredient_id': ingredient_id, 'quantity': '5'},
                      {'ingredient_id': 999, 'quantity': '1'}]})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.usable(ingredient_id), '10.000')

    def test_supplier_order_is_received_immediately(self):
        vodka_id = self.seed_vodka('10')
        lime_id = self.add_ingredient('Lime', mesure_unit=MesureUnit.UNIT, package_price='0.35',
                                      shelf_life_days=10)

        response = self.client.post(f'{URL}/supplier-orders', headers=MANAGER, json={
            'lines': [
                {'ingredient_id': vodka_id, 'packages': 700},
                {'ingredient_id': lime_id, 'packages': 24},
            ]})
        self.assertEqual(response.status_code, 201)
        order = response.json()
        self.assertEqual(order['total'], '43.40')  # 35.00 + 8.40
        # the unit price keeps its 6 decimals in the JSON, the total is rounded to the cent
        prices = {line['ingredient_id']: line['unit_price'] for line in order['lines']}
        self.assertEqual(prices, {vodka_id: '0.050000', lime_id: '0.350000'})
        self.assertEqual(order['placed_by'], 1)
        self.assertEqual(order['status'], 'RECEIVED')
        self.assertNotIn('supplier_id', order)
        # one lot for each line
        lot_ids = [line['lot_stock_id'] for line in order['lines']]
        self.assertEqual(len(set(lot_ids)), 2)
        self.assertNotIn(None, lot_ids)
        # the stock went up right away
        self.assertEqual(self.usable(vodka_id), '710.000')
        self.assertEqual(self.usable(lime_id), '24.000')
        # the expiry date of the lime is the order day + its shelf life
        self.assertEqual(self.stock_of(lime_id)['next_expiry'], (date.today() + timedelta(days=10)).isoformat())

    def test_failed_supplier_order_changes_nothing(self):
        vodka_id = self.seed_vodka('10')
        # second line is refused (unknown ingredient): the first line must not be added either
        response = self.client.post(f'{URL}/supplier-orders', headers=MANAGER, json={
            'lines': [
                {'ingredient_id': vodka_id, 'packages': 700},
                {'ingredient_id': 999, 'packages': 5},
            ]})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.usable(vodka_id), '10.000')
        # only the order placed by seed_vodka() exists
        with self.factory() as session:
            self.assertEqual(session.query(SupplierOrder).count(), 1)

    def test_supplier_order_needs_at_least_one_line(self):
        response = self.client.post(f'{URL}/supplier-orders', headers=MANAGER, json={'lines': []})
        self.assertEqual(response.status_code, 422)

    def test_supplier_order_prices_come_from_the_ingredient(self):
        rum_id = self.add_ingredient('Rum', package_size='750', package_price='28.00')
        # a price sent by the client is ignored
        response = self.client.post(f'{URL}/supplier-orders', headers=MANAGER, json={
            'lines': [{'ingredient_id': rum_id, 'packages': 2, 'unit_price': '0.01'}]})
        self.assertEqual(response.status_code, 201)
        line = response.json()['lines'][0]
        self.assertEqual((line['quantity'], line['unit_price']), ('1500.000', '0.037333'))
        self.assertEqual(response.json()['total'], '56.00')
        self.assertEqual(self.usable(rum_id), '1500.000')


if __name__ == '__main__':
    unittest.main()
