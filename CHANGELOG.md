# Changelog

All notable changes to this project are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## Unreleased

### Fixed

- The README's install-from-a-clone command works in zsh. It wrote the tag as `"v$V:constraints.txt"`, which zsh reads as `$V` with a `:c` modifier, so the command stopped with a git error and installed nothing. It now uses `${V}`, which bash and zsh read the same way.

## 0.3.3 - 2026-12-19

### Dependencies

- `lxml` 6.1.3 to 6.2.1 and `xlsxwriter` 3.2.9 to 3.3.5 (both through `python-pptx`), and `rpds-py` 2026.6.3 to 2026.9.1 (through `jsonschema`), in `uv.lock` and `constraints.txt`. Tested by the full suite and the render tier.

## 0.3.2 - 2026-12-18

### Added

- A [PowerPoint compatibility test sequence](docs/powerpoint-compatibility.md) prepares isolated example decks and checks native PDF export and page counts.

- Grouped `project` and `deck` help keeps the short commands available. Projects remember their workspace and optional deck and output directories. `paths` lists available decks and the bundled font directory.
- `check --spine` lists titles, layouts and source-note presence before building. MCP `check` and `render` can include a contact sheet with `preview: true`.
- Per-layout heading and usage overrides, four local Carlito faces and 38 new starter icons bring the library to 50.

- `deck-builder paths [deck]` prints the resolved workspace and per-deck input (`source/`), staging (`deck.md`, `assets/`, `assets/screenshots/`, `notes.md`, `scratch/`), and output (`.pptx`, `.manifest.json`, `.render/`) paths with `[exists]`/`[missing]` status in text and `--json`.
- `deck-builder new <name>` scaffolds a clean deck folder (`source/`, `assets/`, `assets/screenshots/`, and a valid starter `deck.md`), and `deck-builder stage <deck> <files...>` copies user inputs into `source/`, `assets/`, or `assets/screenshots/` without modifying originals and returns the exact `deck.md` reference.
- `deck-builder check <deck> --render -o/--output <path>` directs the built `.pptx`, manifest, and `.render/` folder to `<path>` in one step.
- `deck-builder brand show <slug> --compact` prints a dense one-line-per-layout cheat sheet for coding agents.
- `build`, `check --render`, and their MCP tools now store per-slide `content_sha256` and `notes_sha256` hashes in the manifest and report `changed_slides` and `changed_notes` on rebuilds.
- First-class dark brand kits via `generate.theme: dark` in `brand.yaml`: dark surface defaults, contrast-picked text on primary fills (`on_primary`), contrast-picked chart data labels on light and dark segments, 3:1+ table status colors on dark backgrounds, readable section kickers/rules, and dark code blocks by default.
- Designed `cards-2` to `cards-5` layouts support optional head icons (`icon1..N`) and lead lines (`lead1..N`) and automatically reflow vertical spacing when optional fields (`icon`, `lead`, `footer`) are unused.
- `current: n` now supports `process-3` to `process-6` layouts, overlaying non-current chevrons with the muted surface color and muting their text.
- `check` now warns `TITLE_LABEL` for short topic-only titles on argument slides, `FLOW_REPEAT` when three or more bullets open with the same word, and expanded `PROSE_TELL` patterns including meta-commentary ("this slide shows") and additional inflated words.

### Changed

- The PowerPoint probe stages in `tasks/powerpoint/probe` by default. Set `PROBE_DIR` for the probe or `DECK_BUILDER_POWERPOINT_DIR` for native renders to choose a dedicated folder. The renderer keeps its existing default.

- Automatic rendering keeps LibreOffice first. PowerPoint for Mac can open a presentation without producing the requested PDF. Use LibreOffice for previews until native export is verified. The manifest now tracks brand metadata and styling tokens so a kit edit triggers visual review.

- Generated dark kits keep the background on title, section and closing slides. Headings use ink, and short rules and section labels carry the accent. Light kits keep their primary-color dividers.
- Generated kits center larger card icons and lead lines, round card and comparison panels, give chart bars more space and expand short table rows within the available height.

- LibreOffice renders reuse a cached profile under `workspace/.cache/lo-profile` with a lockfile fallback to a throwaway profile when concurrent renders run.
- `--json` output on `check`, `build`, `new`, `stage`, and coded errors includes an actionable `next` hint.
- The review gate in `.claude/skills/deck-builder/SKILL.md` and `.claude/agents/deck-validator-agent.md` uses `changed_slides` from `check --render`, and `docs voice` and `docs story` include concrete before/after natural-phrasing rewrites and the 4-beat slide information-flow guide.
- CONTRIBUTING's release steps end with updating your own install to the new release; an installed tool stays on its tag until you reinstall it.

### Fixed

- `import` points an image cue (`SCREENSHOT:` or `DIAGRAM:` in the notes) at the file it copied into `assets/` when the slide has one cue and shows one image. The cue used to keep its original path, so `check` counted the image twice and warned `IMAGE_NO_SLOT` on a slide that showed it. Where the match isn't clear (more than one cue or image, or a cue on a slide with no image), the cues stay as written and `import-report.md` lists them with what to do. `explain IMAGE_NO_SLOT` covers a cue that names a shown image by another path.

### Upgrading from 0.3.1

To preview the new layouts, run `deck-builder brand copy <slug> <slug>-next` and then `deck-builder brand init <slug>-next --force`. Regeneration backs up the kit and replaces its template and tuned budgets. Rebuild decks to see the changes.

## 0.3.1 - 2026-12-16

### Upgrading from 0.3.0

- Install 0.3.1 with the command in the README's Install section. Kits and decks need no change.
- A call that passed an input its command ignored now stops with exit 2 and says what the command takes: `check --force` or `--backend` without `--render`, and a `brand` argument or flag the action doesn't use (such as `brand list --force` or `brand copy ... --out`). Drop the extra input.

### Fixed

- `import` names the slides the original deck hid, in `import-report.md` and as `hidden_slides` in `--json`. deck.md can't hide a slide, so a rebuilt deck shows them; before, nothing said so.
- `import`, `inspect` and `render` treat a slide marked `show="false"` as hidden, as they already did `show="0"`; some tools other than PowerPoint write the first form.
- `render --slides` (and the MCP `render` tool's `slides`) no longer deletes the other slides' PNGs from an earlier run: it rewrites only the slides it renders, so a send-back that re-renders two slides leaves the rest readable. Any run still removes a `slide-NN.png` numbered past the deck's last slide.
- Two builds that recolor the same icon at the same moment no longer collide: each writes its cached PNG through its own temporary file.
- `check` warns `MISPLACED_LINE` when a line lands on the slide that was meant for elsewhere: a `takeaway:` or other field line written after the slide's content, or speaker notes started as `Speaker notes:` or `Notes: <text>` instead of a bare `Notes:` line. Both used to show on the slide with no word, notes and source lines included. A field line after a chart, table, image or code block now says where field lines go instead of "holds both text and a visual".
- `check --render` no longer flags a slide only for a character count over budget whose lines fit (`BUDGET_CHARS` as a warning), since the render measures the text itself; each flagged slide is an image an agent opens. Its text summary ends with the folder holding the slide images and contact sheets.
- `assets` takes a deck folder, as `check` and `build` do; it used to read the folder as a brand slug and report no such brand.

### Changed

- After a release, `develop` moves to the next patch's dev version (`uv version --bump patch --bump dev`) instead of the next minor's, and the release pull request sets the real number, so nothing decides ahead of time whether the next release is a patch, a minor or a major one. CONTRIBUTING and the CI check's message say so.
- Setup errors say what exists or which command to run next: a missing deck lists the decks near it, a folder of decks names them, a missing `.pptx` says how to build it, `inspect` and `import` say what they take, a missing `--config` file says how to make one, and an error with a code points to `deck-builder explain <CODE>` as issues already did.
- The help says what a first-time caller needs: `doctor` and `docs deck-md` are in "start here" with what rendering needs, the exit codes say what each covers, `--config` names `$DECK_BUILDER_CONFIG`, `check --render` names the output path, `doctor` says when it exits 2, and `brand --help` lists each action with what it takes.
- The `deck-builder` skill loads about a fifth less on every deck request: the procedures for a deck that already exists (edited by hand after a build, made with an older version, or re-branded with `import`) moved to `references/existing-decks.md`, which Preflight and the `OUTPUT_EDITED` step name. The update procedure now says `KIT_STALE` comes from `doctor` and `brand check`, not a deck's `check`, and the skill states the delegation threshold.
- The test suite runs in parallel, one worker per core, with `pytest-xdist` 3.8 (development only): about 2 minutes instead of 6 on an 8-core Mac. `-n0` runs it in one process.

## 0.3.0 - 2026-12-12

### Upgrading from 0.2.0

- Install releases pinned to their tag with that tag's `constraints.txt`, as the README's Install section shows; a plain `uv tool install .` resolves the newest version of every dependency instead of the tested ones. Releases from this one on have `constraints.txt`.
- If you linked the skills with `skills install` before, run `deck-builder skills install --yes` once after installing this release: it replaces the old links into the clone with links into the installed package. Links that aren't from `skills install` are still left alone.
- Drop editable installs (`--editable`). To have the agents use a clone's working tree, start Claude Code with the clone's `.venv/bin` first on PATH, as the README's Development section shows.

### Added

- `check` warns `UNKNOWN_KEY` for a front matter key deck-builder doesn't read, and names the key it was likely meant to be (`layout:` in the front matter suggests `default_layout`), and `IGNORED_TEXT` for text above the first slide heading, such as a `# Title` line, which no slide holds. Both used to be dropped without a word. An HTML comment above the first slide stays an author's note.
- `docs deck-md` has a complete small deck to copy, with a `title` slide, and says the `<-` notes in its annotated example aren't part of the format.
- A slide with no layout says which line to add: `default_layout: content` in the front matter, or `layout: <name>` under the heading.
- `doctor` checks what an update leaves behind: an installed tool older than the clone it runs in (or than the agents' MCP server), agents `skills install` hasn't linked yet, and brand kits another version generated. Pygments is in its package list.
- README: an Updating section with the steps for each machine after a new version, and how to upgrade a kit.
- `CONTRIBUTING.md`, issue forms for bugs and feature requests, a pull request template, and `SECURITY.md`, which says how to report a vulnerability privately.
- Every `--force` that replaces part of a brand kit (`brand init`, `brand adopt`, `brand add-asset`) first copies the whole kit, as it was, into `<kit>/backups/<time>/` and reports the path, so tuned budgets, template edits and assets are never lost. Backups aren't loaded as kits.
- The `deck-builder` skill has a section on decks made with an older version: what `KIT_STALE`, `KIND_MISMATCH` and the newer warnings mean there, and that upgrading a kit is the user's call.
- `brand copy <slug> <new-slug>` copies a kit, tuned budgets and template edits included, under a new slug beside the original, which stays as it is: the way to rename a brand or keep versions of it by name.
- After a `--force`, `brand init` and `brand adopt` list each budget that differs from the kit they replaced (`budget_changes`), so a tuned budget is never reset without a word.
- The `deck-validator-agent` runs on Sonnet instead of Opus: its pass is a final check against `docs design` and the storyline, and Sonnet costs about a fifth as much per token.
- `brand check` warns `TYPE_LARGE` when a `generate.type` size is too tall for the box it goes in, so every one of those fields would overflow, and names the size that fits (a 60 pt title on the designed set: about 48 pt), so nobody has to find it by regenerating and rendering.
- Image cues: a line in a slide's speaker notes that starts with `SCREENSHOT:` or `DIAGRAM:` names an image the slide is meant to show. `check` warns `IMAGE_NO_SLOT` when the slide's layout can't show it, with the layouts that can and what moving the slide to each costs in cuts.
- `check` warns `IMAGE_CROPPED` when a crop to fill takes more than 15% of an image's height from the top and bottom, where a screenshot has its title and last line (`lint.max_crop` in `brand.yaml` sets the threshold). A wide photo that loses only its sides doesn't warn.
- `fit: contain` or `fit: cover` on a slide, or for the whole deck in front matter, says whether images are shown whole or fill their boxes; the slide setting is a column in a workbook or CSV too. A contained image is scaled to fit with its own ratio and edges, never cropped, stretched or trimmed, whatever its shape. Without a setting, an image in a `screenshots/` folder or named by an image cue is shown whole, so a screenshot never loses its title or last line, and a photo fills its box as before.
- `assets --images <deck>` (and `images: true` on the MCP `assets` tool) lists every image a deck's fields and notes name and where it lands: shown, cropped by how much, notes only, missing, or a file in `assets/` nothing names.
- The `image-2` layout, in the full and designed sets: two images side by side, each with a caption, and an optional takeaway. Kits get it from `brand init <slug> --force`; until then, `check` says so when a deck asks for it.
- `doctor` has an agent preflight: it starts the deck-builder MCP server the way each agent file declares it, from the current folder as Claude Code does for a subagent, and checks it serves every tool the agent lists. It names the cause when the agents would have no tools, such as starting Claude Code in a folder with no `deck-builder.toml` at or above it.
- `docs voice`: the writing rules for slide text and speaker notes in one place, read by the decomposer, storyteller, builder and validator agents and the `deck-builder` skill. It opens with the voice (one colleague talking to another, "we" statements, the real names, the reason a step matters), then full sentences, choosing the layout before the wording, slides that stand alone, notes as the presenter's script with a closing `Source:` line, and the bans. The user's own lines stay as written, and a wording pass over existing slides shows the user each changed line, old and new, before it's applied.
- `check` warns `SLIDE_REF` when slide text or notes name another slide by position ("the next slide", "slide 12"), and `INVISIBLE_CHAR` for a no-break space, zero-width or direction mark, or private-use glyph. `fix-text <file>` replaces them in a deck file or any UTF-8 text file and lists each change.
- `check --trim` (and `trim: true` on the MCP `check` tool) lists the text budget issues as one row per field, most over first: `trim` when the text doesn't fit its box, `fits` when it's over only a rough count.
- `density: tight | standard | roomy` in a deck's front matter, or `lint.density` in `brand.yaml`, sets when `WORDS_MANY` and `BULLETS_MANY` warn (45, 60 or 80 words; 3, 4 or 5 bullets). `check` reports the density in effect and where it came from.
- `check` fails `FILLER_TEXT` when a field or bullet is a stand-in instead of content ("Full text is in the speaker notes.", TBD, lorem ipsum), which an agent writes to pass a check when the real text didn't fit.
- `inspect <pptx> --text` prints the words on every slide of any `.pptx`, including one a person edited: title, text boxes, tables, alt text and notes, with `code`, bold and links marked as in deck.md, plus each slide's section and the number shown on it. `--index` prints one line per slide. The `deck-builder` skill uses it to compare a hand-edited deck with the build and learn the user's rules from their edits.

### Changed

- Releases follow one process for every uv tool: `develop` holds the next version as a dev release (`0.3.0.dev1`), every merge to `main` is a release, and CI then tags `v<version>` and publishes it. CI refuses a pull request into `develop` without a `.devN` version, and one into `main` without a higher final version or with a `constraints.txt` that doesn't match `uv.lock`. CONTRIBUTING has a Releases section with the steps.
- The skills and agents ship in the package, and `skills install` links the copy the installed engine came with, from any folder, so they always match the engine. It replaces a link an earlier `skills install` made, even one whose target is gone.
- The version lives only in `pyproject.toml`; `--version`, the MCP server and generated kits read it from the installed package.
- One uv version for the repo: `[tool.uv] required-version` in `pyproject.toml`, and the same version pinned in CI.
- `doctor` and the CLI's reinstall messages give the pinned install command instead of an editable one, and `doctor` no longer calls an installed release stale because the clone is on a dev version.
- deck-builder refuses to start on anything but macOS and Linux, and says why: rendering needs LibreOffice or PowerPoint for Mac with poppler, and `skills install` uses symlinks. On Windows it runs under WSL.
- The example deck `init` puts in a new workspace is now `how-it-works`, a 14-slide tour of deck-builder itself: how a deck is written, what `check` does, how brands work and how Claude Code helps. It uses the same layouts as the `quarterly-review` example it replaces, so its `deck.md` still shows each one. Workspaces that already have `quarterly-review` keep it; the next `init` adds `how-it-works` beside it.
- `docs workflow` opens with one map of where everything lives, every path starting `workspace/` from the folder holding `deck-builder.toml`: the inputs the user supplies, the files agents stage before a build (`deck.md`, data, `outline.md`, `storyboard.md`, drafts, `workspace/scratch/<deck>/` and `workspace/scratch/brand-<slug>/`), and what the engine writes. AGENTS.md, the skills, the agents and `docs agents` point to it, and say that the main agent copies the user's images and brand files into the workspace, since the subagents write text files only.
- The agent instructions agree with each other: one loop cap everywhere (`check` at most twice, nothing fixed after the second run), one rule for a layout the brand lacks (the closest layout, said in the report), a validator rewrite of the user's own line goes to the user first, kit-caused contrast warnings no longer force a send-back, the adopt path names who renames `tokens.yaml` keys, and the re-brand steps keep engine output out of a deck's `source/` folder.
- `--help` says where things land: the top level has a start-here block, the exit codes and the workspace layout; `check --render`, `build`, `render`, `init --dir`, `fix-text` (in place) and `brand --force` (backup first) state their output paths, and `brand` names what each action needs. The MCP `import` tool no longer reads as writing into `workspace/out/`, and the MCP refusals say what to do instead.
- Work moves to `develop`, now the default branch. `main` changes only through a pull request, with CodeQL gating the merge, and neither branch can be force-pushed or deleted. Dependabot waits 7 days after a release before proposing it (security fixes excepted), groups minor and patch updates, and groups security fixes. CONTRIBUTING has a Branches section.
- A dependency missing from the install (a pull that added one, without a reinstall) stops every command with the package's name and the reinstall to run, instead of a traceback. The agents' MCP server reports any runtime package its own install can't import, and `doctor` shows that, or why the server didn't start, with the reinstall command.
- `UNKNOWN_LAYOUT` says how a generated kit gets a layout it lacks: `brand init --force` for one added since the kit was generated, or `generate.layout_set` for one outside its set. An image in a field or body the layout has no slot for names the layouts that have one.
- An image shown whole uses its full box even when it has transparent pixels, such as the shadow of a window capture; only logos keep to 60% of a large box.
- A budget issue on a slide's text names the other layouts that hold the text as written, and what moving there drops, and `BUDGET_LINES` says how many characters it's over. The fixes for the budget codes now move text to a layout with room before cutting, and cut only whole sentences, since cutting words to fit is what turns slide text into fragments.
- A field's wrapped lines against its box decide whether text fits. Where a field has a line budget and the text fits its lines, `BUDGET_CHARS`, `BUDGET_BULLETS` and `BUDGET_BULLET_CHARS` warn instead of failing, since they're rougher estimates; a render test confirms such text renders with no overflow in each demo brand. A field with no line budget (an adopted kit's) keeps them as errors.
- A build that would replace a `.pptx` saved by hand since it was built stops with `OUTPUT_EDITED` and the way forward: front matter `output: <name>-v2.pptx`, or `build -o`, with `--force` left to the user. `check --render` says when nothing was built or rendered, and the agents report that as "Failed".
- README: shorter and easier to scan, with two large images in place of the slide grids and contact sheet: three slides from one deck in a dark kit, and the example's chart slide in three dark kits. `scripts/readme_images.py` generates the dark kits from the Cubicle 9 demo brand and draws them. The example's slides, and the demo slides the images show, follow `docs voice`: every title states its point and every line is a full sentence.
- README, Updating: restart every open Claude Code session after a pull, in the clone too, since a session keeps the agent and skill files it started with.
- A deck build takes fewer agent turns: on the same brief, the builder's first pass went from 11 turns to 5 and the validator's from 6 to 4, with the validator still catching a mismatched image. The builder reads the brand, the docs and the sources in one turn, writes the final wording once, goes straight to `check` with render (which returns the same issues a plain `check` does), and changes nothing after its last render. The validator reads in two batches, and when no slide moved it opens only the changed slides' renders. Each stage gets one send-back instead of two. The main agent leaves the docs and slide images to the subagents and saves the topics the decomposer and storyteller need to files instead of pasting them into their prompts. A brand kit's test deck fills each field to its budget, so it passes `check` the first time.
- `docs review` holds the checklist a built deck is judged on, moved out of the validator's agent file. The builder goes over its draft with it before writing, and places an image only when it shows what its cue asks for, listing the missing image for the user otherwise, so fewer decks come back from review. The validator's findings include the old and new line, so the main agent applies a word-for-word fix without rereading the deck and sends anything needing new wording to the builder; the main agent loads the skill before reading any file.
- `BUDGET_LINES` counts inline `code` at the code font's width, which is wider than the body font's, so a line with code no longer passes the check and then overflows.
- `import` reads text set in any common monospace font (Consolas, Courier New, Menlo and others) as inline code, not only text in the kit's code font, so a hand-edited deck keeps its code formatting.
- `check` and `build` say when a deck's slides will show no numbers, and why: front matter `slide_numbers: false` (which `import` writes for a deck that showed none, and its report now says so) or a kit whose layouts have no slide-number box.
- The `deck-builder-agent` runs on Opus instead of Sonnet, since it writes the final wording of every slide and rewrites it when a budget is over.
- The storyteller, builder and validator no longer keep their own copies of the writing rules, which had drifted apart; the decomposer, which had none, now reads them too.
- `explain KIT_STALE`, `doctor` and the MCP `brand_init` description say the kit still builds as it is, that upgrading is the brand owner's call, and where `--force` keeps the old kit.
- Fewer repeated steps in the agent flows: the review gate runs a plain `check` and reuses the builder's render instead of building and rendering again; the validator takes the gate's warnings instead of running `check` a third time; a send-back continues the same subagent, which keeps the docs it read and runs one check cycle; and the brand skill's main agent skips the format docs when the brand agent writes the files. The two-round limit is stated once in AGENTS.md.
- Agent steering: AGENTS.md says to load the matching skill before answering, to act on the engine's own error messages, and that kit folders change only through `brand` commands. The `deck-builder` skill builds the deck before a style change to the kit, uses the closest supported option instead of offering an engine change, edits the source deck of a `.pptx` it built rather than importing it, and lets a bad image block only its own slide. The brand agent's test deck covers only the layouts a change affects, and `BRAND_DUPLICATE` points to `brand copy` instead of renaming a folder. A validator pass after a send-back continues the same validator and reads only the slides that changed, and `doctor` and the skill say to ask before upgrading a kit. AGENTS.md says to run the engine on a user's files before inspecting them with shell tools; the skill drops a bad image's slide when the user insists the file is fine; the validator renders only when told its render is out of date; and `docs brand-yaml` says which setting colors and sizes titles.

### Fixed

- Summaries say `1 slide`, not `1 slides`, in `check`, `build`, `convert`, `import`, `check --trim` and the `render --slides` refusal.
- A render where LibreOffice fails without a word (as it does inside an agent's command sandbox) said only "LibreOffice didn't produce a PDF:". It now gives the exit code and the next step: build and check without `--render`, then run `deck-builder render` outside the sandbox.
- Kits generated before 0.2.0 hold no record of what made them, so they never reported `KIT_STALE` and `doctor` called them current, although the 0.2.0 notes said they would. They now report it; adopted kits still never do.
- `render --slides` with a number past the last slide, or below 1, used to report success with nothing rendered; it now refuses with the deck's slide count. A `dpi` outside 48 to 300 (the MCP tool's range) and a `contact_batch` under 1 are refused; `--dpi 0` used to fall back to the default silently, and `--dpi 5000` wrote blank images.
- Files a user hands over no longer crash a command with a traceback: a `deck.md` or CSV that isn't UTF-8 (such as Excel's plain CSV export), a damaged `.xlsx` given as `--data`, a malformed `brand.yaml` for `brand init --from`, a `render` setting in `deck-builder.toml` that isn't a number, and a `.pptx` for `render` that isn't one each stop with a message naming the file. An image file that isn't really an image (a saved web page named `.png`) fails `check` with `ASSET_FORMAT` instead of crashing the build.
- Front matter after a byte-order mark, or with spaces after a `---` fence, used to be dropped without a word; it's read now, and front matter with no closing `---` is reported as `PARSE`.
- `check --render` with no renderer installed stops before building, instead of building the deck and then reporting only the missing renderer.
- An unexpected error inside a command prints its traceback on stderr and exits 2 with an `error` that says it's a bug, so `--json` output stays one object and a crash doesn't look like exit 1, which means issues in the deck.
- Agent-facing text: the MCP `inspect` and `render` descriptions match what they return, the validator agent's tool list no longer calls `check` read-only, `deck-onboard` lists doctor's `stale` status, doctor's kit fix points to the README's Updating section, and the `deck-builder` skill points to `--help` for every flag.

### Dependencies

- `pyyaml` 6.0.3 to 6.0.4. Tested by CI: the tests parse real front matter and brand files.
- `ruff` 0.17.5 to 0.17.6 and `types-pyyaml` to 6.0.12.20261122 (development only), and `astral-sh/setup-uv` 10.3.3 to 10.4.0 in CI. Tested by CI.

## 0.2.0 - 2026-10-03

### Upgrading from 0.1.0

The README's Updating section has the steps for every update; these are the ones specific to 0.2.0.

- Reinstall the tool: `uv tool install --reinstall .`, or `uv tool install --editable --reinstall .` for an editable install. 0.2.0 needs the Pygments package, and an install without it can't start.
- Run `deck-builder skills install --yes` again to link the new `deck-storyteller-agent`, and restart open Claude Code sessions.
- Generated kits report `KIT_STALE`. They still build, without the new layouts (code, statement, image-full and the designed set's additions) or styling (quieter charts, code panels). Upgrade one with `deck-builder brand init <slug> --force` after trying it on a copy; it replaces tuned budgets and template edits.
- A fenced code block inside a text or bullets field used to build as plain text. It's a code block now, so that slide fails with `KIND_MISMATCH`: move the block to a `code` slide or make it inline code. A field line named `current:` or `build:` is now a slide setting.
- Existing decks can show new warnings: `PROSE_TELL`, `CODE_LONG` for an inline code span longer than its line, and `CODE_LINES_MANY`.
- Rebuilt decks look different: inline code is set in Menlo instead of Courier New, and charts use the quieter style.

### Changed

- Generated kits follow a design standard, described in the new `deck-builder docs design` topic. Type is sized for projection: bold 32 pt titles, 24 pt single-column body, 20 pt two-column text, 18 pt tables. Short single-column and two-column content sits at the optical center of its area instead of hugging the top. Comparison columns sit on tinted panels with the heading inside, and two-column slides get a thin divider. Title, section, closing and big-number slides get one short accent rule, bullets and agenda numbers take the primary color, and the agenda is a numbered list. Regenerate a kit with `brand init <slug> --force` to get the new look.
- Generated tables have a dark header, thin rules between rows and no vertical lines, with column widths that follow the content and numeric columns right-aligned. Bar and column charts with no negative values start their value axis at zero. `brand init` writes every table key to `tokens.yaml` (`row_fill`, `text`, `rule`, `row_height_factor`), and the row budget follows the placeholder height.
- The MCP server confines paths to the workspace and refuses the clone's own `src/`, `.claude/` and `.git/` folders and its `AGENTS.md`, `CLAUDE.md` and `deck-builder.toml`, whatever the config says, compared case-insensitively. Relative paths still resolve against the config folder. Paths the engine derives from an argument (the manifest beside a build, the render folder, import output, the deck file in a folder, discovered kits) pass the same check, and a symlinked kit is skipped.
- `auto` rendering prefers LibreOffice, the verified backend; `check` takes `--backend`.
- Rebuilding refuses to replace a .pptx that was edited after it was built, unless `--force`; the .pptx and its manifest are written together. Bulk builds refuse output names that collide.
- `brand adopt` keeps only masters, layouts and the theme from a .pptx, and drops external relationships and embedded objects; `import --adopt` never regenerates an existing kit. A kit holding both `template.potx` and `template.pptx`, or two fields on one placeholder, is invalid.
- Imported hyperlinks keep only http, https and mailto; imported notes that look like deck.md structure are escaped, and an import whose deck.md wouldn't reparse to the same slides fails with `IMPORT_LOSSY`.
- Charts are quieter: hairline gridlines in a faint tint, no tick marks, axis labels and the legend in the muted color (new `chart.axis_text_color`, which `brand init` writes with `gridline_color`), line charts with a heavier line and no markers, a hairline of the background between stacked segments, no label on a stacked segment too thin to hold one, and a small gap between the bars of one group. A bar or column chart with data labels drops its value axis and gridlines. Horizontal bar charts list their categories top to bottom in the order written. Regenerate a kit with `brand init <slug> --force` to get the new chart tokens.
- `docs design` shows shares of a whole as a sorted bar chart, not a pie or doughnut; the engine still builds both. The demo decks use bars for shares.
- README: an Example decks section after Write a deck holds the nine-slide grid, now chosen for color and range (pictures, three chart types, a title slide and shape layouts) from the demo brands' pitch and review decks.

### Added

- `image-full` layout in the full and designed sets, the splash page: a photo edge to edge, its title and optional caption on a band of the ink color at 65% opacity, with no logo or slide number over the photo. `check` warns `IMAGE_TEXT_CONTRAST` when the white title measures under 4.5:1 against the lightest part of the actual photo under the band.
- `build: <field>` or `build: slots` on a slide fades its parts in one click at a time when presenting: a list item by item, a chart, image or text field whole, a cards, process or bands slide one slot at a time. It's PowerPoint's own Fade entrance at half a second and nothing else, with no transitions between slides; the PDF and renders show the finished slide. LibreOffice reads the effects as its own fade-in; playing them in PowerPoint is part of the PowerPoint check still to run. It round-trips through deck.md, the workbook and CSV `build` column, and `import`, which counts any other animation as dropped formatting. The storyboard's `motion` key maps to it.
- `current: n` on a slide marks item n of its list (an agenda) or card n of a `cards-N` slide and mutes the rest, for the map slide a deck in parts returns to: other items take the muted furniture color, other card labels the card's surface with ink text, both at 4.5:1. It round-trips through deck.md, the workbook and CSV `current` column, and `import`; `check` reports a number past the list or cards.
- `statement` layout in the full and designed sets: one sentence in large type (40 pt projected, 28 pt read, `generate.type.statement`) for the turn of a story or the ask, its `**bold**` phrase in the primary color, set like `big-number` with the accent rule and an optional `caption:`.
- `check` warns `PROSE_TELL` on the countable writing tells in slide text: dash, curly quote, ellipsis and arrow characters, emoji, inflated words (leverage, seamless, robust), intensifiers standing in for a number, filler transitions, teaser phrases, and a third "X, not Y" contrast in one deck. Speaker notes, code and quoted words are left alone. `docs design` gains a "Writing on slides" section.
- `deck-storyteller-agent`, optional: turns an outline, data, a scenario or image cues into `storyboard.md`, the arc, the title spine, and each slide's layout, focal point, emphasis, visual and pacing, which the user approves as the storyline and the builder writes the deck from. It runs no commands. `deck-builder docs story` defines the storyboard and the storytelling rules (arcs, a map slide and its parts for long decks, slide-to-slide pacing, emphasis through layouts, picture, icon or chart). The builder, decomposer and brand agent can ask for it with a `Storyteller:` line in their reports. The storyteller, builder and validator prompts share one set of tone and style rules (plain words, no teasers, at most two "X, not Y" contrasts per deck, titles that state the point, every number sourced), and the validator reports breaches as findings.
- Code blocks with syntax highlighting. A fenced block with a language tag (```` ```python ````, `~~~`, CommonMark nesting, so a four-backtick block holds a markdown example with its own fence) is code. `{3,5-7}` highlights lines, `lines` adds line numbers and `title="etl.py"` a filename line. The new `code` and `code-right` layouts in the full and designed sets build it as editable text in the brand's code font: one run per token, highlighted by Pygments (a new dependency, pure Python and offline) into eight roles, keywords bold and comments italic, never wrapped, on a rounded panel trimmed to the code with a band behind highlighted lines. `brand init` writes `tokens.yaml` `code` (a light or dark panel from `generate.code.theme`, and a color per role from the palette, each held at 4.5:1 on the panel and the band) and `text.code_font` from `fonts.code` (default Menlo; code runs are marked fixed-pitch, so a machine without the font substitutes a monospace one), and `brand check` reports a code color under 4.5:1. `check` reports `CODE_LONG` for a line wider than the panel or more lines than it holds, `CODE_LANGUAGE` for a tag the highlighter doesn't know, and `CODE_LINES_MANY` past 12 lines on a projected slide, and `CODE_LONG` warns on an inline `code` span longer than a line of its field. `import` gives back the fenced block with its options, `convert` keeps it in a workbook cell and refuses it in CSV, and render QA measures code by its space-separated words. Dumbder Nifftlin's demo kit uses the dark panel, and its review deck's code slide is in the README grid. The default inline `code` font is now Menlo instead of Courier New.
- `layout_set: designed` in `brand.yaml`: the full set, plus a section label (`kicker:`) and a one-line `subtitle:` above and below every content-slide title, and layouts built from shapes rather than loose text: `cards-2` to `cards-5` (a colored label band, bullets and a bold footer line per card), `process-3` to `process-6` (chevron steps, a label inside each and text below), `bands-2` to `bands-4` (labeled rows that fill the slide) and `logos` (two to six logos with captions on one row, spaced evenly by the build). Comparison panels gain optional `left-logo` and `right-logo` slots. `generate.type.kicker` (18 pt, 12 pt read) and `generate.type.lede` size the new lines. Every card, step and band is a required field, since its shape is drawn on the layout whether or not it has text. The primary-color ramp on cards, steps and bands lightens only as far as white labels keep 4.5:1, worked out from each brand's colors. Other layout sets build as before.
- `generate` options for shapes, each defaulting to today's output: `takeaway: quote` (an italic line instead of the band), `icons.tile: square | circle` (icon-row icons drawn white on a primary tile), `bands.label_shape: rectangle`, `process.icons: true` (a white icon in each chevron, its title under it), and `emphasis: ink` (bold on cards and bands left in the text color instead of the primary).
- Starter icons: twelve alpha-mask icons (arrow, chart, check, clock, database, document, gear, layers, people, shield, star, warning) that any brand can place with `brand:icon/<id>` when its kit has no icon by that id. `brand show` and `assets` list them; `scripts/make_starter_icons.py` draws them.
- Front matter `kicker:` sets the section label on every slide that has one and sets none itself, and `first_slide_number:` numbers an excerpt of a larger deck from there.
- Images with transparent pixels (logos, icons) fit inside their placeholder instead of being cropped to fill it, so a vendor logo is never cut; in the image and image-right layouts a fitted logo takes at most 60% of the box, and logo slots fit any image.
- Accessibility to WCAG 2.2 AA, described in `docs design`: `brand check` reports the new color pairs the generated layouts use (`LOW_CONTRAST`), chart colors that look alike under simulated protanopia, deuteranopia or tritanopia (`CVD_CONFUSABLE`) and `generate.type` sizes under 18 pt projected or 12 pt read (`TYPE_SMALL`); `check` reports images without alt text (`MISSING_ALT`), duplicate slide titles (`TITLE_DUPLICATE`) and charts told apart by color alone (`COLOR_ONLY`).
- Warnings from the design research's working limits, labeled as convention: more than four bullets (`BULLETS_MANY`) or 60 words (`WORDS_MANY`) on a projected slide, more than three slides in a row on one layout (`LAYOUT_RUN`), and more than eight chart series (`SERIES_MANY`).
- `deck-validator-agent`: a read-only proofreader that signs off a built deck before the user sees it. It reads every rendered slide against `docs design` and returns PASS or SEND BACK with slide-by-slide fixes; the `deck-builder` skill's review gate runs it, and `skills install` links it.
- `tests/fixtures/demo-brands/designed/` and `options/`: decks on every designed-set layout and every `generate` option, built and rendered in all three demo brands.
- `tests/fixtures/demo-brands/decks/`: three decks per demo brand, each written in that brand's voice on its own kit configuration (designed defaults; read mode with square tiles, rectangle bands and ink emphasis; quote takeaways, circle tiles and process icons): a short pitch, a long data-heavy review, and an edge-case deck with fields at their budgets, special characters, nested markup, long tokens, negative and eight-series charts, two- and six-logo rows and starter icons. The tests check, build and render all nine.
- The neutral brand that `init` creates, and the three demo brands, use the designed set; each demo brand sets its own options in brand.yaml. The showcase deck, and so the README images, show cards, a chart under a section label and subtitle, bands, the logo row and icon tiles; a test checks the README's deck.md example on its brand and on neutral.
- `import` places a logo row's pictures left to right in its slots, since the build spreads them across the row.
- The demo brands' link color and icon color now meet WCAG contrast, and each has a fourth chart color of its own that stays apart from the others under simulated color blindness.
- `generate.mode: projected | read` in `brand.yaml`. Projected (the default) keeps every size at 18 pt or more, tables included. Read is for decks sent ahead and read on screen: 28 pt titles, a 14 pt body on a 9 in measure, 12 pt tables, text from the top.
- Table columns are at least as wide as their longest word, so no word breaks mid-word, and `TABLE_TALL` estimates with the same widths the build uses.
- `generate.type` in `brand.yaml` sets the type scale (title, title weight, subtitle, body, two-column, icon text, table, big number), and character budgets are computed from it. `generate.body_anchor: top` keeps body text at the top; `generate.big_number: dark` puts the big number on the primary color.
- An optional `takeaway:` field on content, two-column, chart and table slides: one sentence in a full-width band in the primary color at the bottom. Nothing is drawn when it's left out, and `import` gives it back only from a matching placeholder.
- `tests/fixtures/demo-brands/layouts/`: every generated layout with realistic content, built and rendered in all three demo brands. Two demo brands exercise `generate.type` and `big_number: dark`.
- Kits record what made them: `tokens.yaml` `generated:` holds the engine version and a hash of the brand.yaml sections and master logo that shape the template. `brand check` warns `KIT_STALE` when they change, and `brand init <slug> --force` regenerates a kit from its own brand.yaml.
- New issue codes: `TABLE_TALL` (a table estimated taller than its area), `STALE_BUILD` (the deck changed after its .pptx was built), `AMBIGUOUS_DECK` (a folder with two deck files), `IMPORT_LOSSY`, `KIT_STALE`.
- `render` and `check --render` report hidden slides and map PDF pages to the right slide numbers around them.
- `deck-builder docs agents`: one map of which agent owns each command and MCP tool; each subagent's tool allowlist names its MCP tools.
- `tests/scenarios/`: structurally different kits and decks run through the real CLI path, with per-step `--json` size budgets and byte-identical builds across workspaces.
- `doctor` warns when the `deck-builder` serving the agents' MCP tools is an editable install, since it then runs the clone's source live.
- The workspace folder roles are documented once (`workspace/README.md`, `docs workflow`): `source/` and `references/` for read-only inputs, `notes.md` for working notes, `scratch/` for disposable output. `init` creates `source/` in its example decks.

### Fixed

- Found by the brand fixture decks: negative bars drew as positive in LibreOffice (bar series now write `invertIfNegative` off) and covered their category names (the names now sit at the axis edge when a value is negative); `labels: true` on a doughnut showed nothing; labels on dark stacked segments and slices are white or ink by contrast; `kicker: ""` left an empty placeholder (an empty text field is now left out); `***bold italic***` printed its asterisks; a word the renderer split, matching another field's word exactly, was charged to that field as overflow; the designed set's kicker and subtitle shared placeholder idx 20 and 21 with the footer and slide number; a logo on a wide transparent canvas sat off-center (fitted images now crop their fully transparent margins); and a card's rule was drawn above an empty footer.
- Budgets come from the width text gets, less the side insets and a list's bullet indent, and generated kits record each text field's `line_chars` and `max_lines`, so `check` wraps the text line by line and reports `BUDGET_LINES` when short lines make bullets wrap past the box, which a character count can't see.
- A brand color under 3:1 as a chart color gets a darker shade of the same hue in the chart palette, so every bar and line meets WCAG 1.4.11 without a palette change.
- `deck-builder-agent`, the agent that writes slide content, reads `docs design` before writing; the decomposer, the brand agent and the skills already did. A test keeps every agent's MCP tools, install entry, role map entry and design reading in step.
- The content hash no longer depends on field order, so a deck converted to a workbook and back hashes the same.
- `skills install` run outside the clone links the clone the engine runs from (an editable install or `uv run --project`), instead of refusing.
- `brand add-asset --json` and the MCP `brand_add_asset` tool return `todo` with the `logos:` line a new logo needs, which only the human output showed before.
- The MCP `brand_init` tool takes no `from` with `force: true`, so an agent can regenerate a kit from its own `brand.yaml`, the fix for `KIT_STALE`.
- Image markdown on a `key:` line, such as `left-logo: ![alt](assets/x.png)`, fails with a message that names the `### left-logo` section to use instead of a bare YAML error.
- The workspace folder table is in `docs workflow`, so every workspace and every agent can read it; `workspace/README.md` existed only in the clone.

- Charts write `roundedCorners` off, which PowerPoint otherwise draws as rounded chart corners, and keep one color per series instead of varying colors across a single series.
- A `brand_paths` entry or a `workspace` value that resolves to the home folder, the filesystem root or a parent of the config folder is refused.
- Overflow measurement: tables are measured against their area, so table words no longer land on the footer and real overruns are reported; list numbers, a chart's own text and words a renderer splits mid-word are attributed correctly.
- Bold or italic around inline code renders; a low-resolution image flags its slide in `check --render`; the asset inventory refuses paths `check` refuses; extra plots in an imported combo chart are reported; front matter dates are validated; bulk values can't inject a field line.

### Docs

- The skills and agents route any edit to an existing deck through the `deck-builder` skill, use one delegation threshold and one two-round stop rule stated in AGENTS.md, treat engine changes during deck work as a separate task, cite grounding facts from outside the workspace in a dated `source/grounding-<date>.md`, and read `docs design` before writing slides.
- The help for `docs` and the MCP `docs` tool lists every reference topic, read from the topics themselves, so `design` and `agents` are no longer missing. `docs workflow` names `check --render` as the usual loop and covers import and bulk builds; `docs brand-yaml` and `docs design` describe the designed set and image fitting. The onboarding skill names LibreOffice as the verified renderer that `auto` prefers. The README command table lists `brand add-asset`, `schema` and `mcp`, and the Development section lists the maintainer scripts.
- README: `uv tool install .` is the main setup, with global skills and the clone as the other paths, and pipx or pip for machines without uv; a Design section; a Fix up an existing deck section for fonts, formatting and slide numbers.

## 0.1.0 - 2026-10-02

First release.

### Decks

- `deck.md`, `deck.xlsx` and `slides.csv` parse into one slide model. `convert` turns each into the others without loss and checks its output by parsing it back. Workbooks have a layout dropdown, live character counts and a README sheet.
- `check` validates budgets, field kinds, layouts, assets, lint rules, tables and charts, and reports each finding with a stable issue code. `explain <CODE>` prints its cause and fix.
- `build` fills template placeholders with inline markup, native charts and tables, logos and recolored icons, and writes a manifest. Rebuilds are byte-identical, and one deck builds the same file from any input format. `build --data` builds one deck per data row.
- `check` and `build` take a deck file or the folder holding it, and `build -o` takes a `.pptx` path or a folder.
- Slide numbers and an optional `footer:`, kept minimal: a 10 pt muted number on content slides. `slide_numbers: false` turns numbers off for a deck, and `generate.slide_numbers: false` for a brand.
- Charts and tables get alt text naming the chart type, title, series and categories, or the table's columns and row count.
- `table.status` in `tokens.yaml` maps cell values such as `Green`, `Amber` and `Red` to colors, and a matching cell gets a colored dot before its text.
- `import` turns an existing .pptx back into `deck.md`, its images and `import-report.md`, onto an existing brand (`--brand`) or one adopted from the file (`--adopt`). Local formatting is dropped and counted, content that can't be placed goes to the slide's notes and the report, and linked images are never fetched.

### Brands

- A brand kit is `brand.yaml`, `tokens.yaml`, a template and its assets, found by slug under the `brand_paths` in `deck-builder.toml` and validated against JSON Schemas that `schema` prints.
- `brand init` generates a 16:9 template and `tokens.yaml` from `brand.yaml` with a minimal, standard or full layout set. `brand adopt` wraps an existing template, and `brand add-asset` copies a logo or icon into a kit.
- `brand list`, `brand show`, `brand check`, `inspect` and `assets` show what a kit holds and verify it. `LOW_CONTRAST` warns when a color pair misses WCAG 2.2 contrast.
- `init` creates a workspace with the neutral brand and two example decks.

### Rendering and QA

- `render` uses LibreOffice, or PowerPoint for Mac (unverified, so it warns `RENDER_UNVERIFIED`), and writes a PDF, exact-size slide PNGs and contact sheets. It measures overflow, finds empty placeholders and missing fonts, and flags only the slides that need a look. `check --render` runs the whole loop in one step.
- `doctor` reports what the machine can do and prints the install command for anything missing.

### Claude Code

- `deck-onboard`, `deck-brand` and `deck-builder` skills, and the `deck-builder-agent`, `deck-brand-agent` and `deck-decomposer-agent` subagents. `skills install` links them into `~/.claude`.
- `deck-builder mcp` serves the CLI as MCP tools over stdio, confined to the workspace. The subagents have no shell and reach the engine only through it; the decomposer runs no commands.

### Security

- A deck reads images only inside its folder and a brand reads assets only inside its kit (`ASSET_OUTSIDE`). Front matter `output:`, `template:` and `tokens:` stay inside the deck's folder or the workspace, and a build never replaces a file it didn't make.
- Bulk data values can't add a line break or start a heading, image, fence or notes line (`BAD_DATA_VALUE`), whatever line separator they use.
- Template theme XML is parsed with entities, DTDs and network loads off.
- The MCP server refuses NUL bytes in paths and keeps argparse output off its stdout stream.

### Tooling

- CI runs lint, type checks, tests, a dependency audit and the render tier on pushes to `main`, pull requests and weekly. Dependabot keeps the lockfile and the Actions current.
- Three fictional demo brands and a showcase deck in `tests/fixtures/demo-brands/`; `scripts/readme_images.py` regenerates the README images from them.
