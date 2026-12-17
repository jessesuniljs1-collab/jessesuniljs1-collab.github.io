#!/usr/bin/env python3
"""Build the site into dist/. Needs only Python 3.11 or later, no packages.

    python build.py            build
    python build.py --serve    build, then serve dist/ at http://localhost:8000/
"""
import json
import shutil
import sys
import tomllib
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

def load():
    """Return (site, publications), with publications newest first."""
    site = tomllib.loads((ROOT / "data/site.toml").read_text("utf-8"))
    pubs = tomllib.loads((ROOT / "data/publications.toml").read_text("utf-8"))["publication"]
    return site, sorted(pubs, key=lambda p: p["date"], reverse=True)


def long_date(d):
    return f"{d.day} {d:%B %Y}"


def link(url, text):
    return f'<a href="{escape(url)}">{escape(text)}</a>'


def doi_url(doi):
    return f"https://doi.org/{doi}"


def hexagon_url(pub):
    return f"https://hexagonmath.org/{pub['hexagon']}"


def entry(p):
    """One paper on the homepage."""
    pid = p["id"]
    figure = (ROOT / "src/figures" / p["figure"]).read_text("utf-8").strip() if p.get("figure") else ""
    facts = [
        f'<strong>{escape(p["status"])}</strong>',
        f'<span>Version {escape(p["version"])}</span>',
        f'<span><time datetime="{p["date"].isoformat()}">{long_date(p["date"])}</time></span>',
        f'<span>{p["pages"]} pages</span>',
        f'<span class="field">{escape(p["field"])}</span>',
    ]
    links = [
        f'<a class="pdf" href="{escape(p["pdf"])}">Read the PDF</a>',
        link(p["article"], "Paper page"),
        link(p["repository"], "GitHub"),
        *(link(doi_url(d["doi"]), d["label"]) for d in p["dois"] if "label" in d),
        link(hexagon_url(p), "Hexagon"),
    ]
    return "\n".join(
        x
        for x in [
            f'<article class="entry row" id="{pid}" aria-labelledby="t-{pid}">',
            '<div class="facts">',
            *facts,
            "</div>",
            '<div class="text">',
            f'<h3 id="t-{pid}">{link(p["article"], p["title"])}</h3>',
            f'<p class="byline">{escape(", ".join(p["authors"]))}</p>',
            *(f"<p>{t}</p>" for t in p["summary_html"]),
            '<ul class="actions">',
            *(f"<li>{x}</li>" for x in links),
            "</ul>",
            figure,
            "</div>",
            "</article>",
        ]
        if x
    )


def json_ld(site, pubs):
    """Structured data: WebSite, ProfilePage, Person and the list of papers.

    The papers and the author use the same @id values as the article pages, so that the
    homepage refers to those descriptions instead of competing with them.
    """
    url = site["url"]
    orcid = next(p["url"] for p in site["profiles"] if p["name"] == "ORCID")
    stamp = "T00:00:00" + site["utc_offset"]
    person = {
        "@type": "Person",
        "@id": orcid,
        "name": site["name"],
        "givenName": site["given_name"],
        "familyName": site["family_name"],
        "url": url,
        "description": "Independent researcher",
        "identifier": {"@type": "PropertyValue", "propertyID": "ORCID", "value": orcid.rsplit("/", 1)[1], "url": orcid},
        "knowsAbout": [i["name"] for i in site["interests"]],
        "sameAs": [p["url"] for p in site["profiles"]],
    }
    papers = [
        {
            "@type": "ScholarlyArticle",
            "@id": p["article"] + "#article",
            "headline": p["title"],
            "name": p["title"],
            "url": p["article"],
            "mainEntityOfPage": p["article"],
            "author": [{"@type": "Person", "@id": orcid, "name": a, "url": url} for a in p["authors"]],
            "datePublished": p["date"].isoformat(),
            "version": p["version"],
            "creativeWorkStatus": "Preprint (not peer reviewed)",
            "isAccessibleForFree": True,
            "inLanguage": "en",
            "sameAs": [doi_url(d["doi"]) for d in p["dois"] if d["kind"].startswith("paper")] + [hexagon_url(p)],
        }
        for p in pubs
    ]
    graph = [
        {
            "@type": "WebSite",
            "@id": url + "#website",
            "name": site["name"],
            "alternateName": site["title"].replace(" | ", ": "),
            "url": url,
            "inLanguage": "en",
            "publisher": {"@id": orcid},
        },
        {
            "@type": "ProfilePage",
            "@id": url + "#webpage",
            "url": url,
            "name": site["title"],
            "description": site["description"],
            "inLanguage": "en",
            "isPartOf": {"@id": url + "#website"},
            "dateCreated": site["created"].isoformat() + stamp,
            "dateModified": site["updated"].isoformat() + stamp,
            "mainEntity": {"@id": orcid},
            "hasPart": {"@id": url + "#publications"},
        },
        person,
        {
            "@type": "ItemList",
            "@id": url + "#publications",
            "name": f"Publications by {site['name']}",
            "itemListOrder": "https://schema.org/ItemListOrderDescending",
            "numberOfItems": len(papers),
            "itemListElement": [{"@type": "ListItem", "position": i, "item": a} for i, a in enumerate(papers, 1)],
        },
    ]
    text = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return text.replace("</", "<\\/")


def sitemap_home(site):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{site["url"]}</loc>
    <lastmod>{site["updated"].isoformat()}</lastmod>
  </url>
</urlset>
"""


def sitemap_index(site, pubs):
    """The index points to each article site's own sitemap, so every URL is listed in one place only."""
    maps = [site["url"] + "sitemap-home.xml"] + [p["article"] + "sitemap.xml" for p in pubs]
    items = "\n".join(f"  <sitemap>\n    <loc>{m}</loc>\n  </sitemap>" for m in maps)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</sitemapindex>\n'
    )


def robots(site):
    return f"""# This file applies to the whole host, including the article sites under it.
# Everything is open to all crawlers. Do not add Disallow rules here.
User-agent: *
Allow: /

Sitemap: {site["url"]}sitemap.xml
"""


def build():
    site, pubs = load()
    plain = {k: escape(v) for k, v in site.items() if isinstance(v, str)}
    page = Template((ROOT / "src/index.html").read_text("utf-8")).substitute(
        plain,
        json_ld=json_ld(site, pubs),
        papers="\n\n".join(entry(p) for p in pubs),
        interests="\n".join(
            f'<dt>{escape(i["name"])}</dt><dd>{escape(i["text"])}</dd>' for i in site["interests"]
        ),
        profiles="\n".join(
            f'<dt>{escape(p["name"])}</dt><dd><a rel="me" href="{escape(p["url"])}">{escape(p["label"])}</a></dd>'
            for p in site["profiles"]
        ),
        updated=long_date(site["updated"]),
        updated_iso=site["updated"].isoformat(),
    )
    missing = Template((ROOT / "src/404.html").read_text("utf-8")).substitute(
        plain, list="\n".join(f'<p class="lead">{link(p["article"], p["title"])}</p>' for p in pubs)
    )

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST)
    files = {
        "index.html": page,
        "404.html": missing,
        "publications.bib": "\n".join(p["bibtex"].strip() + "\n" for p in pubs),
        "sitemap.xml": sitemap_index(site, pubs),
        "sitemap-home.xml": sitemap_home(site),
        "robots.txt": robots(site),
        ".nojekyll": "",
    }
    for name, text in files.items():
        (DIST / name).write_text(text, "utf-8", newline="\n")
    print(f"Built {len(pubs)} publications into {DIST}")


def serve(port=8000):
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    print(f"Serving http://localhost:{port}/ (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), partial(SimpleHTTPRequestHandler, directory=DIST)).serve_forever()


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv[1:]:
        serve()
