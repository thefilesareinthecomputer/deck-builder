---
name: deck-onboard
description: >-
  Walks a new user through setting up deck-builder after cloning - checking dependencies and
  render backends with doctor, creating the workspace with init, choosing a brand path (skip,
  bring your own template, starter, or full brand kit), and building and rendering a first
  deck. MUST be used the first time deck-builder runs in a clone, when no deck-builder.toml
  resolves, when the user asks to set up, install, onboard or get started, and when doctor
  reports a missing tool. Also installs the skills for use from other repos on request.
license: MIT
---

# deck-onboard

Assume the user may not be technical. Explain each step in a sentence before running it, run
one step at a time, and wait for them whenever a step needs them to install something or
make a choice.

## 1. Check the machine

```
uv sync                         # from the repo root; installs the Python dependencies
uv run deck-builder doctor
```

`doctor` lists each requirement as `ok`, `missing`, `optional`, `unverified` or `stale`, with the install
command after `fix:`, and ends with whether building is ready and which renderer will be used.
If `uv` is missing, offer two paths and let them pick: install uv (https://docs.astral.sh/uv/, one
command), or skip it with `pip install` of a release tag with that tag's `constraints.txt` (`-c`) in a
virtual environment, as step 2 describes (Python 3.11 or later). Without uv, run `deck-builder doctor` instead, and use `deck-builder` wherever a
step below says `uv run deck-builder`; the step 2 install is then already done. Offer the install
command for anything missing and wait for the user to run it or approve it. What each tool is for:

| Tool | Needed for |
|---|---|
| poppler | Rendering and overflow measurement |
| LibreOffice | Open-source fallback or explicit choice |
| Microsoft PowerPoint | Preferred by `auto` on Mac when installed. Still unverified |

Building and checking decks needs none of these. Without poppler and a renderer, the user can
build but not see renders.

With PowerPoint installed, `doctor` shows it as `unverified`: its render backend hasn't been
proven on a real Mac yet. With their OK, `uv run deck-builder doctor --powerpoint` tests it; this
opens PowerPoint, and the first time macOS asks to let the app running Claude Code control it.
If they denied it, walk them to System Settings > Privacy & Security > Automation and have them
allow it. `scripts/probe_powerpoint.sh <deck.pptx>` runs the full check of that backend.

## 2. Remember the project

Run `deck-builder project paths --json` from the project. Reuse a matching project config.
If the result is missing, inherited from another project or only a personal fallback, ask once
where to keep the workspace, source decks and delivery files, which brand to use by default,
and whether they prefer LibreOffice. Offer the defaults together. Ask only about missing choices.

Use `deck-builder project init` from the project root. Add `--workspace <folder>` for a dedicated
location elsewhere. For custom subfolders, write the agreed `workspace`, `decks_dir`,
`output_dir`, `default_brand` and `[render]` backend in the project's new `deck-builder.toml`
before running init. Deck and output directories are separate children of the workspace.
Do not replace an existing config. Confirm the result with `project paths` and use its resolved
paths throughout. Stage only named files. Never scan a project for documents on your own.

Then install the CLI on their PATH, with their OK: a release pinned to its tag with that tag's
`constraints.txt`, as the README's Install section shows (the newest version in `CHANGELOG.md`).
From the clone that's one chained command, so a failed step stops it before the install:
`c="$(mktemp)" && git -C <clone> fetch --tags && git -C <clone> show "v<version>:constraints.txt" > "$c" &&
uv tool install --reinstall "git+file://<clone>@v<version>" -c "$c"`. Never `--editable`, and never without `-c`. Without uv, `pip install`
the same tag with the same `-c` in a virtual environment; any Python 3.11 or later works. The subagents have no shell and run
the engine through `deck-builder mcp`, so they need it. Confirm with `deck-builder doctor`, run from
the folder they'll start Claude Code in: the `agent tools (mcp)` and `agent preflight` rows should be
`ok`. The preflight starts the server the way each agent file does, from that folder, so it fails
when no `deck-builder.toml` is at or above it. To use the skills in their other Claude Code projects too,
run `deck-builder skills install`, show them the plan it prints, and rerun with `--yes` after they
agree. It links the skills and agents that ship with the installed release.

## 3. Choose a brand path

Ask which fits, in plain words:

1. **Skip for now:** use the neutral example brand and see a deck first.
2. **Bring your own template:** they have a `.potx` or `.pptx` to build in.
3. **Starter brand:** their colors, fonts and logo on a standard layout set; improve later.
4. **Full brand kit:** palette, fonts, logos, icons, layouts, voice and rules, then polish in
   PowerPoint.

Options 2 to 4 hand off to the `deck-brand` skill, which comes back here when the kit passes
`deck-builder brand check`.

## 4. First deck

Build the bundled example on neutral. For another compatible brand, add `--brand <slug>`.

```
uv run deck-builder deck check how-it-works --render
```

That builds `workspace/out/how-it-works.pptx`, renders it, and writes the slide PNGs and a
contact sheet to `workspace/out/how-it-works.render/`. Open `contact-01.png` with them and say
what they're looking at, then point them at the `.pptx` to open in PowerPoint or Keynote. When
`doctor` showed no render backend, run `uv run deck-builder build workspace/decks/how-it-works` instead,
which builds the same `.pptx` without the slide images, and name the missing renderer or poppler tools.
`workspace/decks/bulk-outreach/` is the one-deck-per-row example; its `deck.md` names the command.
Then show the workflow for their own decks: `uv run deck-builder docs workflow`, which starts with the
map of where their source files, drafts and built decks live.

## 5. Optional: use from other repos

With the CLI installed (step 2), `deck-builder skills install` (the installed tool, not `uv run`,
which would link the clone's working tree) shows the links it would create in `~/.claude` for the
skills and the agents; with their OK, rerun it with `--yes`. It refuses until `deck-builder` is on
their PATH. The links point into the installed release, so installing a newer release updates them
everywhere. Other repos can keep their own `deck-builder.toml` with
`brand_paths` pointing at their brand kits.
