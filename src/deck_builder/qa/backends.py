"""PPTX -> PDF through PowerPoint for Mac (exact) or LibreOffice (close). Same output either way."""
from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from xml.sax.saxutils import escape

from deck_builder.errors import EnvError
from deck_builder.qa import tools

PP_CONTAINER = Path("~/Library/Containers/com.microsoft.Powerpoint/Data/deck-builder").expanduser()
PP_TIMEOUT = 180
LO_TIMEOUT = 300

# Open by path, save as PDF, close only that presentation. Quitting is decided by the caller.
APPLESCRIPT = """
on run argv
    set deckPath to item 1 of argv
    set pdfPath to item 2 of argv
    tell application "Microsoft PowerPoint"
        open (POSIX file deckPath)
        set pres to active presentation
        save pres in ((POSIX file pdfPath) as text) as save as PDF
        close pres saving no
    end tell
end run
"""


def choose(requested: str) -> str:
    if requested == "powerpoint":
        if not tools.powerpoint():
            raise EnvError("PowerPoint for Mac isn't installed; use --backend libreoffice")
        return "powerpoint"
    if requested == "libreoffice":
        if tools.soffice() is None:
            raise EnvError(f"LibreOffice not found; install it: {tools.install_hint('libreoffice')}")
        return "libreoffice"
    if tools.soffice() is not None:
        return "libreoffice"
    if tools.powerpoint():
        return "powerpoint"
    raise EnvError("no renderer: install Microsoft PowerPoint (Mac) or LibreOffice "
                   f"({tools.install_hint('libreoffice')})")


FONT_DIR = Path(__file__).resolve().parents[1] / "data" / "fonts"
MAC_FONT_DIRS = ("/System/Library/Fonts", "/Library/Fonts", "~/Library/Fonts")
FONT_CACHE = Path("~/Library/Caches/deck-builder/fontconfig").expanduser()


def lo_env(tmp: str) -> dict[str, str]:
    """Keep system fonts and make packaged fonts visible to this LibreOffice process only."""
    env = dict(os.environ)
    if "FONTCONFIG_FILE" in env:
        return env
    conf = Path(tmp, "fonts.conf")
    dirs = f"<dir>{escape(str(FONT_DIR))}</dir>"
    if sys.platform == "darwin":
        system = "".join(f"<dir>{escape(d)}</dir>" for d in MAC_FONT_DIRS)
        dirs = system + dirs + f"<cachedir>{escape(str(FONT_CACHE))}</cachedir>"
    else:
        dirs = "<include>/etc/fonts/fonts.conf</include>" + dirs
    conf.write_text(f'<?xml version="1.0"?><fontconfig>{dirs}</fontconfig>\n', encoding="utf-8")
    env["FONTCONFIG_FILE"] = str(conf)
    return env


def _acquire_profile_lock(profile_dir: Path) -> Path | None:
    """Try to claim the cached LibreOffice profile lock; returns the lock path or None if busy."""
    profile_dir.mkdir(parents=True, exist_ok=True)
    lock = profile_dir / ".lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        try:
            age = time.time() - lock.stat().st_mtime
        except OSError:
            return None
        if age < LO_TIMEOUT * 2:
            return None
        lock.unlink(missing_ok=True)
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return None
    os.close(fd)
    return lock


_ACTIVE_PROFILE_DIR: Path | None = None


@contextlib.contextmanager
def use_profile_dir(path: Path | None) -> Iterator[None]:
    """Scope a cached LibreOffice profile folder to the enclosed render call."""
    global _ACTIVE_PROFILE_DIR
    prev = _ACTIVE_PROFILE_DIR
    _ACTIVE_PROFILE_DIR = path
    try:
        yield
    finally:
        _ACTIVE_PROFILE_DIR = prev


def libreoffice(pptx: Path, pdf: Path, profile_dir: Path | None = None) -> None:
    exe = tools.soffice()
    if exe is None:
        raise EnvError("LibreOffice not found")
    target_profile = profile_dir if profile_dir is not None else _ACTIVE_PROFILE_DIR
    lock = _acquire_profile_lock(target_profile) if target_profile is not None else None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            if lock is not None and target_profile is not None:
                user_dir = target_profile / "user"
                user_dir.mkdir(parents=True, exist_ok=True)
                profile = user_dir.resolve().as_uri()
            else:
                profile = Path(tmp, "profile").as_uri()  # throwaway profile: never touches the user's LibreOffice
            cmd = [exe, f"-env:UserInstallation={profile}", "--headless", "--norestore", "--convert-to", "pdf",
                   "--outdir", tmp, str(pptx.resolve())]  # absolute, so a name can't read as an option
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=LO_TIMEOUT, env=lo_env(tmp))
            except subprocess.TimeoutExpired as e:
                raise EnvError(f"LibreOffice took longer than {LO_TIMEOUT}s; nothing was rendered") from e
            out = Path(tmp, pptx.stem + ".pdf")
            if not out.is_file():
                said = proc.stderr.strip() or proc.stdout.strip()
                if said:
                    raise EnvError(f"LibreOffice didn't produce a PDF (exit code {proc.returncode}): {said}")
                # An agent's command sandbox (macOS Seatbelt) stops LibreOffice before it can say anything.
                raise EnvError(f"LibreOffice didn't produce a PDF: exit code {proc.returncode} with no output. "
                               "If this runs inside an agent's command sandbox, LibreOffice can't start there: "
                               "build and check without --render, then run `deck-builder render <pptx>` outside "
                               "the sandbox")
            shutil.copyfile(out, pdf)
    finally:
        if lock is not None:
            lock.unlink(missing_ok=True)


def _running() -> bool:
    proc = subprocess.run(["osascript", "-e", 'application "Microsoft PowerPoint" is running'],
                          capture_output=True, text=True, timeout=20)
    return proc.stdout.strip() == "true"


def _stage_error(stage: Path, error: OSError) -> EnvError:
    return EnvError(f"Cannot stage the PowerPoint render in {stage}: {error.strerror or error}. "
                    "Allow the app running this command to access the folder in Privacy & Security, "
                    "or set DECK_BUILDER_POWERPOINT_DIR to a writable folder PowerPoint can open.")


def _stage_lock(stage: Path) -> Path:
    stage.mkdir(parents=True, exist_ok=True)
    lock = stage / ".lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as e:
        if time.time() - lock.stat().st_mtime < PP_TIMEOUT * 2:
            raise EnvError(f"another render is using PowerPoint (lock {lock}); try again shortly") from e
        lock.unlink()  # stale lock from a crashed run
        lock.touch(exist_ok=False)
    return lock


def powerpoint(pptx: Path, pdf: Path) -> None:
    """Unverified on a real Mac until scripts/probe_powerpoint.sh passes; callers flag the result."""
    override = os.environ.get("DECK_BUILDER_POWERPOINT_DIR")
    stage = Path(override).expanduser() if override else PP_CONTAINER
    try:
        stage = stage.resolve()
        lock = _stage_lock(stage)
    except OSError as e:
        raise _stage_error(stage, e) from e
    try:
        stem = f"render-{os.getpid()}"
        src, out = stage / f"{stem}.pptx", stage / f"{stem}.pdf"
        try:
            shutil.copyfile(pptx, src)
        except OSError as e:
            if e.filename == str(pptx):
                raise EnvError(f"Cannot read {pptx}: {e.strerror}. Check the input file and its permissions.") from e
            raise _stage_error(stage, e) from e
        was_running = _running()
        try:
            proc = subprocess.run(["osascript", "-", str(src), str(out)], input=APPLESCRIPT, capture_output=True,
                                  text=True, timeout=PP_TIMEOUT)
        except subprocess.TimeoutExpired as e:
            raise EnvError(f"PowerPoint took longer than {PP_TIMEOUT}s (a dialog may be open); it was left "
                           "running", code="OFFICE_REPAIR") from e
        if "-1743" in proc.stderr:
            raise EnvError("macOS denied automation of PowerPoint. Allow it in System Settings > Privacy & "
                           "Security > Automation for the app running this command, then retry")
        if proc.returncode != 0 or not out.is_file():
            raise EnvError(f"PowerPoint didn't produce a PDF: {proc.stderr.strip()}", code="OFFICE_REPAIR")
        shutil.copyfile(out, pdf)
        for p in (src, out):
            p.unlink(missing_ok=True)
        if not was_running:
            subprocess.run(["osascript", "-e", 'tell application "Microsoft PowerPoint" to quit'],
                           capture_output=True, timeout=30)
    finally:
        lock.unlink(missing_ok=True)


def to_pdf(backend: str, pptx: Path, pdf: Path, profile_dir: Path | None = None) -> None:
    if backend == "powerpoint":
        powerpoint(pptx, pdf)
    else:
        libreoffice(pptx, pdf, profile_dir=profile_dir)
