"""Chapter 8: put offers on one scale. Pure arithmetic, no model needed."""
import argparse, json, pathlib

FIELDS = ("base", "bonus", "equity_per_year", "benefits")


def total_comp(offer):
    return sum(offer.get(f, 0) for f in FIELDS)


def rank(offers):
    return sorted(((n, total_comp(o)) for n, o in offers.items()), key=lambda x: x[1], reverse=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("offers_json")
    for name, total in rank(json.loads(pathlib.Path(ap.parse_args().offers_json).read_text())):
        print(f"{name}: {total:,}")
