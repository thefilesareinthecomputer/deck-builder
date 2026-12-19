# Release checklist

Run in order before merging the release pull request from `develop` into `main`; CI tags and publishes the release after the merge. Record the date and the result of each manual step in the release's pull request. The steps for the version, `constraints.txt` and the merge are in [CONTRIBUTING.md](../CONTRIBUTING.md), "Releases".

1. `uv run pytest` passes with LibreOffice and poppler installed, so the render tier runs.
2. `uv run ruff check` and `uv run mypy` are clean.
3. CI is green on the release pull request: lint, test, audit, render and version (a final version higher than `main`'s, and a current `constraints.txt`).
4. `docs/issue-codes.md` matches `uv run deck-builder docs codes` (a test enforces this).
5. Run the [PowerPoint compatibility test sequence](powerpoint-compatibility.md) for steps 5 and 6. On a Mac with PowerPoint, use the runbook's dedicated folder for `PROBE_DIR` and `DECK_BUILDER_POWERPOINT_DIR`. Record any first-use folder prompt and let the user decide. Require a prompt-free repeat. The command `scripts/probe_powerpoint.sh <built example deck>` produces a PDF with the right page count, shows no dialog, and leaves PowerPoint as it found it. Until this passes, the backend stays marked `RENDER_UNVERIFIED`.
6. On a Mac with PowerPoint: open each example deck and a deck from each generated layout set; none shows a repair prompt.
7. Onboarding from a fresh clone on a machine with only LibreOffice and poppler: `uv sync`, `doctor`, `init`, `check --render` on the example deck.
8. A test build of the release commit installs with its constraints (`uv tool install --reinstall . -c constraints.txt` from a clean tree), `deck-builder --version` prints the release version, and `deck-builder skills install` links the skills and agents from the installed package. After the merge, check that the README's install from the new tag works.
9. The changelog's Unreleased section is now the version's heading.
