"""
Database Connection Tests Module

This module tests the startup setup of the inventory database (init_database):
creation of the tables, default ingredients, and the error when DATABASE_URL is missing.
A temporary SQLite file is used instead of the real database.

Author: Zacchary Bedard-Chenier
Date: 01/12/2026
Version: 1.0
"""

import os
import shutil
import tempfile
import unittest
import warnings
from decimal import Decimal
from unittest.mock import patch

from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.exc import SAWarning
from sqlalchemy.orm import Session

from services.inventory import database_connection
from services.inventory.models import Base, Ingredient, MesureUnit

warnings.simplefilter('ignore', SAWarning)

TABLES = {'ingredient', 'lot_stock', 'stock_movement', 'supplier_order', 'ligne_supplier_order'}


class InitDatabaseTests(unittest.TestCase):
    def setUp(self):
        # init_database() keeps the connection in module variables: each test starts without one
        database_connection.engine = None
        database_connection.SessionLocal = None

        self.folder = tempfile.mkdtemp()
        self.url = 'sqlite:///' + os.path.join(self.folder, 'inventory.db')

    def tearDown(self):
        # the file must be closed before it can be deleted (Windows)
        if database_connection.engine is not None:
            database_connection.engine.dispose()
        database_connection.engine = None
        database_connection.SessionLocal = None
        shutil.rmtree(self.folder, ignore_errors=True)

    def init(self):
        with patch.dict(os.environ, {'DATABASE_URL': self.url}):
            database_connection.init_database()

    def count_ingredients(self):
        with database_connection.SessionLocal() as session:
            return session.scalar(select(func.count()).select_from(Ingredient))

    def test_creates_the_tables_and_the_default_ingredients(self):
        self.init()
        self.assertTrue(TABLES <= set(inspect(database_connection.engine).get_table_names()))
        self.assertGreater(self.count_ingredients(), 0)

    def test_second_call_duplicates_nothing(self):
        self.init()
        first_count = self.count_ingredients()

        # like a restart of the service: new connection, same database
        database_connection.engine.dispose()
        database_connection.engine = None
        database_connection.SessionLocal = None
        self.init()

        self.assertEqual(self.count_ingredients(), first_count)

    def test_no_default_ingredients_if_the_table_has_data(self):
        # the database already has one ingredient before the service starts
        engine = create_engine(self.url)
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            session.add(Ingredient(_name='House syrup', _mesure_unit=MesureUnit.ML,
                                   _package_size=Decimal('1000'), _package_price=Decimal('8.00')))
            session.commit()
        engine.dispose()

        self.init()
        self.assertEqual(self.count_ingredients(), 1)

    def test_missing_database_url(self):
        environment = {key: value for key, value in os.environ.items()
                       if key != 'DATABASE_URL'}
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaises(RuntimeError) as error:
                database_connection.init_database()

        self.assertIn('DATABASE_URL', str(error.exception))
        self.assertNotIn('://', str(error.exception))  # never shows a URL
        self.assertIsNone(database_connection.SessionLocal)


if __name__ == '__main__':
    unittest.main()
