# Contributing to deck-builder

## Before you start

For anything bigger than a small fix, open an issue first and agree on the change before you build it. [AGENTS.md](AGENTS.md) explains how the engine and the Claude Code layer split the work, and `deck-builder docs agents` maps every CLI command and MCP tool to the party that owns it.

## Setting up

You need Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/thefilesareinthecomputer/deck-builder.git && cd deck-builder
uv sync
uv run pytest
uv run deck-builder doctor
```

The render tier of the tests needs LibreOffice and poppler, and `doctor` tells you if either is missing. The repo names one uv version: `[tool.uv] required-version` in `pyproject.toml` and `UV_VERSION` in CI, so a lock is never written by another uv.

`uv run deck-builder ...` runs your working tree; the installed tool stays on its release. To have the agents' MCP server run your working tree too, start Claude Code with the clone's environment first on PATH: `PATH="$PWD/.venv/bin:$PATH" claude`. Don't install with `--editable`; the README's Development section says why, and how to install a test build of `develop`.

## What every change needs

- A test that fails without the change.
- `uv run pytest`, `uv run ruff check` and `uv run mypy` passing. Run the render tier (`uv run pytest -m render`) too when the change affects how slides look.
- An entry in `CHANGELOG.md` under Unreleased, plus an "Upgrading" note when users have to do something after they update.
- Docs updated wherever behavior changes: the README, the reference topics in `src/deck_builder/reference/` (what `deck-builder docs` prints), and `docs/issue-codes.md`, which must match `uv run deck-builder docs codes` (a test checks).
- For a visual change, the fixture decks in `tests/fixtures/demo-brands/` rendered before and after, with the contact sheets compared. A change shouldn't make slides busier than the feature needs. If the README images change, regenerate them with `uv run python scripts/readme_images.py`.

## Engine rules

- The engine is deterministic, so the same input builds the same bytes. It never calls the network and depends on no model SDK (tests check both).
- Styling lives in brand kits, never in engine code. Only `build/visuals.py` turns tokens into colors and sizes (a test checks).
- Skills and agent prompts hold no engine logic. When a skill needs something the CLI can't do, that's an engine change with its own tests.

## Agent and skill files

- Agent and skill files load when a Claude Code session starts, so test an edited one in a fresh process: `claude -p "<test prompt>" --agent <name> --allowedTools "<its tools>"`. Put the prompt first, because `--allowedTools` takes a variable number of values and swallows anything after it. Run an agent that uses MCP tools from the repo root, so `deck-builder mcp` finds the clone's `deck-builder.toml`.
- Changing an agent's `tools:` list needs the maintainer's OK, and the pull request has to say so.
- Every agent is linked by `skills install`, mapped in `deck-builder docs agents`, and reads `docs design` before it writes or judges slides; the agents that write or judge slide text read `docs voice` instead of keeping their own copy of the writing rules (tests check both).

## Writing

Docs, comments and commit messages follow the writing rules in `deck-builder docs voice` and use American spelling. Example content uses invented companies and people only.

## Pull requests

A pull request says what changed and why, how you tested it (the commands and their results), and which issue it closes. Add before and after renders for a visual change. CI has to pass: lint, test, render, audit and the version check. Releases are under Releases below.

## Branches

Work happens on `develop`, the default branch, and pull requests target it. `main` holds releases and changes only through a pull request from `develop`, for everyone, admins included; CodeQL must report no high or critical security alert and no error-level alert before it merges. Neither branch can be force-pushed or deleted. Release tags (`v*`) can be created but never moved or deleted, by anyone, since every pinned install trusts its tag. Dependabot opens its updates against `develop`, each at least 7 days after its release except security fixes, and they reach `main` with the next release. Dependabot updates `uv.lock` but not `constraints.txt`, so after merging its pull requests, regenerate `constraints.txt` on `develop` (the command is under Releases).

There's no hotfix branch. For an urgent fix, revert or finish the unready work on `develop`, make the fix there, and release at once.

## Releases

`develop` holds the next version as a dev release (`0.3.0.dev1`), so a build from it is never mistaken for a release; CI refuses a pull request into `develop` whose version has no `.devN`. The version lives only in `pyproject.toml`, and `deck-builder --version` reads it from the installed package.

Every merge to `main` is a release:

1. Go through the [release checklist](docs/release-checklist.md), and record each manual check in the release pull request.
2. Set the release version on `develop`. Whether the release is a patch, a minor or a major one is decided here: `uv version --bump stable` drops the `.devN` (`0.3.1.dev1` to `0.3.1`), and `uv version --bump minor` or `--bump major` moves up instead (`0.3.1.dev1` to `0.4.0`). (`--bump patch` on a dev version skips ahead a patch, `0.3.1.dev1` to `0.3.2`.)
3. Make sure `constraints.txt` matches `uv.lock`:

   ```bash
   uv export --format requirements-txt --no-hashes --no-dev --no-emit-project --all-extras --no-header --quiet -o constraints.txt
   ```

4. Turn the changelog's Unreleased section into the version's heading, commit, and open a pull request from `develop` into `main`. CI refuses one whose version isn't a final version higher than `main`'s, or whose `constraints.txt` is out of date.
5. Merge it with a merge commit (never squash or rebase, so `develop` stays equal to `main`) and the subject `Release: v<version> <summary>`. After every job passes, CI tags `v<version>` and publishes the GitHub release.
6. Fast-forward `develop` to `main` (`git switch develop && git pull && git merge --ff-only origin/main`), then start the next version there: `uv version --bump patch --bump dev` (`0.3.0` to `0.3.1.dev1`), and commit it. That assumes nothing about the next release: the release pull request sets the real number.
7. Update your own install to the release, on each machine you use: the README's Updating section has the command (the install command with the new `V` and `--reinstall`) and the checks after it, `deck-builder doctor` among them. An installed tool stays on the tag it came from, so a release never updates it for you.

### When a release goes wrong

Release tags never move and are never deleted (a ruleset enforces it, for admins too), so every fix goes forward.

- **The build or release job fails before the tag exists:** re-run it when the failure was transient. When the fix needs a change, make it on `develop` and release it as the next patch version (`uv version 0.3.1`); the untagged version is skipped, since CI only accepts a version higher than `main`'s.
- **The release job fails after GitHub created the tag:** the release is out, since installs come from the tag. Add any missing wheel or sdist with `gh release upload v<version> dist/*` from a local `uv build` of the tag.
- **A release is bad:** revert or finish the unready work on `develop`, fix the problem there, and release a patch version (`uv version 0.3.1`, then steps 1 to 6). Say in the changelog which version to skip, and tell users to roll back by installing the previous tag, as the README's Updating section shows.

## Security

Report vulnerabilities privately, as [SECURITY.md](SECURITY.md) describes.

## License

By contributing, you agree that your contributions are released under the [MIT License](LICENSE).
