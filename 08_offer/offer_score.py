"""Chapter 8 automation: score offers on money AND the things a spreadsheet misses.

Money uses offer_compare.total_comp, with equity discounted because private
equity may be worth nothing. Growth, manager and stability are your own 1-5
ratings. The weights are yours to change.
"""
import argparse
import importlib.util
import json
import pathlib

_spec = importlib.util.spec_from_file_location("offer_compare", pathlib.Path(__file__).with_name("offer_compare.py"))
offer_compare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(offer_compare)

QUALITIES = ("growth", "manager", "stability")


def score(offers, equity_discount=0.5, money_weight=0.7):
    if not 0 <= equity_discount <= 1 or not 0 <= money_weight <= 1:
        raise ValueError("equity_discount and money_weight must be between 0 and 1")
    rows = []
    for name, offer in offers.items():
        money = {k: v for k, v in offer.items() if k not in QUALITIES}
        if "equity_per_year" in money:
            money["equity_per_year"] = money["equity_per_year"] * (1 - equity_discount)
        ratings = [offer.get(q, 3) for q in QUALITIES]
        if any(not 1 <= r <= 5 for r in ratings):
            raise ValueError(f"{name}: ratings must be 1 to 5")
        rows.append({"offer": name, "money": offer_compare.total_comp(money), "quality": sum(ratings) / len(ratings)})
    best = max(r["money"] for r in rows) or 1
    for r in rows:
        r["score"] = round(100 * (money_weight * r["money"] / best + (1 - money_weight) * r["quality"] / 5), 1)
    return sorted(rows, key=lambda r: -r["score"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score offers on discounted money plus your own ratings.")
    ap.add_argument("offers_json")
    ap.add_argument("--equity-discount", type=float, default=0.5)
    ap.add_argument("--money-weight", type=float, default=0.7)
    a = ap.parse_args(argv)
    for r in score(json.loads(pathlib.Path(a.offers_json).read_text(encoding="utf-8")), a.equity_discount, a.money_weight):
        print(f"{r['offer']}: score {r['score']} (money {r['money']:,.0f}, quality {r['quality']:.1f}/5)")


if __name__ == "__main__":
    main()
