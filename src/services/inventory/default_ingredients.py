"""
Default Ingredients Module

This module fills the ingredient table with some pre made ingredients.

Each ingredient has a shelf life (in days).
When a supplier order is passed, the expiry date of its lot is the order day + the shelf life.
No shelf life means the ingredient never expires (ex: a sealed bottle of alcohol).

Each ingredient also has the package sold by the supplier (size in the unit of the ingredient)
and its price. A supplier order is made of whole packages.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

from decimal import Decimal

from sqlalchemy import func, select

from .models import Ingredient, MesureUnit


def default_ingredients_if_db_empty(session):
    """
    Inserts the default ingredients if the ingredient table is currently empty.
    The shelf lives, reorder thresholds, package sizes and prices are starting values,
    they can be updated later with PATCH /ingredients/{id}.
    """
    ingredient_count = session.execute(
        select(func.count()).select_from(Ingredient)
    ).scalar()

    if ingredient_count > 0:
        return

    ingredients_data = [

        # name, unit, reorder threshold, shelf life in days (None = never expires),
        # package size (in the unit of the ingredient), package price ($, as text to stay exact)

        # spirits and liqueurs (ml): 750 ml bottles, vermouth in 1 L bottles
        ("Rhum", MesureUnit.ML, 750, None, 750, "28.00"),
        ("Vodka", MesureUnit.ML, 750, None, 750, "27.00"),
        ("Gin", MesureUnit.ML, 750, None, 750, "32.00"),
        ("Whisky", MesureUnit.ML, 750, None, 750, "35.00"),
        ("Tequila", MesureUnit.ML, 750, None, 750, "38.00"),
        ("Triple sec", MesureUnit.ML, 500, None, 750, "25.00"),
        ("Vermouth", MesureUnit.ML, 500, 90, 1000, "18.00"),

        # syrups (ml)
        ("Sirop de cerise", MesureUnit.ML, 500, 180, 1000, "12.00"),
        ("Sirop d'érable", MesureUnit.ML, 500, 180, 540, "14.00"),
        ("Sirop simple", MesureUnit.ML, 500, 30, 1000, "8.00"),

        # juices, dairy and mixers (ml)
        ("Jus de lime", MesureUnit.ML, 500, 3, 1000, "9.00"),
        ("Jus de citron", MesureUnit.ML, 500, 3, 1000, "8.00"),
        ("Jus de canneberge", MesureUnit.ML, 1000, 14, 1890, "6.00"),
        ("Lait", MesureUnit.ML, 1000, 7, 2000, "5.50"),
        ("Crème", MesureUnit.ML, 500, 10, 1000, "6.50"),
        ("Eau gazeuse", MesureUnit.ML, 2000, 180, 2000, "3.00"),
        ("Eau tonique", MesureUnit.ML, 2000, 180, 2000, "3.50"),
        ("Ginger beer", MesureUnit.ML, 2000, 120, 2000, "6.00"),

        # fresh produce (units, sold by the box) and dry goods (g)
        ("Lime", MesureUnit.UNIT, 10, 14, 30, "10.00"),
        ("Citron", MesureUnit.UNIT, 10, 14, 30, "12.00"),
        ("Orange", MesureUnit.UNIT, 6, 14, 24, "15.00"),
        ("Cerise au marasquin", MesureUnit.UNIT, 20, 365, 100, "9.00"),
        ("Menthe fraîche", MesureUnit.G, 50, 5, 100, "4.00"),
        ("Sucre", MesureUnit.G, 500, None, 2000, "3.50"),
        ("Sel", MesureUnit.G, 250, None, 1000, "2.00"),
    ]

    for name, mesure_unit, reorder_threshold, shelf_life_days, package_size, package_price in ingredients_data:
        session.add(Ingredient(
            _name=name,
            _mesure_unit=mesure_unit,
            _reorder_threshold=reorder_threshold,
            _shelf_life_days=shelf_life_days,
            _package_size=Decimal(package_size),
            _package_price=Decimal(package_price)
        ))
