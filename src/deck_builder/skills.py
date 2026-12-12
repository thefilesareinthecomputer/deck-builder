"""`skills install`: link the skills and agents this engine was installed with into a Claude Code setup.

They ship in the package (`deck_builder/claude/`), so a link always matches the installed engine, and an
update that reinstalls the tool updates every repo that uses them. Run from source (`uv run` or `uv sync`
in a clone), the engine links the clone's own `.claude/`. Changes nothing without --yes, never replaces a
file or folder, and replaces only a link an earlier `skills install` made.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from deck_builder.errors import EnvError

SKILLS = ("deck-builder", "deck-brand", "deck-onboard")
AGENTS = ("deck-builder-agent.md", "deck-brand-agent.md", "deck-decomposer-agent.md", "deck-storyteller-agent.md",
          "deck-validator-agent.md")


@dataclass
class Link:
    source: Path
    target: Path
    status: str  # create | linked | relink | conflict
    was: str = ""  # relink only: where the link pointed before, shown in the plan so the user sees what's replaced


def source_root() -> Path:
    """The folder holding `skills/` and `agents/`: the installed package's copy, else, run from source, the
    clone's `.claude/` beside `src/`."""
    package = Path(__file__).resolve().parent
    for root in (package / "claude", package.parents[1] / ".claude"):
        if (root / "skills" / "deck-builder" / "SKILL.md").is_file():
            return root
    raise EnvError(f"this install of deck-builder has no skills to link (looked in {package / 'claude'}); "
                   "reinstall a release as the README's Install section shows")


def _ours(dst: Path) -> bool:
    """A link an earlier `skills install` made: it points at <...>/claude/skills/<name> or
    <...>/.claude/agents/<name>, from a package or a clone, even if that folder is gone now."""
    parts = Path(os.readlink(dst)).parts
    return len(parts) >= 3 and parts[-1] == dst.name and parts[-2] == dst.parent.name \
        and parts[-3] in ("claude", ".claude")


def plan(root: Path, target: Path) -> list[Link]:
    links = []
    pairs = [(root / "skills" / s, target / "skills" / s) for s in SKILLS]
    pairs += [(root / "agents" / a, target / "agents" / a) for a in AGENTS]
    for src, dst in pairs:
        was = ""
        if dst.is_symlink() and dst.resolve() == src.resolve():
            status = "linked"
        elif dst.is_symlink() and _ours(dst):
            status, was = "relink", os.readlink(dst)
        elif dst.exists() or dst.is_symlink():
            status = "conflict"
        else:
            status = "create"
        links.append(Link(src, dst, status, was))
    return links


def apply(links: list[Link]) -> None:
    for link in links:
        if link.status in ("create", "relink"):
            if link.status == "relink":
                link.target.unlink()
            link.target.parent.mkdir(parents=True, exist_ok=True)
            link.target.symlink_to(link.source, target_is_directory=link.source.is_dir())
            link.status = "linked"
