"""Config resolution: --config, $DECK_BUILDER_CONFIG, nearest deck-builder.toml, user config, defaults."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from deck_builder.errors import EnvError

FILENAME = "deck-builder.toml"
USER_CONFIG = Path("~/.config/deck-builder/config.toml")
ENV_VAR = "DECK_BUILDER_CONFIG"


@dataclass
class RenderConfig:
    backend: str = "auto"
    dpi: int = 96
    contact_batch: int = 20


@dataclass
class Config:
    path: Path | None  # None when built-in defaults are in use
    root: Path  # paths in the config resolve against this directory
    workspace: Path
    brand_paths: list[Path]
    decks_dir: Path
    output_dir: Path
    default_brand: str | None = None
    render: RenderConfig = field(default_factory=RenderConfig)

    @property
    def found(self) -> bool:
        return self.path is not None


def _resolve(root: Path, p: str) -> Path:
    q = Path(p).expanduser()
    return q if q.is_absolute() else (root / q)


def _widens_reach(full: Path, root: Path, *, allow_root: bool = False) -> str | None:
    """A reason this config value would widen the MCP server's reach, or None if it's fine.

    allow_root: the config folder itself is fine (some setups use workspace = "."); brand_paths has
    no such case, since a brand kit folder is never the config folder.
    """
    if full == Path.home().resolve():
        return "the user's home folder"
    if full.parent == full:  # a filesystem root such as / or C:\
        return "the filesystem root"
    if full in root.parents or (full == root and not allow_root):
        return "the config folder or one of its ancestors"
    return None


def _brand_path(root: Path, path: Path, entry: str) -> Path:
    full = _resolve(root, entry)
    reason = _widens_reach(full.resolve(), root)
    if reason is not None:
        raise EnvError(f"{path}: brand_paths entry {entry!r} resolves to {reason}; use a folder dedicated to "
                       "brand kits")
    return full


def workspace_path(root: Path, path: Path, entry: str, *, allow_root: bool = True) -> Path:
    full = _resolve(root, entry)
    reason = _widens_reach(full.resolve(), root, allow_root=allow_root)
    if reason is not None:
        raise EnvError(f"{path}: workspace {entry!r} resolves to {reason}; use a folder dedicated to this project")
    return full


def _find_upward(start: Path) -> Path | None:
    for d in [start, *start.parents]:
        cand = d / FILENAME
        if cand.is_file():
            return cand
    return None


def locate(explicit: str | None, cwd: Path) -> Path | None:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise EnvError(f"config file not found: {p}; --config takes a deck-builder.toml, which "
                           "`deck-builder init` makes, and goes before the command")
        return p
    env = os.environ.get(ENV_VAR)
    if env:
        p = Path(env).expanduser()
        if not p.is_file():
            raise EnvError(f"{ENV_VAR} points at a missing file: {p}")
        return p
    found = _find_upward(cwd.resolve())
    if found:
        return found
    user = USER_CONFIG.expanduser()
    return user if user.is_file() else None


def load(explicit: str | None = None, cwd: Path | None = None) -> Config:
    cwd = cwd or Path.cwd()
    path = locate(explicit, cwd)
    if path is None:
        root = cwd.resolve()
        ws = root / "workspace"
        return Config(path=None, root=root, workspace=ws, brand_paths=[ws / "brands"],
                      decks_dir=ws / "decks", output_dir=ws / "out")
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise EnvError(f"{path}: invalid TOML: {e}") from e
    root = path.parent.resolve()
    ws = workspace_path(root, path, str(raw.get("workspace", "workspace")))
    brand_paths = [_brand_path(root, path, str(p)) for p in raw.get("brand_paths", [str(ws / "brands")])]

    def directory(key: str, default: str) -> Path:
        entry = raw.get(key, default)
        if not isinstance(entry, str) or not entry.strip() or Path(entry).is_absolute():
            raise EnvError(f"{path}: {key} needs a folder name relative to the workspace")
        folder = ws / entry
        if ws.resolve() not in folder.resolve().parents or ".." in folder.parts[len(ws.parts):]:
            raise EnvError(f"{path}: choose a {key} folder inside the workspace")
        return folder

    decks, output = directory("decks_dir", "decks"), directory("output_dir", "out")
    if decks.resolve().is_relative_to(output.resolve()) or output.resolve().is_relative_to(decks.resolve()):
        raise EnvError(f"{path}: use separate folders for decks_dir and output_dir")
    r = raw.get("render", {}) or {}
    numbers = {}
    for key, default in (("dpi", 96), ("contact_batch", 20)):
        try:
            numbers[key] = int(r.get(key, default))
        except (TypeError, ValueError) as e:
            raise EnvError(f"{path}: render.{key} must be a whole number, not {r.get(key)!r}") from e
    render = RenderConfig(backend=str(r.get("backend", "auto")), **numbers)
    if render.backend not in ("auto", "powerpoint", "libreoffice"):
        raise EnvError(f"{path}: render.backend must be auto, powerpoint or libreoffice")
    return Config(
        path=path,
        root=root,
        workspace=ws,
        brand_paths=brand_paths,
        decks_dir=decks,
        output_dir=output,
        default_brand=raw.get("default_brand"),
        render=render,
    )
