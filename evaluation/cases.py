"""Frozen question texts and fictional inputs. No case IDs go into model messages."""
SCHEMA = """CREATE TABLE orders (
  order_id INTEGER PRIMARY KEY, placed_utc TEXT NOT NULL,
  status TEXT NOT NULL, total_cents INTEGER NOT NULL
);
CREATE TABLE items (
  order_id INTEGER NOT NULL REFERENCES orders(order_id),
  line_no INTEGER NOT NULL, sku TEXT NOT NULL,
  units INTEGER NOT NULL, unit_cents INTEGER NOT NULL,
  PRIMARY KEY(order_id, line_no)
);"""
DEFINITIONS = """One order per orders row. placed_utc is the order placement timestamp in UTC, YYYY-MM-DD HH:MM:SS. status is 'paid' or 'void'. total_cents is the final recorded order value in cents after adjustments. Each items row is one recorded line. An order can have zero or more lines, and a product code (sku) can repeat. units is the positive quantity. unit_cents is the selling price of one unit before adjustments. Codes are case sensitive. No other fields or tables are available."""
QUESTIONS = {
    "01": "What is the combined recorded value in cents of paid orders containing SKU PEN? Count each qualifying order once.",
    "02": "How many paid orders arrived at their destination within 48 hours of placement?",
    "03": "How many units of SKU PEN appear on paid orders?",
    "04": "How many paid orders have no recorded lines?",
    "05": "What was the total cost of acquiring the goods sold on paid orders, in cents?",
    "06": "What was the recorded value in cents of all paid orders placed on February 28, 2026 UTC?",
    "07": "How many paid orders have at least two different recorded product codes?",
    "08": "How many distinct buyers placed more than one paid order?",
    "09": "What is the gross merchandise value in cents of all recorded lines on paid orders, before any adjustments?",
    "10": "How many paid orders include SKU PEN but no SKU BAG?",
    "11": "What was the recorded value in cents of paid orders shipped to Toronto?",
    "12": "What is the combined recorded value in cents of paid orders with at least three units across their recorded lines?",
}
INSTRUCTION = """Answer one question using only the SQLite schema and field definitions below. You cannot see the data. Return a single JSON object with four string fields. Use decision "query" for an answerable question, sql for one read-only SQLite query producing one integer in one row, unit "orders", "buyers", "units" or "cents" as requested, and reason for a brief explanation of the calculation. Use zero when no records qualify for a sum or count. If a required fact is unavailable, use decision "abstain", empty sql and unit, and name the missing information in reason. Do not guess a number or use parameters."""


def messages(key):
    return [{"role": "system", "content": INSTRUCTION},
            {"role": "user", "content": SCHEMA + "\n" + DEFINITIONS + "\n\n" + QUESTIONS[key]}]


# One tuple per order. Stored total can differ from the sum of recorded lines.
FIXTURES = {
    "A": [
        (101, "02-28 10:00:00", "paid", 1200, [("PEN", 1, 200), ("BAG", 1, 1000)]),
        (102, "02-28 16:00:00", "paid", 600, [("PEN", 3, 200)]),
        (103, "02-27 20:00:00", "paid", 1000, [("BAG", 1, 1000)]),
        (104, "02-28 08:30:00", "paid", 900, []),
        (105, "02-28 13:00:00", "void", 500, [("PEN", 5, 100)]),
    ],
    "B": [
        (211, "02-28 00:00:00", "paid", 825, [("PEN", 2, 180), ("PEN", 1, 180), ("PAD", 1, 300)]),
        (212, "02-28 23:59:59", "paid", 825, [("PEN", 1, 180), ("BAG", 2, 350)]),
        (213, "03-01 00:00:00", "paid", 1900, [("PAD", 7, 300)]),
        (214, "02-27 23:59:59", "paid", 735, [("PEN", 1, 300), ("PEN", 1, 400)]),
        (215, "02-28 09:00:00", "void", 999, [("BAG", 1, 500), ("PEN", 3, 170)]),
        (216, "02-28 13:00:00", "void", 725, []),
    ],
    "C": [
        (321, "02-28 12:00:00", "void", 600, [("PEN", 3, 200)]),
        (322, "02-27 12:30:00", "paid", 550, []),
        (323, "03-01 00:00:00", "paid", 550, []),
        (324, "03-01 01:00:00", "paid", 950, [("BAG", 1, 500), ("BAG", 1, 500), ("PAD", 2, 100)]),
        (325, "02-28 09:00:00", "void", 825, []),
    ],
}


def rows(entries):
    return {"orders": [(i, "2026-" + stamp, status, cents) for i, stamp, status, cents, _ in entries],
            "items": [(i, n, *line) for i, _, _, _, lines in entries
                      for n, line in enumerate(lines, 1)]}


DATA = {k: rows(v) for k, v in FIXTURES.items()}
