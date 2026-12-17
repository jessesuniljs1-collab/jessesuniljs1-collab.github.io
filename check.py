#!/usr/bin/env python3
"""Test the built site in dist/. Needs only Python 3.11 or later, no packages.

    python check.py            offline tests: HTML, links inside the site, structured data,
                               sitemaps, robots.txt, agreement with data/, private information
    python check.py --online   the same, then every external link, and agreement of the data with
                               the live article pages, PDFs, article sitemaps and Zenodo records
"""
import hashlib
import json
import re
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from build import DIST, ROOT, doi_url, hexagon_url, load

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}

# Text that must never be published. Extra private terms can go, one per line, into the
# untracked file .private-terms, so that the terms themselves stay private.
PRIVATE = [
    r"[A-Za-z]:\\+(?:Users|Researches|New_)",
    r"[A-Za-z]:/(?:Users|Researches|New_)",
    r"(?<![A-Za-z0-9.])/(?:home|Users)/[a-z]",
    r"claude\.ai/(?:artifact|code|chat|share)",
    r"search\.google\.com/search-console",
    r"\bgh[opsur]_[A-Za-z0-9]{20,}",
    r"github_pat_",
    r"BEGIN [A-Z ]*PRIVATE KEY",
    r"[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com)[A-Za-z0-9-]+\.[A-Za-z]{2,}",
]

errors = []


def check(ok, message):
    if not ok:
        errors.append(message)
        print("FAIL ", message)


class Page(HTMLParser):
    """Collects what the tests need and reports unbalanced tags."""

    def __init__(self, name, text):
        super().__init__(convert_charrefs=True)
        self.name, self.stack, self.ids, self.links = name, [], [], []
        self.headings, self.meta, self.canonical, self.json_ld = [], [], None, []
        self.title, self.images, self.scripts = "", [], []
        self.feed(text)
        self.close()
        check(not self.stack, f"{name}: unclosed tags {self.stack}")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            self.stack.append(tag)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            check(bool(a.get("href")), f"{self.name}: link without href")
            self.links.append(a.get("href", ""))
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        elif tag == "link":
            self.links.append(a["href"])
        if tag == "meta":
            self.meta.append(a)
        if tag == "img":
            self.images.append(a)
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag == "script":
            self.json_ld.append("") if a.get("type") == "application/ld+json" else self.scripts.append(a)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        check(bool(self.stack) and self.stack[-1] == tag, f"{self.name}: unexpected </{tag}> inside {self.stack[-3:]}")
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack and self.stack[-1] == "title" and "svg" not in self.stack:
            self.title += data
        if self.stack and self.stack[-1] == "script" and self.json_ld:
            if data.lstrip().startswith("{"):
                self.json_ld[-1] += data

    def named(self, name):
        return [m.get("content") for m in self.meta if m.get("name") == name or m.get("property") == name]


def visible_text(html):
    html = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html)))


def check_html(site):
    pages = {f.name: Page(f.name, f.read_text("utf-8")) for f in DIST.glob("*.html") if not f.name.startswith("google")}
    for name, p in pages.items():
        check(len(p.ids) == len(set(p.ids)), f"{name}: duplicate ids")
        check(p.headings.count(1) == 1, f"{name}: needs exactly one h1")
        check(all(b - a <= 1 for a, b in zip(p.headings, p.headings[1:])), f"{name}: skipped heading level")
        check(all("alt" in i for i in p.images), f"{name}: image without alt text")
        check(bool(p.title.strip()), f"{name}: no title")
        for href in p.links:
            if href.startswith("#"):
                check(href[1:] in p.ids, f"{name}: no target for {href}")
            elif href.startswith("/"):
                path, _, target = href[1:].partition("#")
                check((DIST / (path or "index.html")).is_file(), f"{name}: missing file {href}")
                check(not target or target in pages["index.html"].ids, f"{name}: no target for {href}")
            else:
                check(href.startswith("https://"), f"{name}: link is not https: {href}")
    home = pages["index.html"]
    check(home.canonical == site["url"], "index.html: wrong canonical URL")
    check(home.named("og:url") == [site["url"]], "index.html: wrong og:url")
    check(50 <= len(site["description"]) <= 170, "site description should have 50 to 170 characters")
    check(home.named("google-site-verification") == [site["google_site_verification"]], "Search Console tag missing")
    check((DIST / "google5dea1f22b8476f66.html").is_file(), "Search Console file missing")
    # Paper-specific citation tags belong on the article pages. Here they would describe several papers at once.
    check(not [m for m in home.meta if str(m.get("name", "")).startswith(("citation_", "DC.", "bepress_", "prism."))],
          "index.html: must not contain citation metadata")
    check(not [m for m in home.meta if m.get("name") == "robots"], "index.html: must not restrict indexing")
    # The paper pages load these two files from this site.
    for name in ("style.css", "theme.js"):
        check((DIST / name).is_file(), f"{name} is missing: every paper page depends on it")
    check([s.get("src") for s in home.scripts] == ["/theme.js"], "index.html: unexpected scripts")
    return pages


def check_publications(pubs, home):
    html = (DIST / "index.html").read_text("utf-8")
    text = visible_text(html)
    bib = (DIST / "publications.bib").read_text("utf-8")
    check(len({p["id"] for p in pubs}) == len(pubs), "publication ids must be unique")
    for p in pubs:
        for value in [p["title"], p["status"], *p["authors"]]:
            check(value in text, f"{p['id']}: not visible on the homepage: {value}")
        urls = [p["pdf"], p["article"], p["repository"], hexagon_url(p)]
        for url in urls + [doi_url(d["doi"]) for d in p["dois"] if "label" in d]:
            check(url in home.links, f"{p['id']}: homepage does not link to {url}")
        check(p["pdf"].startswith(p["article"]), f"{p['id']}: the PDF must be in the article page's directory")
        check(p["article"].endswith("/"), f"{p['id']}: article URL must end with a slash")
        check(p["title"] in p["bibtex"] and p["cite_doi"] in p["bibtex"], f"{p['id']}: BibTeX disagrees with the data")
        check(p["bibtex"].strip() in bib, f"{p['id']}: missing from publications.bib")
        check(p["cite_doi"] in [d["doi"] for d in p["dois"]], f"{p['id']}: cite_doi is not among its DOIs")
        check(sum(d["kind"] == "paper" for d in p["dois"]) == 1, f"{p['id']}: needs exactly one DOI of kind 'paper'")
    # The only repositories the site may link to are the author's public ones named in the data.
    site = tomllib.loads((ROOT / "data/site.toml").read_text("utf-8"))
    allowed = [p["repository"] for p in pubs] + [site["repository"], "https://github.com/jessesuniljs1-collab"]
    for href in home.links:
        if href.startswith("https://github.com/"):
            repo = "/".join(href.split("#")[0].split("/")[:5])
            check(repo in allowed, f"link to a repository that is not in the data: {href}")


def check_structured_data(site, pubs, home):
    check(len(home.json_ld) == 1, "index.html: needs one JSON-LD block")
    graph = {n["@type"]: n for n in json.loads(home.json_ld[0])["@graph"]}
    check(set(graph) == {"WebSite", "ProfilePage", "Person", "ItemList"}, "JSON-LD: unexpected types")
    person = graph["Person"]
    check(graph["ProfilePage"]["mainEntity"]["@id"] == person["@id"], "JSON-LD: profile does not point to the person")
    check(person["url"] == site["url"], "JSON-LD: wrong person URL")
    check(all(u in home.links for u in person["sameAs"]), "JSON-LD: a profile is not linked on the page")
    items = [i["item"] for i in graph["ItemList"]["itemListElement"]]
    check([i["name"] for i in items] == [p["title"] for p in pubs], "JSON-LD: wrong publication list")
    check(all(i["author"][0]["@id"] == person["@id"] for i in items), "JSON-LD: papers not linked to the person")


def check_crawling(site, pubs):
    index = ET.parse(DIST / "sitemap.xml")
    maps = [e.text for e in index.findall("s:sitemap/s:loc", NS)]
    check(maps == [site["url"] + "sitemap-home.xml"] + [p["article"] + "sitemap.xml" for p in pubs], "sitemap.xml is wrong")
    home = ET.parse(DIST / "sitemap-home.xml")
    check([e.text for e in home.findall("s:url/s:loc", NS)] == [site["url"]], "sitemap-home.xml is wrong")
    lines = (DIST / "robots.txt").read_text("utf-8").splitlines()
    check(not [x for x in lines if x.lower().startswith("disallow") and x.split(":", 1)[1].strip()],
          "robots.txt blocks something: it applies to every article site on this host")
    check(f"Sitemap: {site['url']}sitemap.xml" in lines, "robots.txt does not name the sitemap")
    # A folder here with the name of an article site would compete with that site's URLs.
    names = {p["article"].rstrip("/").rsplit("/", 1)[1] for p in pubs}
    check(not names & {f.name for f in DIST.iterdir()}, "dist/ contains a folder named like an article site")
    check(not (DIST / "CNAME").exists(), "a CNAME here would move every article site on this host")


def check_privacy():
    patterns = list(PRIVATE)
    extra = ROOT / ".private-terms"
    if extra.is_file():
        patterns += [re.escape(t.strip()) for t in extra.read_text("utf-8").splitlines() if t.strip()]
    files = [f for f in DIST.rglob("*") if f.is_file()]
    try:
        listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
        files += [ROOT / x for x in listed.stdout.splitlines() if (ROOT / x).is_file()]
    except OSError:
        pass
    for f in files:
        if f.name in ("check.py", ".private-terms"):
            continue
        text = f.read_bytes().decode("utf-8", "ignore")
        for pattern in patterns:
            found = re.search(pattern, text, re.I)
            check(not found, f"private information in {f.relative_to(ROOT)}: {found and found[0][:12]}...")


def fetch(url, tries=3):
    """Return (status, body). Retries when a server is busy."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (site link check)", "Accept": "*/*"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=40) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                return e.code, b""
        except OSError as e:
            if attempt == tries - 1:
                return f"{type(e).__name__}", b""
        time.sleep(3 * (attempt + 1))


def squash(text):
    return re.sub(r"\s+", "", unescape(text))


def check_online(site, pubs, pages):
    cache = {}

    def get(url):
        url = url.split("#")[0]
        if url not in cache:
            cache[url] = fetch(url)
        return cache[url]

    links = sorted({h for p in pages.values() for h in p.links if h.startswith("https://")})
    for url in links:
        status, _ = get(url)
        if status in (403, 429) and url.startswith("https://scholar.google.com/"):
            print(f"note  {url} refuses automated requests ({status}); open it in a browser")
            continue
        check(status == 200, f"{status} for {url}")
    print(f"checked {len(links)} external links")

    for p in pubs:
        pid = p["id"]
        html = get(p["article"])[1].decode("utf-8", "replace")
        article = {m.get("name"): m.get("content") for m in re_meta(html)}
        paper_doi = next(d["doi"] for d in p["dois"] if d["kind"] == "paper")
        for d in p["dois"]:
            check(get(doi_url(d["doi"]))[0] == 200, f"{pid}: {d['doi']} does not resolve")
        check(article.get("citation_title") == p["title"], f"{pid}: title differs from the article page")
        check(article.get("citation_publication_date") == f"{p['date']:%Y/%m/%d}", f"{pid}: date differs from the article page")
        check(article.get("citation_doi") == paper_doi, f"{pid}: DOI differs from the article page")
        check(article.get("citation_pdf_url") == p["pdf"], f"{pid}: PDF URL differs from the article page")
        check(f'rel="canonical" href="{p["article"]}"' in html, f"{pid}: article page has another canonical URL")
        check(squash(p["bibtex"]) in squash(html), f"{pid}: BibTeX differs from the article page")
        check(f'rel="author" href="{site["url"]}"' in html, f"{pid}: article page does not link back to the homepage")
        for part in ('href="/style.css"', 'src="/theme.js"', 'id="abstract"', 'id="verification"', 'id="use-of-ai"'):
            check(part in html, f"{pid}: article page lacks {part}")
        pdf = get(p["pdf"])[1]
        check(pdf.startswith(b"%PDF"), f"{pid}: the PDF link does not serve a PDF")
        check(hashlib.sha256(pdf).hexdigest() == p["pdf_sha256"], f"{pid}: PDF checksum changed")
        status, body = get(p["article"] + "sitemap.xml")
        locs = [e.text for e in ET.fromstring(body).findall("s:url/s:loc", NS)] if status == 200 else []
        check(p["article"] in locs and p["pdf"] in locs, f"{pid}: article sitemap is incomplete")
        status, body = get(f"https://zenodo.org/api/records/{paper_doi.rsplit('.', 1)[1]}")
        if status == 200:
            meta = json.loads(body)["metadata"]
            check(meta["title"] == p["title"], f"{pid}: title differs from Zenodo")
            check(meta["publication_date"] == p["date"].isoformat(), f"{pid}: date differs from Zenodo")
            check(meta["version"].lstrip("v") == p["version"], f"{pid}: version differs from Zenodo")
        else:
            check(False, f"{pid}: Zenodo API returned {status}")


def re_meta(html):
    for tag in re.findall(r"<meta\b[^>]*>", html):
        yield {k: unescape(v) for k, v in re.findall(r'([\w:-]+)="([^"]*)"', tag)}


def main():
    site, pubs = load()
    check(DIST.is_dir(), "dist/ is missing: run python build.py first")
    if not errors:
        pages = check_html(site)
        check_publications(pubs, pages["index.html"])
        check_structured_data(site, pubs, pages["index.html"])
        check_crawling(site, pubs)
        check_privacy()
        if "--online" in sys.argv[1:]:
            check_online(site, pubs, pages)
    print(f"{len(errors)} problem(s)" if errors else "All checks passed")
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
