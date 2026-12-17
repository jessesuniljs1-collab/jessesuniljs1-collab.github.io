# Design guide

The homepage and every paper page share two files served by this repository: [`static/style.css`](static/style.css) and [`static/theme.js`](static/theme.js). A change to either changes all the sites, so look at each of them before you push. Browsers keep the old files for up to ten minutes after a deployment.

## Principles

- The text comes first. Nothing on a page is there only to decorate it.
- Every result shows how it was established. That is the one distinctive element; the rest stays quiet.
- A figure is drawn from the paper's own data and states one result.
- Pages work without JavaScript, on a phone, with a keyboard, and in print.

## Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| `--paper` | `#fff` | `#000` | background |
| `--ink` | `#14233c` | `#f2f2f2` | text, PDF button |
| `--ink-2` | `#4b5b74` | `#adadad` | secondary text |
| `--blue` | `#1f56a3` | `#8ebcf5` | links |
| `--line`, `--wash` | `#ccd6e3`, `#e9f0f8` | `#3a3a3a`, `#1f1f1f` | rules, pale fills |

Charts use `--chart-1` (blue), `--chart-2` (orange) and `--chart-3` (grey), in that order, and name each line next to it. They pass a colour-blindness check on both backgrounds. Do not add another hue to the pages themselves. The page follows the system setting until the reader uses the button, which stores the choice for all the sites.

## Type

Palatino for reading and titles, the system sans-serif for facts, labels and navigation. Both are already on the reader's device, so there are no font files to load. Headings are in sentence case.

## Layout

`.row` is a margin column (13rem) and a text column (at most 42rem). The margin holds facts about the text: status, version, date, and the contents of a paper page. Below 56rem it becomes one column.

## Components

| Class | What it is |
|---|---|
| `.bar` | Site navigation, the same on every page. The homepage leaves out the name, which is its title. |
| `.actions`, `.pdf` | Links to a paper. The PDF comes first and is the only button. |
| `.facts` | Status, version, date and field, in the margin |
| `.entry` | A paper on the homepage |
| `.paper-title`, `.toc`, `.paper-body` | Parts of a paper page |
| `.findings` | Results, each with its status |
| `.status-key` | How each kind of result was verified |
| `.data`, `.scroll` | Tables of values, and the wrapper for wide ones (`.data.wide`) |
| `.chart`, `.strip` | Figures. The homepage shows the same figure as the paper page. |

## Status marks

The mark is the tombstone that ends a proof. It always stands next to its meaning in words.

| Mark | Class | Meaning |
|---|---|---|
| solid | `.mark.proven` | written proof in the paper |
| solid blue | `.mark.lean` | formal proof accepted by the Lean kernel; say what it covers |
| half filled | `.mark.computer` | exact or exhaustive computation |
| outlined | `.mark.open` | not settled |
