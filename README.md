<h1 align="center">deck-builder</h1>

<p align="center">
  Write your slides in markdown or Excel and get back a real, editable PowerPoint deck on your own brand template.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2EA44F">
</p>

<p align="center">
  <a href="#install"><b>Install</b></a> &nbsp;|&nbsp;
  <a href="#quick-start"><b>Quick start</b></a> &nbsp;|&nbsp;
  <a href="#write-a-deck"><b>Write a deck</b></a> &nbsp;|&nbsp;
  <a href="#brands"><b>Brands</b></a> &nbsp;|&nbsp;
  <a href="#claude-code"><b>Claude Code</b></a> &nbsp;|&nbsp;
  <a href="#updating"><b>Updating</b></a>
</p>

<br>

<p align="center">
  <img src="docs/images/hero.png" width="100%" alt="Three slides from the how-it-works example deck in a dark brand kit with blue accents, fanned out on a dark panel. At the back, four blue arrows for the steps write, check, build and render; in the middle, a bar chart of how much text each layout holds; in front and whole, a slide titled Every slide starts as a few lines of text, showing the complete deck.md source of a slide on a dark code panel, with a takeaway band that reads Each heading starts a slide, and the lines under it fill its fields.">
</p>
<p align="center"><sub>Slides from <code>how-it-works</code>, the example deck every new workspace starts with, built in a dark brand kit. Every word, step and chart bar is still editable in PowerPoint.</sub></p>

<br>

> [!TIP]
> **Using Claude Code?** Just ask: "set up deck-builder", "make a deck from these notes", "fix the fonts in this deck".

You write the content, and deck-builder puts it into your PowerPoint template, so fonts, colors and layout always come from your brand. When something doesn't fit, `check` says what's wrong and how to fix it.

- **Built on your template.** Generate a brand kit from your colors, fonts and logo, or adopt your team's template.
- **Markdown or Excel.** `deck.md` and `deck.xlsx` convert back and forth without losing anything.
- **Native and editable.** Real text, charts, tables, speaker notes and alt text, never a flattened picture.
- **Repeatable.** The same input always builds the same file, and the engine never goes online.
- **Render checks.** Each render measures where every word landed and flags only the slides that need a look.

## Install

You need Python 3.11 or later and [uv](https://docs.astral.sh/uv/) (or pipx, below). Rendering uses poppler and either PowerPoint for Mac or LibreOffice. Run `deck-builder doctor` to see what's missing.

Install a release, pinned to its tag, so `deck-builder` is on your PATH for you and for Claude Code's agents. Pick the newest version in the [changelog](CHANGELOG.md); releases from v0.3.0 on can be installed this way.

From GitHub, with no clone:

```bash
V=0.3.3   # the release to install
uv tool install "git+https://github.com/thefilesareinthecomputer/deck-builder@v$V" \
  -c "https://raw.githubusercontent.com/thefilesareinthecomputer/deck-builder/v$V/constraints.txt"
```

From a clone, which stays on whatever branch it has checked out:

```bash
V=0.3.3
c="$(mktemp)" && git -C <clone> fetch --tags \
  && git -C <clone> show "v${V}:constraints.txt" > "$c" \
  && uv tool install --reinstall "git+file://<clone>@v$V" -c "$c"
```

`mktemp` gives the pins a file only you can write, and the `&&` chain stops before the install if the tag or its `constraints.txt` can't be read, so nothing installs without its pins.

Then, optionally, `deck-builder skills install --yes` links the skills and agents that ship with the release into `~/.claude`, so every Claude Code project has them.

Why the `-c`: `uv tool install` ignores `uv.lock` and would resolve the newest version of every dependency. `constraints.txt` at the tag holds the versions that release was tested with. Don't install with `-e` (`--editable`): an editable install runs from the source folder, so a branch switch, an edit or a moved folder changes or breaks the tool, and harnesses that sandbox tools refuse it. To try deck-builder without installing it, run `uv run deck-builder ...` in a clone.

## Quick start

```bash
deck-builder init --dir ~/decks       # a workspace: config, the neutral brand, two example decks
cd ~/decks
deck-builder deck check how-it-works --spine
deck-builder deck check how-it-works --render
```

This checks, builds and renders the example deck, a short tour of how deck-builder works. The `.pptx` goes to `workspace/out/`, with slide images and a contact sheet in `workspace/out/how-it-works.render/`. Flagged slides get a red border. Open the deck's `deck.md` beside the built file to see how each slide is written.

## How to drive this repo's CLI

Use `project paths` to find the project, available decks, bundled fonts and output folder. On first use, `project init --workspace presentations` saves the location in `deck-builder.toml`. Its optional `decks_dir` and `output_dir` are relative to that workspace. Run commands from any project subfolder.

```bash
deck-builder deck new forecast --brand neutral
deck-builder deck stage forecast orders.csv
# Write the claims and evidence in deck.md.
deck-builder deck check forecast --spine
deck-builder deck check forecast --render
```

The spine lists each title, layout and presence of a source note. Read it before building. The render returns the PowerPoint, PDF, contact sheets and paths to changed or flagged slides. Automatic previews prefer LibreOffice. PowerPoint for Mac is the fallback and can be selected with `--backend powerpoint`. Native PDF export can fail even when the deck opens. Building an editable presentation needs neither renderer.

The short commands below remain supported. Claude Code's agents usually run these commands for you, but every one works by hand. The paths in the examples assume you are in the folder containing `deck-builder.toml`.

| Command | What it does |
|---|---|
| `deck-builder init --dir <folder>` | Creates a workspace: config, the `neutral` brand and the example decks |
| `deck-builder paths [deck]` | Prints resolved workspace and per-deck input, staging and output paths |
| `deck-builder new <name> [--brand <slug>]` | Scaffolds a clean deck folder (`source/`, `assets/`, `assets/screenshots/`, starter `deck.md`) |
| `deck-builder stage <deck> <files...>` | Copies user files or images into `source/`, `assets/` or `assets/screenshots/` and prints `deck.md` refs |
| `deck-builder doctor` | Checks what's installed, such as LibreOffice and poppler for rendering |
| `deck-builder check <deck> --render [-o <path>]` | Checks a deck, then builds, renders and measures it, reporting changed and flagged slides |
| `deck-builder build <deck>` | Builds the `.pptx` into `workspace/out/` (or `-o <path>`) and reports changed slides |
| `deck-builder render <file.pptx>` | Renders any `.pptx` to slide images and a contact sheet |
| `deck-builder convert <in> <out>` | Converts a deck between `.md`, `.xlsx` and `.csv` without losing anything |
| `deck-builder import <file.pptx> <folder> --brand <slug>` | Turns an existing deck back into `deck.md` on one of your brands |
| `deck-builder brand list` | Lists the brands by slug, the short name a deck's `brand:` line uses |
| `deck-builder brand show <slug> [--compact]` | Shows a brand's layouts, its fields and each field's budget (`--compact` prints one line per layout) |
| `deck-builder brand init <slug> --from brand.yaml` | Makes a brand kit from your colors, fonts and logo |
| `deck-builder brand adopt <slug> --template <file.potx>` | Makes a brand kit from your team's existing template |
| `deck-builder docs` | Lists the reference topics; `deck-builder docs deck-md` prints the deck format |
| `deck-builder explain <CODE>` | Gives the cause and fix for an issue code |

The rest are for less common jobs: `brand check`, `brand copy` and `brand add-asset` for kits, `inspect` and `assets` to look inside a template, deck or kit, `fix-text` for invisible characters, `schema` for the JSON Schemas, and `skills` and `mcp` for Claude Code. `deck-builder --help` lists every command, and `deck-builder <command> --help` gives each one's arguments and flags.

**Reading the output.** Each problem prints on its own line with its severity, issue code, file and line, slide and field, and what's wrong. A last line sums up, and names the `explain` command for the fix:

```
error BUDGET_CHARS deck.md:6 slide 1 title: 79 chars, budget 42
for the fix: deck-builder explain BUDGET_CHARS
failed check deck.md: 1 slide, 1 error, 0 warnings
```

Errors stop the build; warnings don't. With `--render`, the summary also names the slides to look at, and the contact sheet in `workspace/out/<deck>.render/` gives each one a red border. [docs/issue-codes.md](docs/issue-codes.md) lists every issue code.

**Exit codes.** `0` means success, `1` means issues to fix in the deck, and `2` means a usage or setup problem, such as a deck that isn't there. Every command except `mcp` takes `--json` and then prints one JSON object instead, with `ok` and an `issues` list, for scripts.

## Write a deck

Each `##` heading starts a slide, and `layout:` picks one of the brand's layouts. `key: value` lines fill that layout's fields, `### name` starts a named field (like each card's bullets), and the rest goes into the body:

````markdown
---
brand: dumbder-nifftlin
title: Dumbder Nifftlin Paper Co. Q3 review
kicker: Q3 review
---

## Dumbder Nifftlin Paper Co. Q3 review
layout: title
subtitle: Volume grew in Q3, and Q4 adds three services

## Q4 adds three services
layout: cards-3
kicker: Q4 plan
label1: Monthly invoicing
footer1: "Target: 40 accounts"
label2: Same-day delivery
footer2: "Target: 95% same-day"
label3: Recycled reporting
footer3: "Target: 12 accounts"
takeaway: They add about 9% to Q4 revenue

### body1
- Accounts get one invoice a month
- Every account has it by December

### body2
- The north region starts in October
- Customers track every order

### body3
- Invoices show the **recycled** share
- Accounts get a quarterly summary

## Core-line shipments grew every month in Q3
layout: chart
kicker: Volume
subtitle: September set a record for the core line
takeaway: Specialty held flat, so all the growth came from the core line

```chart
type: column
number_format: '#,##0'
labels: true
categories: [Jul, Aug, Sep]
series:
  - name: Core line
    values: [9800, 10400, 11250]
  - name: Specialty
    values: [3100, 3050, 3120]
```

Notes:
Source: the Q3 shipment ledger.
````

Field values are YAML, so quote any value containing `: `. To try this in the quick-start workspace, change the brand to `neutral`.

The deck holds only content. Change its `brand:` line, or pass `--brand <slug>`, and the same content builds in a different design:

<p align="center">
  <img src="docs/images/brands.png" width="100%" alt="The chart slide from the example, Core-line shipments grew every month in Q3, built in three dark brand kits and fanned out on a dark panel: white and gray at the back, teal in the middle, and blue in front, each with its title, column chart and takeaway band in the kit's color.">
</p>
<p align="center"><sub>The chart slide from the example, built in three brand kits.</sub></p>

Every field has a budget: the most text that fits its box. `deck-builder brand show <slug>` lists them. When a slide goes over budget or names a missing layout or image, `check` reports an issue code, and `deck-builder explain <CODE>` gives the fix.

The format also handles highlighted code blocks, screenshots and photos, one slide per row in `deck.xlsx`, and one deck per row with `build --data rows.csv`. `deck-builder docs deck-md` has the full format.

## Fix up an existing deck

To clean up a deck's fonts, colors and slide numbers, or move it onto your brand, import and rebuild it:

```bash
deck-builder import old.pptx workspace/decks/refresh --brand <slug>
deck-builder check workspace/decks/refresh --render
```

Your original file is never touched. Anything that doesn't fit a layout field, like SmartArt, goes into `import-report.md` and the slide's speaker notes. The report also lists the slides the original hid, since the rebuilt deck shows them.

## Brands

```
brands/<slug>/
  brand.yaml       # palette, fonts, logos, icons, voice, lint rules, mode and type scale
  assets/          # logos and icons
  template.potx    # generated: masters, layouts, theme
  tokens.yaml      # generated: layouts -> placeholders, budgets, table and chart styling
```

| Starting point | Command |
|---|---|
| Your colors, fonts and logo | `deck-builder brand init <slug> --from brand.yaml` |
| An existing template | `deck-builder brand adopt <slug> --template client.potx`, then a test render tunes the budgets |
| Nothing yet | The `neutral` brand that `init` creates |

Generated kits follow one design standard built on WCAG 2.2 AA, and `brand check` flags low contrast, colorblind-unsafe chart colors and small type. The default `generate.mode: projected` keeps text at 18 pt or more; `read` suits decks read on screen. `deck-builder docs design` has the full rules.

Set `generate.theme: dark` in `brand.yaml` to keep the dark background across title, section and closing slides. The kit uses ink for headings, a short accent rule on dividers and the surface color for takeaway bands.

For local use, the package includes 50 starter icons. It also includes the Carlito font family under the [SIL Open Font License](src/deck_builder/data/fonts/OFL.txt). LibreOffice can see the bundled font unless you supply your own fontconfig. Install the matching fonts on PowerPoint machines before choosing Carlito. Decks reference font families and keep their text editable. The engine never fetches fonts or artwork.

`generate.layout_overrides` tunes individual headings and usage guidance without adding layout names. See `deck-builder docs brand-yaml`.

Kits are found through `brand_paths` in `deck-builder.toml`, so they can live in any folder.

## Claude Code

deck-builder ships skills and agents for Claude Code. Describe the deck from a brief or a folder of notes: the agents draft the storyline with you, build the deck and proofread the render before you see it. The brand skill sets up a kit from your colors, fonts and logo.

The agents can't run shell commands. They reach the engine only through its MCP server (`deck-builder mcp`), whose tools stay inside the workspace.

## Principles

- **Content in, design out.** Decks hold text, data and image references. Layout, type and color come only from the brand kit, and budgets are never loosened to make content fit.
- **Confined by default.** A deck reads images only from its own folder, a build writes only its own `.pptx`, and bulk data can't add slides or images. Imported decks are untrusted. The MCP server keeps its tools inside the workspace (and `brand_paths` for brand work) and refuses this clone's `src/`, `.claude/` and `.git/`. An agent's own Write and Edit tools are limited by its instructions, not by code.
- **Restraint.** Slide numbers, footers and status dots use the smallest mark that does the job.

## Updating

The [changelog](CHANGELOG.md) lists each release. An update is the install command from Install with the new version; a rollback is the same with an older one, back to v0.3.0. Releases before v0.3.0 have no `constraints.txt`, so the command stops with an error and installs nothing; installing one of them means installing it unpinned, and its `skills install` links skills from a clone instead of the package, so run it again after. Release tags never move, so a version always installs the same code. On each machine:

1. Run either install command with the new `V`, adding `--reinstall` to the GitHub one. Always pass `-c`: a reinstall without it drops every pin. `uv tool upgrade` never moves to a new tag, so it doesn't update a release.
2. Run `deck-builder skills install --yes` once if you linked the skills before v0.3.0, when they were linked from the clone. The links point into the installed tool, so later updates keep them current, and `doctor` says when they need relinking. Then restart open Claude Code sessions.
3. Run `deck-builder doctor`. It flags an outdated install, unlinked agents and kits made by an older version.
4. Read the release's "Upgrading" notes, then run `deck-builder check` on your decks.

Older brand kits keep working without the new layouts. `deck-builder brand init <slug> --force` upgrades a kit from its `brand.yaml`, replacing tuned budgets and template edits; it backs the kit up to `backups/` first and lists the budgets that changed. To try it on a copy, run `deck-builder brand copy <slug> <slug>-next` first. Upgrades never change adopted kits, and a rebuild won't overwrite a hand-edited `.pptx` without `--force`.

## Development

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, and [SECURITY.md](SECURITY.md) to report a vulnerability.

```bash
uv run pytest                          # unit, CLI and scenario tests, plus the render tier when LibreOffice is installed
uv run pytest -m render                # the render tier only
uv run pytest -n0 tests/unit/test_x.py # one process, for a debugger (the suite runs one worker per core)
uv run ruff check && uv run mypy
uv run python scripts/readme_images.py # regenerate the images in this README
```

In a clone, `uv run deck-builder ...` runs the working tree, and the installed tool stays on its release. The agents start their tools with `deck-builder mcp` from PATH, so to have them use the working tree too, run `uv sync`, then start Claude Code with the clone's environment first on PATH: `PATH="$PWD/.venv/bin:$PATH" claude`. `doctor` then warns that the agents run the clone's code.

To test a build of `develop` as an installed tool before a release, from a clean tree (no uncommitted or untracked files):

```bash
test -z "$(git status --porcelain)" && uv tool install --reinstall . -c constraints.txt
```

Its `deck-builder --version` shows the `.devN` version. Reinstall a release from Install to go back.

The demo brands in `tests/fixtures/demo-brands/` are the test and showcase brands. Releases follow the [release checklist](docs/release-checklist.md).

## License

Released under the [MIT License](LICENSE).
