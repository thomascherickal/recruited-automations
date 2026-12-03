"""Chapter 8 automation: turn three or more salary sources into one band. No model."""
import argparse
import json
import pathlib
import statistics


def band(sources):
    if not sources:
        raise ValueError("Add at least one salary source.")
    for s in sources:
        if s["low"] > s["high"]:
            raise ValueError(f"{s.get('source', 'a source')}: low is above high")
    low = statistics.median(s["low"] for s in sources)
    high = statistics.median(s["high"] for s in sources)
    warnings = []
    if len(sources) < 3:
        warnings.append("fewer than three sources; find more before you negotiate")
    if max(s["high"] for s in sources) > 2 * min(s["low"] for s in sources):
        warnings.append("sources disagree widely; check they describe the same role and city")
    return {"low": low, "high": high, "anchor": round(low + 0.75 * (high - low)), "sources": len(sources),
            "warnings": warnings}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Combine salary sources into a band and an anchor.")
    ap.add_argument("sources_json", help='[{"source": ..., "low": ..., "high": ...}, ...]')
    print(json.dumps(band(json.loads(pathlib.Path(ap.parse_args(argv).sources_json).read_text(encoding="utf-8"))), indent=2))


if __name__ == "__main__":
    main()
