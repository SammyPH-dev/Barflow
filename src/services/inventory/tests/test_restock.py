"""
Restock Unit Tests Module

This module tests the supplier orders (orders to refill the inventory, not client orders)
and the reception of stock, with an in-memory SQLite database.

For now, a supplier order is received immediately when it is placed.
A supplier order is made of whole packages: the quantity and the prices come from the ingredient.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

import unittest
from datetime import timedelta
from decimal import Decimal as D

from pydantic import ValidationError
from sqlalchemy import select

from services.inventory.default_ingredients import default_ingredients_if_db_empty
from services.inventory.models import (
    Ingredient, LotStock, MesureUnit, MovementType, StockMovement, SupplierOrder,
    SupplierOrderStatus,
)
from services.inventory.schemas.supplier_order import SupplierOrderDbSchema, SupplierOrderLineDbSchema
from services.inventory.services import stock_service, supplier_order_service
from services.inventory.services.errors import NotFoundError

from .test_service import TODAY, InventoryTestCase


class RestockTests(InventoryTestCase):
    # base class: vodka = 750 ml bottles at 27.00 $ (never expires), lime = boxes of 30 at 10.00 $

    def setUp(self):
        super().setUp()
        # lime lasts 14 days
        self.lime._shelf_life_days = 14
        self.s.flush()

    def ingredient(self, name, package_size, package_price, mesure_unit=MesureUnit.ML, shelf_life_days=None):
        ingredient = Ingredient(_name=name, _mesure_unit=mesure_unit, _shelf_life_days=shelf_life_days,
                                _package_size=D(package_size), _package_price=D(package_price))
        self.s.add(ingredient)
        self.s.flush()
        return ingredient

    def order(self, *lines):
        """order((ingredient_id, packages), ...) -> placed order."""
        data = SupplierOrderDbSchema(
            lines=[SupplierOrderLineDbSchema(ingredient_id=line[0], packages=line[1]) for line in lines],
        )
        return supplier_order_service.create_order(self.s, data, manager_id=1, today=TODAY)

    def usable(self, ingredient):
        return stock_service.get_stock_level(self.s, ingredient._id, TODAY)['usable_quantity']

    def test_quantity_is_packages_times_package_size(self):
        # 2 bottles of 750 ml, 3 boxes of 30 limes
        order = self.order((self.vodka._id, 2), (self.lime._id, 3))
        self.assertEqual(self.usable(self.vodka), D('1500'))
        self.assertEqual(self.usable(self.lime), D('90'))
        # the lines are sorted by ingredient name: Lime, Vodka
        self.assertEqual([line._quantity for line in order._lines], [D('90'), D('1500')])

    def test_total_is_packages_times_package_price(self):
        # 2 x 27.00 + 3 x 10.00
        order = self.order((self.vodka._id, 2), (self.lime._id, 3))
        self.assertEqual(order._total, D('84.00'))

    def test_unit_price_is_package_price_divided_by_size_with_6_decimals(self):
        # 27.00 $ / 750 ml = 0.036 $/ml, 10.00 $ / 30 limes = 0.333333 $/lime
        order = self.order((self.vodka._id, 1), (self.lime._id, 1))
        self.assertEqual([line._unit_price for line in order._lines], [D('0.333333'), D('0.036000')])

    def test_total_uses_the_package_price_not_the_rounded_unit_price(self):
        # 14.00 $ / 750 ml = 0.018667 $/ml (rounded). 100 bottles = 75 000 ml:
        # with the rounded unit price the total would be 1400.03 $, it must stay exactly 1400.00 $
        syrup = self.ingredient('Syrup', '750', '14.00')
        order = self.order((syrup._id, 100))
        self.assertEqual(order._lines[0]._unit_price, D('0.018667'))
        self.assertEqual(order._total, D('1400.00'))

    def test_the_price_cannot_be_sent_by_the_client(self):
        # only the number of packages is read, an extra unit_price is ignored
        line = SupplierOrderLineDbSchema(ingredient_id=self.vodka._id, packages=1, unit_price='0.01')
        self.assertFalse(hasattr(line, 'unit_price'))

    def test_packages_must_be_a_whole_number_above_zero(self):
        for packages in (0, -1, 1.5):
            with self.assertRaises(ValidationError):
                SupplierOrderLineDbSchema(ingredient_id=self.vodka._id, packages=packages)

    def test_order_is_received_immediately(self):
        order = self.order((self.vodka._id, 1))
        self.assertEqual(order._status, SupplierOrderStatus.RECEIVED)
        self.assertEqual(order._placed_by, 1)
        line = order._lines[0]
        self.assertIsNotNone(line._lot_stock_id)
        self.assertEqual(self.usable(self.vodka), D('750'))

        lot = self.s.get(LotStock, line._lot_stock_id)
        self.assertEqual((lot._ingredient_id, lot._reception_date, lot._exp_date),
                         (self.vodka._id, TODAY, None))
        movement = self.s.query(StockMovement).one()
        self.assertEqual((movement._type, movement._quantity_change, movement._user_id),
                         (MovementType.RESTOCK, D('750'), 1))

    def test_each_line_becomes_its_own_lot(self):
        order = self.order((self.vodka._id, 1), (self.lime._id, 1))
        lot_ids = [line._lot_stock_id for line in order._lines]
        self.assertEqual(len(set(lot_ids)), 2)
        self.assertEqual(self.s.query(LotStock).count(), 2)

    def test_three_item_types_make_three_lots(self):
        # 3 rum, 3 maple syrup, 15 limes: one lot for each item type
        rum = self.ingredient('Rum', '1', '14.00', MesureUnit.UNIT)
        syrup = self.ingredient('Maple syrup', '1', '9.00', MesureUnit.UNIT)
        single_lime = self.ingredient('Single lime', '1', '0.35', MesureUnit.UNIT)
        order = self.order((rum._id, 3), (syrup._id, 3), (single_lime._id, 15))
        lots = [self.s.get(LotStock, line._lot_stock_id) for line in order._lines]
        # the lines are sorted by ingredient name: Maple syrup, Rum, Single lime
        self.assertEqual([(lot._ingredient_id, lot._quantity) for lot in lots],
                         [(syrup._id, D('3')), (rum._id, D('3')), (single_lime._id, D('15'))])
        self.assertEqual(self.s.query(LotStock).count(), 3)
        self.assertEqual(order._total, D('74.25'))  # 42.00 + 27.00 + 5.25

    def test_order_can_have_many_lines(self):
        ingredients = [self.ingredient(f'Ingredient {i}', '1000', '1.00') for i in range(25)]
        order = self.order(*[(ingredient._id, 10) for ingredient in ingredients])
        self.assertEqual(len(order._lines), 25)
        self.assertEqual(self.s.query(LotStock).count(), 25)
        self.assertEqual(order._total, D('250.00'))

    def test_second_order_adds_a_new_lot(self):
        self.order((self.vodka._id, 1))
        self.order((self.vodka._id, 2))
        self.assertEqual(self.s.query(LotStock).count(), 2)
        self.assertEqual(self.usable(self.vodka), D('2250'))

    def test_unknown_ingredient(self):
        with self.assertRaises(NotFoundError):
            self.order((999, 1))
        self.assertEqual(self.s.query(SupplierOrder).count(), 0)

    def test_exp_date_is_order_day_plus_shelf_life(self):
        milk = self.ingredient('Milk', '2000', '5.50', shelf_life_days=7)
        order = self.order((milk._id, 1), (self.lime._id, 1), (self.vodka._id, 1))
        lots = [self.s.get(LotStock, line._lot_stock_id) for line in order._lines]
        # the lines are sorted by ingredient name: Lime, Milk, Vodka
        self.assertEqual([lot._exp_date for lot in lots],
                         [TODAY + timedelta(days=14), TODAY + timedelta(days=7), None])

    def test_lines_are_sorted_by_ingredient_name(self):
        apple = self.ingredient('apple juice', '1000', '4.00')
        order = self.order((self.vodka._id, 1), (self.lime._id, 1), (apple._id, 1))
        # the lowercase name is still sorted first
        self.assertEqual([line._ingredient_id for line in order._lines],
                         [apple._id, self.lime._id, self.vodka._id])

        # the order read back from the database keeps the same order
        self.s.expire_all()
        reloaded = supplier_order_service.get_order(self.s, order._id)
        self.assertEqual([line._ingredient_id for line in reloaded._lines],
                         [apple._id, self.lime._id, self.vodka._id])

    def test_lot_is_expired_once_its_shelf_life_is_over(self):
        self.order((self.lime._id, 1))
        last_day = TODAY + timedelta(days=14)
        self.assertEqual(stock_service.get_stock_level(self.s, self.lime._id, last_day)['usable_quantity'], D('30'))
        after = last_day + timedelta(days=1)
        self.assertEqual(stock_service.get_stock_level(self.s, self.lime._id, after)['usable_quantity'], 0)

    def test_get_order_and_list_newest_first(self):
        first = self.order((self.vodka._id, 1))
        second = self.order((self.lime._id, 1))
        self.assertEqual(supplier_order_service.get_order(self.s, first._id)._id, first._id)
        self.assertEqual([o._id for o in supplier_order_service.get_all_orders(self.s)],
                         [second._id, first._id])
        with self.assertRaises(NotFoundError):
            supplier_order_service.get_order(self.s, 999)


class DefaultIngredientsTests(InventoryTestCase):
    def test_default_ingredients_are_added_only_to_an_empty_table(self):
        # the base class already added 2 ingredients, so nothing is added
        default_ingredients_if_db_empty(self.s)
        self.assertEqual(self.s.query(Ingredient).count(), 2)

        self.s.query(Ingredient).delete()
        default_ingredients_if_db_empty(self.s)
        count = self.s.query(Ingredient).count()
        self.assertGreater(count, 0)
        default_ingredients_if_db_empty(self.s)  # a second call changes nothing
        self.assertEqual(self.s.query(Ingredient).count(), count)

    def test_default_ingredients_have_a_shelf_life_where_it_makes_sense(self):
        self.s.query(Ingredient).delete()
        default_ingredients_if_db_empty(self.s)
        milk = self.s.scalars(select(Ingredient).where(Ingredient._name == 'Lait')).one()
        self.assertEqual(milk._shelf_life_days, 7)
        rum = self.s.scalars(select(Ingredient).where(Ingredient._name == 'Rhum')).one()
        self.assertIsNone(rum._shelf_life_days)

    def test_every_default_ingredient_has_a_package_and_a_price(self):
        self.s.query(Ingredient).delete()
        default_ingredients_if_db_empty(self.s)
        for ingredient in self.s.scalars(select(Ingredient)):
            self.assertGreater(ingredient._package_size, 0, ingredient._name)
            self.assertGreater(ingredient._package_price, 0, ingredient._name)
        rum = self.s.scalars(select(Ingredient).where(Ingredient._name == 'Rhum')).one()
        self.assertEqual((rum._package_size, rum._package_price), (D('750'), D('28.00')))


if __name__ == '__main__':
    unittest.main()
