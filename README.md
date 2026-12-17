# Research homepage of Jesse Sunil

Source of <https://jessesuniljs1-collab.github.io/>, the publication list of Jesse Sunil (independent researcher, ORCID [0009-0004-9419-5159](https://orcid.org/0009-0004-9419-5159)).

Each paper has its own page and repository. The homepage lists them briefly, and the paper pages use the stylesheet and the light/dark button from here:

| Paper | Paper page | Repository |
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
| `data/publications.toml` | All papers: the single source for the homepage list, the structured data, `publications.bib` and the sitemap index |
| `data/site.toml` | Author, research interests, profiles, date of the last change |
| `src/` | Homepage and 404 templates, and one figure per paper, the same as on the paper page |
| `static/` | Files copied as they are: shared stylesheet and theme script, icons, social card, Search Console file |
| `paper-template/` | Starting point for the page of a new paper |
| `build.py`, `check.py` | Build and tests |
| [`DESIGN.md`](DESIGN.md) | Design guide: colours, type, layout, components |

## Add a paper

1. Create a public repository `<name>` for the paper. Copy `paper-template/` to its `gh-pages` branch, fill in the parts in `{{double braces}}`, and put the PDF in the same folder. Serve that branch with GitHub Pages. Results, verification, use of AI and citation belong on this page.
2. Copy a `[[publication]]` block in `data/publications.toml` here and fill it in. Use the title, date and BibTeX of the paper page exactly. Get `pdf_sha256` with `sha256sum` (on Windows: `Get-FileHash`).
3. If one figure states the result, copy it from the paper page to `src/figures/` as an HTML fragment, with absolute links, and name it in `figure`. Otherwise leave `figure` out.
4. Set `updated` in `data/site.toml` to today, and update the research interests if needed.
5. Run `python build.py` and `python check.py --online`. Look at the pages in light and dark mode and in a narrow window. Commit and push to `main`.

For a new version of a paper, change its `version`, `date`, `pdf_sha256`, DOIs and BibTeX, and follow steps 4 and 5.

## Deployment

`main` holds the source and `gh-pages` holds the built site, which GitHub Pages serves. Every push to `main` runs [`publish.yml`](.github/workflows/publish.yml): it builds, tests, commits the result to `gh-pages` and requests a Pages build. If a test fails, nothing is published. [`check-links.yml`](.github/workflows/check-links.yml) runs the online tests every Monday.

Do not edit `gh-pages` by hand: the next deployment overwrites it.

## Things that affect the paper pages

This repository serves the root of the host, so some changes here reach every page under it:

- **`static/style.css` and `static/theme.js`** are used by every paper page. Do not rename or move them.
- **`robots.txt`** applies to the whole host. A `Disallow` rule could remove the papers from Google and Google Scholar. The tests reject one.
- **A custom domain** set on this repository would also move every paper page to that domain. Do not set one without a plan for the existing URLs.
- **A folder in `static/`** must not have the name of a paper page.
- **`google5dea1f22b8476f66.html`** and the `google-site-verification` tag prove ownership in Google Search Console. Keep both.

Paper-specific `citation_*` tags belong on the paper pages only. Google Scholar reads one paper per page, and the tests reject such tags here.

## Privacy

`check.py` searches the repository and the built site for local paths, email addresses, tokens and private links. Put further private terms, one per line, in a file named `.private-terms`. Git ignores that file.

## Licence

The text of the site is licensed under [CC BY 4.0](LICENSE-CC-BY-4.0.md), the code under [MIT](LICENSE). Each paper states its own licence.
