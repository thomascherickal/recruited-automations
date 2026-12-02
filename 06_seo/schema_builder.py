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


def to_script_tag(ld):
    """Wrap JSON-LD in a script tag. Escapes "</" so a value cannot close the tag early."""
    body = json.dumps(ld, indent=2, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{body}\n</script>'


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True); ap.add_argument("--title", required=True)
    ap.add_argument("--url", required=True); ap.add_argument("--same-as", nargs="*", default=[])
    ap.add_argument("--knows-about", nargs="*", default=[])
    a = ap.parse_args()
    print(to_script_tag(build_jsonld(a.name, a.title, a.url, a.same_as, a.knows_about)))
