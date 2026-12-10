"""Typed numbers. Every amount and quantity is a Decimal; nothing passes through floating point."""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

D = Decimal
CENT = D("0.01")


def dec(s):
    """A plain decimal string ("1234.50", "-0.72", "1000") to Decimal. Anything else (commas, symbols, words) is None."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    if any(c not in "0123456789.-" for c in s) or s.count(".") > 1 or s.count("-") > 1 or ("-" in s and s[0] != "-"):
        return None
    try:
        return D(s)
    except InvalidOperation:
        return None


def q2(x):
    """Round half up to the cent, the way a supplier rounds an extended amount or a tax."""
    return D(x).quantize(CENT, rounding=ROUND_HALF_UP)


def csv_number(s, fmt="1,234.56"):
    """A number from a CSV cell in the stated format. Returns None when the cell does not parse."""
    if s is None:
        return None
    s = str(s).strip()
    if fmt == "1.234,56":
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    return dec(s)


def canon_id(s):
    """The identifier rule: upper case, letters and digits only. "INV-1043", "inv 1043" and "INV1043" are one id."""
    return "".join(c for c in str(s or "").upper() if c.isalnum())


def digits(s):
    return "".join(c for c in str(s) if c.isdigit())


def digits_in(value, quote):
    """True when the digits of a typed value appear, in order and together, among the digits of its quote.
    "1699.20" is in "1.699,20"; "1000" is in "1,000 EA". Leading zeros of the value are kept; trailing zeros after
    the decimal point may be absent from the value ("84" for "84.00")."""
    v = D(value)
    s = format(v.normalize(), "f") if v != 0 else "0"
    dv = digits(s).lstrip("0") or "0"
    return dv in digits(quote)


def money(amount, currency, per=None):
    out = {"amount": str(amount), "currency": currency}
    if per:
        out["per"] = per
    return out


def qty(value, unit):
    return {"value": plain(value), "unit": unit}


def plain(value):
    """Decimal to its shortest plain string: 200, 0.5, 499.99932."""
    s = format(D(value).normalize(), "f")
    return s if s != "-0" else "0"
