"""Unit codes and conversion to an item's base unit. Count packs use only the factor on file for that item; weight
units use the fixed international factors. Nothing is guessed: no factor on file means no conversion."""
from .money import D

# The fixed list the reader must choose from. Words on a page ("ST", "Stueck", "pcs", "Karton", "bx/12") are read
# into one of these by the model; code only ever sees the codes.
UNIT_CODES = {
    "EA": "each, piece, unit (also ST, Stueck, pcs)",
    "BX": "box or carton (also KT, Karton, ctn)",
    "CS": "case",
    "PK": "pack",
    "BD": "bundle",
    "RL": "roll or reel",
    "DZ": "dozen",
    "KG": "kilogram",
    "G": "gram",
    "LB": "pound weight",
    "OZ": "ounce weight",
    "L": "litre",
    "ML": "millilitre",
    "M": "metre",
    "FT": "foot",
}

GRAMS = {"KG": D(1000), "G": D(1), "LB": D("453.59237"), "OZ": D("28.349523125")}
MILLILITRES = {"L": D(1000), "ML": D(1)}
METRES = {"M": D(1), "FT": D("0.3048")}


def factor_to_base(sku, base_unit, unit, unit_table, printed_pack=None):
    """Returns (factor, None) where quantity_in_unit x factor = quantity in the base unit, or (None, reason)."""
    if unit == base_unit:
        return D(1), None
    for table in (GRAMS, MILLILITRES, METRES):
        if unit in table and base_unit in table:
            return table[unit] / table[base_unit], None
    f = unit_table.get((sku, unit))
    if f is None:
        return None, f"no factor on file for {unit} of {sku} (base unit {base_unit})"
    if printed_pack is not None and D(printed_pack) != f:
        return None, f"pack size {printed_pack} printed, {f} on file for {unit} of {sku}"
    return f, None
