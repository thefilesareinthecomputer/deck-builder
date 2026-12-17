# Existing decks

Procedures from the `deck-builder` skill for a deck that already exists. `db` is the deck-builder CLI,
as in the skill's Preflight, and paths start `workspace/` as there.

## When the user edits the built deck by hand

Once the user edits the `.pptx` themselves, that file is the deck. Never rebuild over it (`build`
refuses to replace a hand-edited output unless given `--force`, which only the user decides), and
leave `deck.md` alone until they ask. New slides they'll paste into their file go in a separate deck
folder. To learn from their edits and write the next slides their way:

1. `diff <(db inspect <built.pptx> --text) <(db inspect <their.pptx> --text)` lists every line they
   changed, slide by slide, with `code`, bold and links marked as in deck.md. A moved slide shows as
   removed in one place and added in another. `db inspect <their.pptx> --index` lists their slides
   by position, shown number, section and title.
2. Name the rules their edits show, such as "subtitles are full sentences" or "name the real table",
   each with two or three of their own lines as examples, and show the list to the user.
3. With their OK, add the rules to the brand's `voice:` lines (a `brand.yaml` change, so through the
   `deck-brand` skill). `brand show` prints them, so every later deck and agent follows them, and the
   kit needs no regenerating.
4. To bring their wording back into `deck.md`, edit it slide by slide from the diff with their OK,
   keeping their lines as written.

## A deck made with an older version

After the user updates deck-builder, run `db doctor` once: it names each brand kit another version
generated, and `db brand check <slug>` says the same as `KIT_STALE`. Then run `db check <deck> --json` on
each deck under `workspace/decks/` before editing it, and report what it shows. These are the results:

- `KIT_STALE` (from `doctor` or `brand check`, never from a deck's `check`): an older version made the brand kit. The kit still builds as before, without the newer
  layouts and styling. Ask the user before upgrading it, since that changes how their decks look and
  replaces budgets they tuned; the `deck-brand` skill does it with `db brand init <slug> --force`,
  which keeps the kit as it was in its `backups/` folder and lists the budgets that changed. Afterward, `db brand show <slug>` lists the layouts and
  `db docs design` says what each is for.
- `KIND_MISMATCH` on text that holds a fenced code block: that's a code block now, so move it to a
  `code` slide or make it inline code.
- Warnings such as `PROSE_TELL` or `CODE_LONG`: fix the ones the user wants fixed, and leave text
  they didn't ask about.
- A rebuild can look different from the old `.pptx` (quieter charts, code in Menlo). Render it and
  show the user before they replace a file they've already sent.

## Fix up or re-brand an existing .pptx

A `.pptx` this workspace built (`workspace/out/<name>.pptx`) already has its source in
`workspace/decks/<name>/`: edit that and rebuild, since fonts and sizes come from the brand kit,
unless the user edited the `.pptx` by hand (the first section above). What follows is for a `.pptx`
made elsewhere.

Use this for "fix the fonts", "align the formatting", "fix the slide numbers", "make this deck
match our brand", or a deck with many contributors that should look like one. Here "fix the fonts"
means the brand's fonts; fonts other than the brand's are a brand kit change for the `deck-brand`
skill. The engine never
edits the old file in place: `import` turns it back into `deck.md`, and the rebuild takes every
font, size, color and position from the brand, with slide numbers on every content slide where the
brand has them (`slide_numbers: false` in front matter turns them off). The original .pptx is never modified.
If the source folder holds both a `.pptx` and a `.pdf` of the same deck, the `.pptx` is the
content source for `import`; the `.pdf` is the visual reference, since a LibreOffice render can
substitute fonts.

1. Pick a new deck folder name, `<deck>`, since `import` writes `deck.md` there and refuses to replace an
   existing one unless given `--force`, which is the user's call. Copy the user's `.pptx` into `workspace/decks/<deck>/source/` if it isn't in the workspace, then
   `db import workspace/decks/<deck>/source/<file>.pptx workspace/decks/<deck> --brand <slug>` maps it
   onto an existing kit (also how a deck is re-branded). `--adopt <new-slug>` instead makes a kit from
   the file's own masters and layouts; that's a new brand kit, so ask the user first and continue with
   the `deck-brand` skill for its names and budgets.
2. Read `workspace/decks/<deck>/import-report.md` with the user. It names each slide's layout and how it matched,
   what couldn't be placed, and the formatting that was dropped on purpose. Unplaced content sits in
   each slide's notes under "Unplaced from the original:".
3. Resolve each unplaced item and every budget issue by editing `deck.md`: move content into a
   field, split the slide, or cut it with the user's OK. Then `db check workspace/decks/<deck> --render
   --json`, at most twice as in the skill's loop.
4. Render the original from a copy, since `render` writes its folder beside the file it's given and
   `source/` holds only inputs: copy it to `workspace/scratch/<deck>/original.pptx`, then
   `db render workspace/scratch/<deck>/original.pptx` (the sheets land in
   `workspace/scratch/<deck>/original.render/`).
5. Show the old and new contact sheets side by side, and report a slide-mapping table: old
   slide, new slide, what changed.
