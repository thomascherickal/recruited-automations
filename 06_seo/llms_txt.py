"""Chapter 6 automation: build an llms.txt file in the format of the llms.txt proposal."""
import argparse
import json
import pathlib


def build(name, summary, pages):
    if not name.strip() or not summary.strip():
        raise ValueError("name and summary are both required")
    lines = [f"# {name.strip()}", "", f"> {summary.strip()}", "", "## Best Pages"]
    for page in pages:
        desc = f": {page['description']}" if page.get("description") else ""
        lines.append(f"- [{page['title']}]({page['url']}){desc}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write llms.txt from a small JSON file.")
    ap.add_argument("site_json", help='{"name": ..., "summary": ..., "pages": [{"title", "url", "description"}]}')
    ap.add_argument("--out", default="llms.txt")
    a = ap.parse_args(argv)
    site = json.loads(pathlib.Path(a.site_json).read_text(encoding="utf-8"))
    text = build(site["name"], site["summary"], site.get("pages", []))
    pathlib.Path(a.out).write_text(text, encoding="utf-8", newline="")
    print(f"Wrote {a.out} ({len(site.get('pages', []))} pages)")


if __name__ == "__main__":
    main()
