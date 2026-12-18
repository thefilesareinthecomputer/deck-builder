# The build workflow, step by step

The engine owns layout, styling and validation. You write content; the engine checks and builds it.

## Where things live

First run `deck-builder project paths --json`. It reports the active config, workspace, deck
names, output root, default brand and bundled fonts. Use `project paths <name>` for one deck.
The table below uses the defaults. Substitute the actual paths from the command. The config
records `workspace` relative to the project or as an absolute path. Optional `decks_dir` and
`output_dir` select separate folders inside it. Inputs live under each deck's `source/`.

The examples assume the folder holding `deck-builder.toml` as the current directory.
The CLI also discovers the config from subfolders. Pass agents the paths reported by
`project paths`. `<deck>` is the deck's folder name, short, lowercase and hyphenated
(`q3-review`), which also names its built file; `<slug>` is a brand's short name. AGENTS.md, the skills and the agent files point here rather than
restating this map.

**Inputs: what the user supplies.** Agents read these and never edit them.

| Path | Holds |
|---|---|
| `workspace/decks/<deck>/source/` | The documents, notes, transcripts and data the deck is drawn from, with dated file names. The one exception to read-only: the main agent adds `grounding-<date>.md` here for facts from outside the workspace (the `deck-builder` skill says how) |
| `workspace/brands/<slug>/references/` | Past decks the user considers good, for design reference only |
| A folder outside the workspace, such as a vault | The decomposer and the storyteller read it where it is, given its path. The MCP tools take only paths inside the workspace, so the main agent copies what an engine command needs into `source/` first, and only files the user supplied or named |

Images and brand files the user hands over (screenshots, photos, a brand guide, logos, icons, a
template) are inputs too, but they have to be staged inside the workspace before an agent can use
them, and only the main agent can copy them there: the subagents can write only text files.

**Staging: what agents and the user write, and the engine reads.**

| Path | Holds | Written by |
|---|---|---|
| `workspace/decks/<deck>/deck.md` | The deck's one content file (or `deck.xlsx`) | The user, the main agent or `deck-builder-agent` |
| `workspace/decks/<deck>/assets/` | Images the deck places; screenshots in `assets/screenshots/` | The main agent copies the user's files in |
| `workspace/decks/<deck>/<rows>.csv` | Data for a bulk build, one deck per row, beside the deck | The user or the main agent |
| `workspace/decks/<deck>/outline.md` | The storyline with a source for every slide, and open questions | `deck-decomposer-agent` |
| `workspace/decks/<deck>/storyboard.md` | The arc, the title spine and each slide's visual form | `deck-storyteller-agent` |
| `workspace/decks/<deck>/deck.draft.md`, `outline.draft.md`, `storyboard.draft.md` | A subagent's draft when the file already exists. The main agent shows the user the difference and, with their OK, replaces the original with it | The decomposer or the storyteller |
| `workspace/decks/<deck>/import-report.md` | What `import` placed, couldn't place, or dropped | `import`, into a new deck folder |
| `workspace/decks/<deck>/notes.md` | Working notes: decisions, open items, owner, status. Never the deck's speaker notes | The user or an agent |
| `workspace/scratch/<deck>/` | Disposable files for one deck: saved `docs` topics for the decomposer and the storyteller, a backup copy of `deck.md` before an edit | The main agent |
| `workspace/scratch/brand-<slug>/` | A new kit's `brand.yaml` and copies of the user's logos, icons, guide and template, until `brand init` or `brand adopt` copies them into the kit; the brand agent's test deck | The main agent and `deck-brand-agent` |

Everything in `workspace/scratch/` is safe to delete once the work it was for is done.

**Outputs: what the engine writes.** Never edit these; change the inputs and rebuild.

| Path | Holds |
|---|---|
| `workspace/out/<deck>.pptx` | The built deck. A deck file not named `deck.md`, `deck.xlsx` or `deck.csv` builds as its own file name instead. Front matter `output:` changes the name, relative to the deck file and inside its folder or `workspace/out/` (`output: ../../out/<deck>-v2.pptx`) |
| `workspace/out/<deck>.manifest.json` | What the build placed, read by `render` and the next build |
| `workspace/out/<deck>.render/` | `deck.pdf`, `slide-NN.png` per slide and `contact-NN.png` sheets, from `check --render` or `render` |
| `workspace/out/<deck>/` | A bulk build: one `.pptx` per data row, named by `--name` |
| `workspace/brands/<slug>/` | The brand kit: `brand.yaml`, `assets/`, and the generated `tokens.yaml` and `template.potx`, written by `brand init`, `brand adopt` or `import --adopt` into the first `brand_paths` folder |
| `workspace/brands/<slug>/backups/<time>/` | The whole kit as it was, copied before any `--force` replaces part of it |
| `workspace/.cache/` | Derived assets such as recolored icons |

`deck-builder init` creates `workspace/brands/`, `workspace/decks/`, `workspace/out/` and
`workspace/.cache/`, the `neutral` brand and the example decks, each with an empty `source/`; the
agent or the user creates the other folders when they're first needed (`workspace/scratch/` included). To keep brand kits somewhere else, add the folder to `brand_paths` in
`deck-builder.toml`. For history, keep the workspace in its own git repo rather than dated copies
beside `deck.md`.

**Inspecting and controlling paths from the CLI:**

- `deck-builder paths [deck]` prints every resolved workspace path (and, for a deck, its `source/`, `deck.md`, `assets/`, `assets/screenshots/`, `notes.md`, `.pptx`, `.manifest.json`, and `.render/` paths with `[exists]`/`[missing]`).
- `deck-builder new <name> [--brand <slug>] [--dir <folder>] [--title <title>]` scaffolds a clean deck folder (`source/`, `assets/`, `assets/screenshots/`, and a valid starter `deck.md`).
- `deck-builder stage <deck> <files...> [--as source|asset|screenshot]` copies user inputs into the deck folder without touching the originals and prints the exact relative reference to use in `deck.md`.
- `deck-builder check <deck> --render -o <path>` directs the `.pptx`, `.manifest.json`, and `.render/` to `<path>` in one step.

## The steps

`project init`, `project doctor` and `project paths` handle setup and discovery. The `deck` group
covers new, stage, check, build, render, import, convert and fix-text. Direct commands still work.
For source commands a bare name resolves to a local path first, then to the configured deck folder.
Use an explicit file if a folder holds more than one source. Render takes an existing PowerPoint file.

Before building, read the titles and layout choices in order. `deck check <name> --spine` gives a
source-only view of a draft. A source-note marker means that a nonempty source line exists.
Check the actual evidence. There is no extra approval step for routine builds.

Automatic rendering uses installed PowerPoint for Mac first, otherwise LibreOffice. Set
`[render]` backend to `"libreoffice"` to opt out, or use `--backend libreoffice` for one run.
Automation permission errors require a user decision. PowerPoint remains unverified.

1. Pick a brand: `deck-builder brand list`, then `deck-builder brand show <slug>` (or `--compact` for a dense one-line-per-layout cheat sheet) for its layouts,
   fields and budgets. Only those layouts exist.
2. Scaffold and stage: `deck-builder new <deck> --brand <slug>`, then `deck-builder stage <deck> <files...>` for any user docs, photos or screenshots, or edit `workspace/decks/<deck>/deck.md` directly (`deck-builder docs deck-md`).
3. Validate, build and render in one step: `deck-builder check workspace/decks/<deck> --render` (add `-o <path>` to control where the `.pptx` and `.render/` land). Fix every issue by editing content: move text
   to a layout with room, split a slide, or move detail to the speaker notes, cutting only whole
   points (`deck-builder docs voice`). `deck-builder explain <CODE>` gives the cause and fix for any code.
4. Inspect only what needs attention: `check --render` reports `changed_slides`, `changed_notes`, and `flagged_slides`. On a rebuild after a small edit, open only the PNGs for flagged and changed slides plus the contact sheets, not the whole deck.
5. Fix flagged slides in the deck file and run step 3 once more. That run is the last: fix
   nothing after it, and report what's left.

Use `deck-builder deck check <name> --render --json` for the mechanical pass. Inspect the
`contact_sheets` and `review_pngs` directly. MCP `check` with `render: true` or `render` accepts
`preview: true` for the first sheet as an image alongside JSON. No desktop capture is needed.

For an existing .pptx: `deck-builder import old.pptx workspace/decks/<new deck> --brand <slug>` writes
`deck.md`, its images and `import-report.md` into a new deck folder, and the steps above rebuild it on
the brand. The report and `import --json` (`hidden_slides`) name the slides the original hid; deck.md
can't hide a slide, so cut the ones the audience shouldn't see. For one deck per data row:
`deck-builder build workspace/decks/<deck> --data workspace/decks/<deck>/rows.csv --name '{{client}}.pptx'`.

For team editing: `deck-builder convert workspace/decks/<deck>/deck.md workspace/decks/<deck>/deck.xlsx`,
share the workbook, then build the `.xlsx`. Converting back loses nothing.

Add `--json` to any command but `mcp` for one machine-readable object. Exit codes: 0 success,
1 validation issues, 2 usage or environment problems.
