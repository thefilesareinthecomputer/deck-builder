"""Prepare the tracked PowerPoint compatibility cases in an isolated project."""
import shutil
import tempfile
from pathlib import Path

import yaml

from deck_builder.cli import main

ROOT = Path(__file__).resolve().parents[1]


def prepare(root: Path) -> Path:
    cfg = root / "deck-builder.toml"
    out = root / "workspace" / "out"

    def run(*args: str | Path) -> None:
        argv = [str(a) for a in args]
        if main(["--config", str(cfg), *argv]):
            raise SystemExit(f"Could not prepare {' '.join(argv)}. Resolve the issue above and rerun.")

    run("project", "init", "--dir", root)
    run("build", "how-it-works")
    clients = root / "workspace" / "decks" / "bulk-outreach" / "clients.csv"
    run("build", "bulk-outreach", "--data", clients, "--name", "bulk-{{_row}}.pptx", "-o", out)

    for layout in ("minimal", "standard", "full", "designed"):
        slug = "designed-dark" if layout == "designed" else layout
        # Use the raw example assets. The CLI generates a fresh kit for each case.
        src = root / "inputs" / slug
        shutil.copytree(ROOT / "src/deck_builder/data/brands/neutral/assets", src / "assets")
        meta = yaml.safe_load((ROOT / "src/deck_builder/data/brands/neutral/brand.yaml").read_text())
        meta["slug"] = slug
        meta["generate"]["layout_set"] = layout
        if layout == "designed":
            meta["generate"]["theme"] = "dark"
            del meta["theme_colors"]  # The light kit maps slots to palette entries replaced below.
            meta["palette"] = {"primary": "38BDF8", "accent": "F59E0B"}
        source = src / "brand.yaml"
        source.write_text(yaml.safe_dump(meta))
        run("brand", "init", slug, "--from", source)
        if layout == "minimal":
            run("new", slug, "--brand", slug)
            run("build", slug)
        elif layout == "designed":
            run("build", "how-it-works", "--brand", slug, "-o", out / f"{slug}.pptx")
        else:
            row = src / "client.csv"
            row.write_text("\n".join(clients.read_text().splitlines()[:2]) + "\n")
            run("build", "bulk-outreach", "--brand", slug, "--data", row, "--name", f"{slug}.pptx", "-o", out)
    return out


if __name__ == "__main__":
    runs = ROOT / "tasks" / "powerpoint"
    runs.mkdir(parents=True, exist_ok=True)
    print(f"Test decks: {prepare(Path(tempfile.mkdtemp(dir=runs)))}")
