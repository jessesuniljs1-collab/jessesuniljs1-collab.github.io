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

STATUS = {
    "proven": "Proven",
    "lean": "Verified in Lean 4",
    "computer": "Computer-assisted",
    "open": "Open",
}
NUMBERS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"]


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


def finding(f):
    marks = "".join(
        f'<span><span class="mark {s}" aria-hidden="true"></span>{STATUS[s]}</span>' for s in f["status"]
    )
    return (
        f'<tr><td class="st">{marks}</td>'
        f'<td>{f["text_html"]} <span class="where">{escape(f["where"])}</span></td></tr>'
    )


def publication(p):
    """One entry of the publication list."""
    pid = p["id"]
    paper_doi = next(d["doi"] for d in p["dois"] if d["kind"] == "paper")
    figure = (ROOT / "src/figures" / p["figure"]).read_text("utf-8").strip() if p.get("figure") else ""
    actions = [
        f'<li><a class="pdf" href="{escape(p["pdf"])}">Read the PDF</a></li>',
        f'<li>{link(p["article"] + "#abstract", "Abstract")}</li>',
        f'<li>{link(p["article"], "Article page")}</li>',
        f'<li>{link(p["repository"], "GitHub")}</li>',
        f'<li>{link(doi_url(paper_doi), "Zenodo")}</li>',
        f'<li>{link(hexagon_url(p), "Hexagon")}</li>',
    ]
    records = [f'<dt>{escape(d["label"])}</dt><dd>{link(doi_url(d["doi"]), doi_url(d["doi"]))}</dd>' for d in p["dois"]]
    records.append(f'<dt>Hexagon</dt><dd>{link(hexagon_url(p), "hexagon:" + p["hexagon"])}</dd>')
    materials = [f'<li>{link(m["url"], m["label"])}: {escape(m["text"])}</li>' for m in p["materials"]]
    parts = [
        f'<article class="row pub" id="{pid}" aria-labelledby="t-{pid}">',
        '<div class="margin">',
        f'<p class="status">{escape(p["status"])}</p>',
        f'<p><time datetime="{p["date"].isoformat()}">{long_date(p["date"])}</time></p>',
        f'<p>Version {escape(p["version"])}</p>',
        f'<p>{p["pages"]} pages</p>',
        f'<p class="field">{escape(p["field"])}</p>',
        "</div>",
        "<div>",
        f'<h3 id="t-{pid}">{link(p["article"], p["title"])}</h3>',
        f'<p class="author">{escape(", ".join(p["authors"]))}</p>',
        '<ul class="actions">',
        *actions,
        "</ul>",
        '<div class="summary">',
        *(f"<p>{s}</p>" for s in p["summary_html"]),
        "</div>",
        figure,
        "<h4>Main findings</h4>",
        '<table class="findings">',
        '<thead><tr><th scope="col"><span class="sr">Status</span></th>'
        '<th scope="col"><span class="sr">Finding</span></th></tr></thead>',
        "<tbody>",
        *(finding(f) for f in p["findings"]),
        "</tbody>",
        "</table>",
        "<h4>Check the results</h4>",
        '<ul class="plain">',
        *materials,
        "</ul>",
        "<h4>Permanent records</h4>",
        '<dl class="records">',
        *records,
        "</dl>",
        f'<p class="note">{p["records_note_html"]}</p>' if p.get("records_note_html") else "",
        "<details>",
        "<summary>Cite this paper</summary>",
        f'<p>{p["citation_html"]}{link(doi_url(p["cite_doi"]), doi_url(p["cite_doi"]))}</p>',
        f'<pre tabindex="0"><code>{escape(p["bibtex"].strip())}</code></pre>',
        "</details>",
        "</div>",
        "</article>",
    ]
    return "\n".join(x for x in parts if x)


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
    assets = {
        "css": (ROOT / "src/style.css").read_text("utf-8"),
        "theme_init": (ROOT / "src/theme-init.js").read_text("utf-8"),
        "theme": (ROOT / "src/theme.js").read_text("utf-8"),
    }
    plain = {k: escape(v) for k, v in site.items() if isinstance(v, str)}
    count = NUMBERS[len(pubs)] if len(pubs) < len(NUMBERS) else str(len(pubs))
    page = Template((ROOT / "src/index.html").read_text("utf-8")).substitute(
        plain,
        **assets,
        json_ld=json_ld(site, pubs),
        pub_intro=f"{count} {'paper' if len(pubs) == 1 else 'papers'}, newest first:",
        pub_index="\n".join(f'<li><a href="#{p["id"]}">{escape(p["title"])}</a></li>' for p in pubs),
        publications="\n\n".join(publication(p) for p in pubs),
        interests="\n".join(
            f'<div><dt>{escape(i["name"])}</dt><dd>{escape(i["text"])}</dd></div>' for i in site["interests"]
        ),
        profiles="\n".join(
            f'<dt>{escape(p["name"])}</dt><dd><a rel="me" href="{escape(p["url"])}">{escape(p["label"])}</a></dd>'
            for p in site["profiles"]
        ),
        updated=long_date(site["updated"]),
        updated_iso=site["updated"].isoformat(),
    )
    missing = Template((ROOT / "src/404.html").read_text("utf-8")).substitute(
        plain, **assets, list="\n".join(f'<li>{link(p["article"], p["title"])}</li>' for p in pubs)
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
