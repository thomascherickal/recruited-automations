"""Chapter 6: Person JSON-LD for your site."""
import argparse, json


def build_jsonld(name, job_title, url, same_as=None, knows_about=None):
    ld = {"@context": "https://schema.org", "@type": "Person", "name": name,
          "jobTitle": job_title, "url": url}
    if same_as:
        ld["sameAs"] = list(same_as)
    if knows_about:
        ld["knowsAbout"] = list(knows_about)
    return ld


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True); ap.add_argument("--title", required=True)
    ap.add_argument("--url", required=True); ap.add_argument("--same-as", nargs="*", default=[])
    a = ap.parse_args()
    print(f'<script type="application/ld+json">\n{json.dumps(build_jsonld(a.name, a.title, a.url, a.same_as), indent=2)}\n</script>')
