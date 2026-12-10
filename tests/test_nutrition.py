"""One statement per food per day, and the portions table that prices it."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from core import nutrition

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


# His two paragraphs of 2026-12-10, as they are stored.
ROWS = [
    ("2026-12-10 15:09", "two cups of 16 bean soup"),
    ("2026-12-10 15:09", "one chicken thigh"),
    ("2026-12-10 15:09", "two pieces of Trader Joe sourdough bread with half a tablespoon of butter"),
    ("2026-12-10 17:56", "four eggs"),
    ("2026-12-10 17:56", "an ounce and a half of cheese"),
    ("2026-12-10 17:56", "two cups of 16 bean soup"),
    ("2026-12-10 17:56", "three chicken thighs"),
    ("2026-12-10 17:56", "a potato with an ounce of cheese"),
    ("2026-12-10 17:56", "six ounces of broccoli"),
    ("2026-12-10 17:56", "three ounces of tofu"),
]

per_line, _, _ = nutrition.total([body for _, body in ROWS])
kcal, priced, unpriced = nutrition.latest_per_food(ROWS)
joined = "; ".join(priced)

check("the day described twice no longer counts twice", kcal < per_line - 300,
      "%d per food vs %d per line" % (kcal, per_line))
check("the total lands near the truth, not at the doubled figure", 1500 <= kcal <= 1800, kcal)
check("the newer chicken wins: three thighs, not one", "chicken thighs 3" in joined, joined)
check("the soup is counted once", joined.count("bean soup") == 1, joined)
check("the potato survives the merge", "potato" in joined, joined)
check("its cheese survives with it", "cheese" in joined, joined)
check("a food named once is never lost", "tofu" in joined and "broccoli" in joined, joined)
check("half a tablespoon is half, not a whole", "butter 0.5 tbsp 50" in joined, joined)
check("nothing went unpriced", not unpriced, unpriced)

# The same line twice in one day is one line.
twice = [("2026-12-10 08:00", "two eggs"), ("2026-12-10 08:00", "two eggs")]
check("an identical repeat is not two breakfasts",
      nutrition.latest_per_food(twice)[0] == 144, nutrition.latest_per_food(twice))

# Order cannot change the answer: the newest statement wins either way.
flipped = list(reversed(ROWS))
check("row order does not change the total",
      nutrition.latest_per_food(flipped)[0] == kcal, nutrition.latest_per_food(flipped))

failed = results.count(False)
print("\n%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
