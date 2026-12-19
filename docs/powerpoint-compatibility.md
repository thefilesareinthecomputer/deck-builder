# PowerPoint compatibility test sequence

Ask the agent to **run the PowerPoint compatibility test sequence on this checkout**.
This covers steps 5 and 6 of the [release checklist](release-checklist.md). It works on
a development version. Use the checkout's CLI throughout. Leave the version, tags,
release branch, installed tool and `RENDER_UNVERIFIED` status alone.

## 1. Identify the build

From the repository root on a Mac with desktop PowerPoint, poppler and uv, run these
commands. Record the revision locally so evidence can be tied to the code tested.
If the working tree has changes, report them and distinguish a local rehearsal from a
clean revision. Never discard work to run this test.

```sh
git status --short --branch
git rev-parse HEAD
uv sync --locked
uv run --locked deck-builder --version
uv run --locked deck-builder project doctor
```

If uv rejects the pinned range, check `uv --version` against `[tool.uv]` in
`pyproject.toml`. Use a compatible installation. Ask before changing installed tools.

If PowerPoint or poppler is missing, report the missing prerequisite and mark native
testing blocked. LibreOffice results cannot establish PowerPoint compatibility.
Ask the user to save and close any open presentations before automation. Record
whether PowerPoint was running. Leave unrelated windows and settings alone.
Only the user can grant macOS Automation access. If prompted, stop for their decision.

## 2. Build isolated examples

```sh
uv run --locked python scripts/powerpoint_examples.py
```

Use the absolute folder printed after `Test decks` as `OUT` below. Each run creates
a fresh, ignored project under `tasks/powerpoint/` from repository assets. No existing
workspace, installed example decks or client files are needed. Expect eight presentations.

| Files | Coverage |
| --- | --- |
| `how-it-works.pptx` | Light designed kit with cards, chart, table, process and icons |
| `designed-dark.pptx` | Same content on a dark kit with a bright primary color |
| `minimal.pptx` | Starter title and body using the minimal set |
| `standard.pptx`, `full.pptx` | Same account review in two generated templates |
| Three `bulk-*.pptx` files | All rows of the bundled outreach example |

## 3. Verify native export

Run the following from the repository root, substituting the actual output directory.
Have someone observe the app during the probe. On failure, preserve the message,
report the step and stop before further automation. Never accept a repair prompt.

The probe defaults to the ignored `tasks/powerpoint/probe` folder. Set `PROBE_DIR`
to choose another dedicated writable folder. Each probe uses a fresh subfolder.
The engine normally stages in PowerPoint's app container. For this trial, explicitly
set `DECK_BUILDER_POWERPOINT_DIR` for each render to use the same staging root as
the probe. Keep this folder private and reserve it for these tests. Run one export
at a time. The engine's lock protects only renders using the same directory.

```sh
OUT='<absolute folder printed by the preparation script>'
PROBE_DIR="${PROBE_DIR:-$PWD/tasks/powerpoint/probe}"
PROBE_DIR="$PROBE_DIR" scripts/probe_powerpoint.sh "$OUT/how-it-works.pptx"
```

PowerPoint may ask for access to the staging folder. An unanswered dialog may
look like a hang. Only the user can decide whether to allow access. Record any
first-use prompt and repeat the probe in the same root to test whether the grant
persists. If a prompt recurs, report unattended export as blocked. Do not assume
the cause of a permission error or request Full Disk Access.

The probe checks the PDF page count against PowerPoint's slide count and prints
the fonts. Compare both counts to the number of entries in the adjacent build
manifest's `slides` array. Require a prompt-free probe and confirm the app
returned to its initial running state. Then run the engine in the same shell.
Stop if PowerPoint requests access again. The engine times out after 180 seconds
if a dialog blocks automation.

```sh
(
  set -eu
  for deck in "$OUT"/*.pptx; do
    DECK_BUILDER_POWERPOINT_DIR="${PROBE_DIR:?Set the probe folder first}" \
      uv run --locked deck-builder --config "$OUT/../../deck-builder.toml" \
        deck render "$deck" --backend powerpoint --json > "${deck%.pptx}.json"
  done
)
```

Read each JSON result, including the failing file if the loop stopped. Require
`backend` to be `powerpoint`. Inspect the listed contact sheets and flagged slide
PNGs directly. Compare `pdfinfo` page counts with each manifest and `pdffonts`
families with the generated brand's font settings. Investigate substitutions,
clipping, overflow and changed line breaks. A subset prefix on a PDF font name
is normal. Record warnings, including the expected `RENDER_UNVERIFIED` warning.

## 4. Confirm in PowerPoint with the user

Open every test deck in desktop PowerPoint. Confirm that none requests a repair.
Use both versions of How It Works for the following checks. Close without saving.

- On the chart, confirm Chart Design and Edit Data are available and the source
  values and labels agree. Do not change data. Record any missing Excel dependency.
- On the table, select an individual cell and confirm the text is editable.
  Check row heights, margins and alignment.
- Inspect card and process spacing, icon alignment, typography and line breaks.
  Verify the dark title, section and closing slides retain a deep canvas.
- Confirm the app and open presentations end in their initial state.

If the agent cannot observe a dialog or inspect an editing control, ask the user
for that observation. Mark unobserved checks **pending**. PDF export alone cannot
prove editability or the absence of repair prompts.

## 5. Report the result

Keep detailed evidence beside the generated files. Return a concise summary for
the release PR with the date, tested version, macOS and PowerPoint versions, deck
count, export and page counts, font substitutions, repair dialogs, chart and table
editability, layout findings, final app state and any pending checks. Use **pass**,
**fail** or **blocked** for each check. Name the deck and slide for each defect.

If asked to commit the result back to develop, update the record below with the
sanitized summary only. Keep paths, machine identifiers, logs, PDFs and decks local.
Do not publish, merge, tag or change the version as part of this test.

## Latest native result

**Native PDF export remains unverified.** All eight examples built. Project staging
resolved the initial container access error. After the user granted access, How It Works
opened without a repair prompt and PowerPoint reported all 15 slides. Automation
returned success but produced no PDF. The other seven opens, editability, font checks
and native previews remain unverified. Use LibreOffice for previews in this release.
