# Research homepage of Jesse Sunil

Source of <https://jessesuniljs1-collab.github.io/>, the publication list of Jesse Sunil (independent researcher, ORCID [0009-0004-9419-5159](https://orcid.org/0009-0004-9419-5159)).

Each paper has its own website and repository. This site only lists them:

| Paper | Article page | Repository |
|---|---|---|
| Threshold factors of rational approximations to the exponential grow quadratically | [threshold-factors](https://jessesuniljs1-collab.github.io/threshold-factors/) | [threshold-factors](https://github.com/jessesuniljs1-collab/threshold-factors) |
| The no-show paradox with five alternatives: nine voters suffice, six do not | [noshow-five-alternatives](https://jessesuniljs1-collab.github.io/noshow-five-alternatives/) | [noshow-five-alternatives](https://github.com/jessesuniljs1-collab/noshow-five-alternatives) |

## Work on the site

You need Python 3.11 or later. There is nothing to install.

```sh
python build.py --serve     # build into dist/ and open http://localhost:8000/
python check.py             # offline tests
python check.py --online    # also check every external link, the PDFs, the article pages and Zenodo
```

| Path | Contents |
|---|---|
| `data/publications.toml` | All papers: the single source for the page, the structured data, `publications.bib` and the sitemap index |
| `data/site.toml` | Author, research interests, profiles, date of the last change |
| `src/` | Page template, styles, the script for the light/dark button, one figure per paper |
| `static/` | Files copied as they are: icons, social card, Search Console file |
| `build.py`, `check.py` | Build and tests |

## Add a paper

1. Publish the paper's own site first, at `https://jessesuniljs1-collab.github.io/<name>/`. It needs the abstract with `id="abstract"`, the PDF in the same folder, the Google Scholar `citation_*` tags, a canonical URL, a `sitemap.xml`, and a link to this homepage. The two existing article sites are good models.
2. Copy a `[[publication]]` block in `data/publications.toml` and fill it in. Use the title, date and BibTeX of the article page exactly. Get `pdf_sha256` with `sha256sum` (on Windows: `Get-FileHash`).
3. Mark each finding `proven`, `lean`, `computer` or `open`, as the paper does. Say so in the text when Lean covers only part of a result.
4. If one figure states the result well, add it to `src/figures/` as an HTML fragment and name it in `figure`. Otherwise leave `figure` out.
5. If AI was used, or was used differently, update the section "Verification and use of AI" in `src/index.html`.
6. Set `updated` in `data/site.toml` to today.
7. Run `python build.py`, `python check.py --online`, and look at the page in both colour modes and on a narrow window. Commit and push to `main`.

For a new version of a paper, change its `version`, `date`, `pdf_sha256`, DOIs and BibTeX, and follow steps 6 and 7.

## Deployment

`main` holds the source and `gh-pages` holds the built site, which GitHub Pages serves. Every push to `main` runs [`publish.yml`](.github/workflows/publish.yml): it builds, tests, commits the result to `gh-pages` and requests a Pages build. If a test fails, nothing is published. [`check-links.yml`](.github/workflows/check-links.yml) runs the online tests every Monday.

Do not edit `gh-pages` by hand: the next deployment overwrites it.

## Things that affect the article sites

This repository serves the root of the host, so some changes here reach every site under it:

- **`robots.txt`** applies to the whole host. A `Disallow` rule could remove the papers from Google and Google Scholar. The tests reject one.
- **A custom domain** set on this repository would also move every article site to that domain. Do not set one without a plan for the existing URLs.
- **A folder in `static/`** must not have the name of an article site.
- **`google5dea1f22b8476f66.html`** and the `google-site-verification` tag prove ownership in Google Search Console. Keep both.

Paper-specific `citation_*` tags belong on the article pages only. Google Scholar reads one paper per page, and the tests reject such tags here.

## Privacy

`check.py` searches the repository and the built site for local paths, email addresses, tokens and private links. Put further private terms, one per line, in a file named `.private-terms`. Git ignores that file.

## Licence

The text of the site is licensed under [CC BY 4.0](LICENSE-CC-BY-4.0.md), the code under [MIT](LICENSE). Each paper states its own licence.
