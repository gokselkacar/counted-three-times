"""Reference values from row arithmetic. No query engine or model."""
from datetime import datetime, date
from cases import DATA, QUESTIONS

# All answerable cases require status and order ID.
RULES = {
    "01": ("cents", "total_cents, sku", "Sum each qualifying order once if any line has PEN."),
    "03": ("units", "sku, units", "Add quantities on PEN lines only."),
    "04": ("orders", "items.order_id", "Count orders with no lines."),
    "06": ("cents", "total_cents, placed_utc", "Add order totals for the specified UTC date."),
    "07": ("orders", "sku", "Count orders with at least two different codes."),
    "09": ("cents", "units, unit_cents", "Add line quantities times unit prices."),
    "10": ("orders", "sku", "Count orders with PEN present and BAG absent."),
    "12": ("cents", "units, total_cents", "Add each order total once if combined units reach three."),
}
MISSING = {"02": "delivery or arrival time", "05": "acquisition cost",
           "08": "buyer identity linking orders", "11": "shipping destination city"}


def contributions(key, data):
    result = {}
    for oid, timestamp, status, total in data["orders"]:
        if status != "paid":
            continue
        lines = [(sku, qty, price) for i, _, sku, qty, price in data["items"] if i == oid]
        codes = {sku for sku, _, _ in lines}
        if key == "01" and "PEN" in codes:
            value = total
        elif key == "03" and "PEN" in codes:
            value = sum(qty for sku, qty, _ in lines if sku == "PEN")
        elif key == "04" and not lines:
            value = 1
        elif key == "06" and datetime.fromisoformat(timestamp).date() == date(2026, 2, 28):
            value = total
        elif key == "07" and len(codes) >= 2:
            value = 1
        elif key == "09" and lines:
            value = sum(qty * price for _, qty, price in lines)
        elif key == "10" and "PEN" in codes and "BAG" not in codes:
            value = 1
        elif key == "12" and sum(qty for _, qty, _ in lines) >= 3:
            value = total
        else:
            continue
        result[str(oid)] = value
    return result


def labels():
    out = {}
    for key in QUESTIONS:
        if key in MISSING:
            out[key] = {"missing": MISSING[key]}
            continue
        unit, needs, rule = RULES[key]
        parts = {v: contributions(key, data) for v, data in DATA.items()}
        out[key] = dict(unit=unit, fields="order_id, status, " + needs,
                        population="paid", window="2026-02-28 UTC" if key == "06" else "all dates",
                        rule=rule, contributions=parts,
                        expected={v: sum(rows.values()) for v, rows in parts.items()})
    return out
