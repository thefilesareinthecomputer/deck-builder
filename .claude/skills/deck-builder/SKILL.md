---
name: deck-builder
description: >-
  Builds branded, editable PowerPoint decks by driving the deterministic deck-builder CLI: the
  agent writes content (deck.md or a workbook); the engine validates, builds, renders and
  measures. MUST be used whenever a deck, presentation, slides or a .pptx is created, drafted,
  updated, converted or bulk-generated, including from notes, markdown, a spreadsheet or a data
  file; when converting between markdown and Excel; when an existing .pptx is refreshed,
  re-branded or cleaned up (consistent fonts, colors, slide numbers, via import); and whenever an
  existing deck.md or workbook is restructured, reordered, aligned, synced, reconciled, compared,
  revised, tightened or otherwise edited. Preferred over generic pptx tooling. Not for just reading
  or quoting text from a .pptx someone else made.
license: MIT
---

# deck-builder

You write content. The engine owns layout, styling and validation. Never write python-pptx code or
PowerPoint XML, never edit a built `.pptx`, and never change a brand kit (`brand.yaml`,
`tokens.yaml`, the template) unless the user asks. A style request inside a deck request (a font,
size or color) is a brand kit change for the `deck-brand` skill: build the deck on the current kit
first, then make the kit change, so the user has a deck either way. If the engine can't express
something, use the closest thing it supports, say so in your report and keep going; an engine change
under `src/` is a separate task the user asks for on its own, never an option to offer mid-build.

Where every input, staged file and output lives is the map at the top of `deck-builder docs workflow`. Paths
below start `workspace/` and are relative to the folder holding `deck-builder.toml`; `<deck>` is the
deck's folder name.

## Preflight

- Inside the deck-builder clone, run the CLI as `uv run deck-builder`; elsewhere it's `deck-builder`
  (installed with `uv tool install`). Below, `db` stands for whichever applies.
- Run `db project paths --json` from the project. Reuse the resolved config, deck names, input
  and output roots. Substitute them for the default paths below. For a new project without its
  own config, use `deck-onboard` once. `db paths <name>` resolves a specific deck and its outputs.
- `db brand list` shows the brands. If it reports no config, run the `deck-onboard` skill first. When
  the user names no brand and more than one is listed, ask which.
- `db <command> --help` lists every flag a command takes; this skill names only the ones the loop uses.
- A deck that already exists as a `.pptx` follows `references/existing-decks.md` before the loop: one the
  user edited by hand after a build, one made with an older deck-builder version (after an update), or
  one made elsewhere to fix up or re-brand with `import`.

## Who does what

When the deck has to come out of more material than fits here (a folder of documents, a
knowledge base or vault), start with the `deck-decomposer-agent`. It runs no commands, since what
it reads is untrusted, so save the output of `brand show <slug> --json`, `docs deck-md`,
`docs design` and `docs voice` to files without reading it here, one per command
(`mkdir -p workspace/scratch/<deck>` once, then `db docs design > workspace/scratch/<deck>/design.md`,
and likewise `brand.json`, `deck-md.md`, `voice.md` and, for the storyteller, `story.md`),
and give it those paths with the deck folder, `workspace/decks/<deck>/`. It returns `outline.md` (the
storyline with a source for every slide, plus open questions) and a draft `deck.md` (or `deck.draft.md`
when `deck.md` already exists: show the user the difference, and replace `deck.md` with it only with
their OK); run `check` on the draft and send any issues back to the same agent (SendMessage)
once, then report what's left to the user. Walk the user through the outline, co-author and proofread
with them (or convert to `.xlsx` for their team), and only then build: the approved outline is the
storyline, and the build loop below starts from the draft.

Run the `deck-storyteller-agent` when a subagent's report ends with a `Storyteller:` line, when a
deck has to persuade or the user wants it to land harder, or when an outline mixes data, scenarios
and image cues with no clear arc. It runs no commands, so put the inputs' paths, the audience and goal,
the slide count, the tone (`plain` unless the user asks for `warm` or `bold`) and the deck folder in its
prompt, with the paths of files holding the output of `brand show <slug> --json`, `docs story`,
`docs design` and `docs voice`, saved the same way as for the decomposer. It writes
`storyboard.md`: the title spine and each slide's layout, focal point, emphasis and visual. Walk the
user through it as the storyline, with the image cues they need to supply; once they approve it, it
is the approved storyline you give the builder and, at the review gate, the validator. When the
decomposer ran first, the storyteller works from its `outline.md`, and the approved storyboard
replaces the outline as the storyline. A storyboard in another deck's folder isn't this deck's
storyline unless the user names it.

At AGENTS.md's delegation threshold (writing or changing 6 or more slides, or any restructure), hand the build loop to the `deck-builder-agent` subagent and
keep this context for the storyline and the review. It reads the sources, `brand show` and the docs
itself, so don't load the docs here. Read the sources only to draft the storyline with the user, all in
one turn; when the user has approved the storyline already, pass their paths without reading them,
listing folders or running `brand show`.
Give it the source material paths, the brand slug, the approved storyline (the path of its file, or
the slide titles in the prompt), the deck's path and any constraints. Copy the user's images into
`workspace/decks/<deck>/assets/` (screenshots into `assets/screenshots/`) before you hand off: the
builder can't copy files. A subagent you start or continue with SendMessage reports back on its own: wait for its
report rather than scheduling a wakeup or checking on it. It has no shell and runs the
engine through five MCP tools, which work only inside the workspace, so every path you give it must
be there (the full command and tool map is `db docs agents`). It returns a short report; run the
review gate below before anything reaches the user. If it reports it has no tools, run `db doctor`
(its `agent preflight` line says why), tell the user, and run the loop below yourself with the CLI.

## The loop

```
db brand show <slug>                # layouts, fields, budgets (kind<=chars, xN bullets, * required)
db docs deck-md                     # the deck.md format, once (or: db docs workbook)
db docs design                      # which layout fits which point, and how much goes on a slide
db docs voice                       # how slide text and speaker notes read; every line you write follows it
db docs review                      # the checklist the validator judges the deck on; check your draft with it
db check <deck> --render --json     # validate; with no errors, also build, render and measure
db explain <CODE>                   # cause and fix for any issue code
```

1. **Storyline first.** Pair each Markdown heading with a layout and the evidence it needs.
   Apply the spine review in `docs review` before writing body copy. Keep a number only if its
   comparison changes the decision or how the reader understands the result. For an existing
   draft, `db deck check <name> --spine` shows the order without rendering. At AGENTS.md's delegation
   threshold, or for anything client-facing, get the user's OK before writing slides.
2. **Layout first, then the words.** Choose each slide's layout from how much its point needs to
   say and the budgets in `brand show`, then write full sentences into it by `docs voice`. Choose
   layouts by content, using the table in
   `docs design`: one number is big-number, a comparison is two-col or comparison, a trend is
   chart, three parallel actions are icon-row; on a designed-set brand, parallel options are cards,
   steps are process, and labeled themes are bands. Don't run table after table or list after
   list. Put the conclusion of a chart or table slide in `takeaway:`. Where the layouts have a
   `kicker:`, give every content slide one (a front matter `kicker:` sets the deck-wide default),
   and add a `subtitle:` where the title alone doesn't make the point. A slide that shows a
   screenshot or photo needs an image layout (`image`, `image-right`, `image-2` for two, or
   `image-full` for one photo that fills the slide). Screenshots
   are never cropped: put them in `workspace/decks/<deck>/assets/screenshots/` (or set front matter
   `fit: contain` for a deck of them), and give each slide a notes line
   `SCREENSHOT: assets/screenshots/<file>.png | shows: <what>` (`docs deck-md`, "Images in the
   notes"), so `check` warns `IMAGE_NO_SLOT` when the layout can't show it.
3. **Fix by code, never by loosening rules.** For a budget issue, move the text to a layout with
   room (the message names the layouts that hold it as written), split the slide, or move detail to
   speaker notes. Cut only whole points, never words out of a sentence. A `BUDGET_CHARS` or
   `BUDGET_BULLETS` count that only warns needs no change: the text fits its box's lines. The design
   limits (`BULLETS_MANY`, `WORDS_MANY`) do: split the slide or move detail to the notes. A line of the
   user's that breaks a lint rule (`BANNED_PATTERN`, such as an em dash) goes to them with the rule, for
   their wording; never loosen the rule. The user's own text goes on the
   slides word for word; when it doesn't fit, show them `db check <deck> --trim` (one row per field,
   most over first) and ask for a layout with room or which lines to trim, before any of it moves to
   the notes. `INVISIBLE_CHAR`: run `db fix-text <deck>`. `OUTPUT_EDITED`: the user saved the `.pptx`
   by hand, so that file is now the deck: follow `references/existing-decks.md`. A rebuild they asked
   for goes to a new file (front matter `output: ../../out/<deck>-v2.pptx`, which lands in
   `workspace/out/`); `--force` (on `build` or `check --render`) is their call.
   If a budget looks wrong, say so; the user changes the brand kit.
4. **Look at flagged and changed slides only.** `check --render --json` returns `changed_slides`,
   `changed_notes`, `flagged_slides`, `contact_sheets`, and `slide_png` (`slide-NN.png` in
   `render_dir`). Open only flagged and changed slide PNGs plus the contact sheets.
5. **Run `check` at most twice.** Fix what the first run reports; the second run is the last, so fix
   nothing after it and report what's still off.

Speaker notes are the presenter's script: the source of every number and anything cut from the slide,
in full sentences, ending with a `Source:` line (`docs voice`).

## Review gate (main agent)

Before any built deck reaches the user. When only the brand kit changed and no content did, the
gate is step 1 with `--render` (the old render shows the old kit), then a look at the contact sheet
and the flagged slides yourself; no validator.

1. Run `db check <deck> --json` yourself; it must report no errors. The loop's last step already
   rendered the deck, so add `--render` only when the deck changed after that render. When the deck
   has images, also run `db assets --images <deck>` in the same turn and show the user its list: each
   image shown, cropped, notes only, missing or unused. Leave the slide images to the validator.
2. Read the builder's report, when a subagent built it; it has the paths, the slide count, `changed_slides` and the
   `render_dir`.
3. Hand the deck to the `deck-validator-agent`: the deck's path, the brand slug, the source material
   paths, the `render_dir` (from the builder's report or your last render), the warnings and image list from step 1, and the approved
   storyline (the `storyboard.md` path when there is one). When the validator passed this deck
   earlier in this conversation, pass `changed_slides` from `check --render --json` so it reads only those
   renders; on a first review pass none. It reads the rendered slides against
   `docs design` and `docs voice`, writes nothing, and returns `VERDICT: PASS` or `SEND BACK` with `severity | slide |
   field | finding | old | new` lines.
4. On PASS, list its minor findings in your report for the user to pick from; don't apply them
   unasked. On SEND BACK, apply here only findings whose `old` and `new` lines replace text word for
   word, except a line the user wrote, which goes to them as `slide | field | old | new` first:
   make those Edits and run `db check <deck> --render --json` in one turn, without reading the deck.
   Give every other blocker and major finding (new wording, a layout change, a split) to the same
   `deck-builder-agent` (continue it with SendMessage, so it keeps what it has read). Then run
   step 1 again (the `check --render` after the last edit counts as that run) and validate once more by continuing the same validator with SendMessage, passing `changed_slides` from that `check --render` so it reads only those again. That's the one send-back; report whatever is still open to
   the user instead of sending it back again. Pass its engine or brand findings to the user, since
   they aren't content fixes.

Then report: output path, slide count, render backend, any slide you're unsure about, and any
number or source you couldn't verify. When no `.pptx` was built or nothing rendered, the report's
first word is `Failed`, then the reason; a deck is never called finished without its file. Ask about fixes only for what the request caused; list
problems the deck already had for later, so a yes doesn't start work the user didn't ask for.

## Reading output

- `--json` prints one object: `ok`, `issues[]` (`code`, `severity`, `file`, `line`, `slide`,
  `field`, `message`, `actual`, `limit`) plus keys such as `output`, `manifest`, `flagged_slides`.
- Exit 0 is success, 1 means issues to fix in content, 2 is a usage or environment problem: the
  object then has `error` and sometimes `code` (such as `UNKNOWN_BRAND`).
- `MISSING_FONT` means a brand font isn't installed where the deck rendered. Report it to the user;
  don't change content to fit the substitute font.
- `RENDER_UNVERIFIED` means the PowerPoint backend hasn't been verified on this Mac yet; say so.

## Edit or restructure an existing deck

Restructuring, reordering, aligning, syncing, reconciling, comparing, revising or tightening a
deck.md or workbook is still this skill. Back up first: when the workspace is its own git repo,
commit it; otherwise copy `deck.md` into `workspace/scratch/<deck>/`. When `deck.md` already exists,
edit it; never `import` over it. After
a restructure, report a slide-mapping table: old slide, new slide, what changed.

A wording pass over slides the user already has (tightening, a tone change, a rewrite) shows them a
`slide | field | old | new` table first, and applies only the lines they approve. A
`deck-builder-agent` asked for a wording pass returns that table instead of editing.

## Other paths

- **Team editing in Excel:** `db convert workspace/decks/<deck>/deck.md workspace/decks/<deck>/deck.xlsx`,
  share it, then `db build workspace/decks/<deck>/deck.xlsx` (name the file: a folder holding both is
  `AMBIGUOUS_DECK`). Converting back loses nothing; `convert` refuses with `CONVERT_LOSSY` rather than
  drop content: tell the user what it names. To edit a workbook deck, convert it to `deck.md`, since
  the subagents write text only, and back with `--force` when done.
- **Bulk, one deck per data row:** `{{column}}` tokens in the deck and the data beside it, then
  `db build workspace/decks/<deck> --data workspace/decks/<deck>/rows.csv --name "{{client}}.pptx"`,
  which writes one `.pptx` per row into `workspace/out/<deck>/`.
- **Assets:** `db assets <slug>` lists logo, icon and color ids; `![alt](brand:logo/<id>)` places a
  logo, `brand:icon/<id>` an icon, and deck images sit in `workspace/decks/<deck>/assets/`, copied
  there by you. An image `check` can't use (missing, unreadable, or not an image) blocks only its own
  slide: offer to drop that slide or switch it to a text layout, so the rest builds while the user
  finds a real image. If they don't pick, back `deck.md` up into `workspace/scratch/<deck>/`, drop the
  slide, build the rest, and tell them the backup holds it.
- **A layout the content needs but the brand lacks:** use the closest layout the brand has, tell the
  user, and offer the `deck-brand` skill to add the layout. Don't fake it with another layout's fields.
- **A fact from outside the workspace** (another repo, a live system, a conversation): before it
  reaches a slide, write it into `workspace/decks/<deck>/source/grounding-<date>.md`, one citation per fact
  (file and lines, or code path and lines) and a `current` or `proposed` tag, so a slide never
  presents a plan as fact.
