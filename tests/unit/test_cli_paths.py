"""Where the CLI reads decks from and writes to, and the hints it prints when a path is wrong."""
import json
from pathlib import Path

from test_check import GOOD

from conftest import cli_json, write_deck
from deck_builder.cli import main


def test_check_and_build_accept_the_deck_folder(ws, capsys):
    write_deck(ws, GOOD)
    code, out = cli_json(ws, "check", str(ws / "decks"), capsys=capsys)
    assert code == 0, out["issues"]
    assert out["input"] == str(ws / "decks" / "deck.md")
    code, out = cli_json(ws, "build", str(ws / "decks"), capsys=capsys)
    assert code == 0, out["issues"]
    assert Path(out["output"]) == ws / "out" / "decks.pptx"


def test_a_folder_without_a_deck_file_is_a_clear_error(ws, capsys):
    code, out = cli_json(ws, "check", str(ws / "decks"), capsys=capsys)
    assert code == 2
    assert "no deck.md, deck.xlsx, deck.csv in" in out["error"]


def test_a_folder_with_two_deck_files_is_ambiguous(ws, capsys):
    write_deck(ws, GOOD)
    (ws / "decks" / "deck.csv").write_text("title\nAnother deck\n")
    code, out = cli_json(ws, "check", str(ws / "decks"), capsys=capsys)
    assert code == 2
    assert out["code"] == "AMBIGUOUS_DECK"
    assert "deck.md" in out["error"] and "deck.csv" in out["error"]


def test_build_output_to_an_existing_folder(ws, capsys):
    deck = write_deck(ws, GOOD)
    (ws / "outbox").mkdir()
    code, out = cli_json(ws, "build", str(deck), "-o", str(ws / "outbox"), capsys=capsys)
    assert code == 0, out["issues"]
    assert Path(out["output"]) == ws / "outbox" / "decks.pptx"
    assert Path(out["output"]).is_file()


def test_build_output_to_a_new_folder_with_a_trailing_slash(ws, capsys):
    deck = write_deck(ws, GOOD)
    code, out = cli_json(ws, "build", str(deck), "-o", f"{ws / 'new'}/", capsys=capsys)
    assert code == 0, out["issues"]
    assert Path(out["output"]) == ws / "new" / "decks.pptx"
    assert Path(out["output"]).is_file()


def test_render_given_a_deck_points_at_check_render(ws, capsys):
    deck = write_deck(ws, GOOD)
    for target in (deck, deck.parent):
        code, out = cli_json(ws, "render", str(target), capsys=capsys)
        assert code == 2
        assert f"check {target} --render" in out["error"]


def test_render_rejects_a_file_that_isnt_a_pptx(ws, capsys):
    other = ws / "notes.txt"
    other.write_text("not a deck")
    code, out = cli_json(ws, "render", str(other), capsys=capsys)
    assert code == 2
    assert "render takes a .pptx file, not .txt" in out["error"]


def test_unknown_brand_without_a_config_says_to_run_init(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DECK_BUILDER_CONFIG", raising=False)
    monkeypatch.setattr("deck_builder.config.USER_CONFIG", tmp_path / "none.toml")
    assert main(["brand", "check", "acme", "--json"]) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["code"] == "UNKNOWN_BRAND"
    assert "no deck-builder.toml in this folder or above it" in out["error"]
    assert "`deck-builder init`" in out["error"]


def test_unknown_brand_with_a_config_has_no_init_hint(ws, capsys):
    code, out = cli_json(ws, "brand", "check", "acme", capsys=capsys)
    assert code == 2
    assert out["code"] == "UNKNOWN_BRAND"
    assert "deck-builder init" not in out["error"]


def test_human_output_names_explain_for_the_error_codes(ws, capsys):
    deck = write_deck(ws, "## A\nlayout: nope\n\n## B — synergy\nlayout: title\n")
    code, payload = cli_json(ws, "check", str(deck), capsys=capsys)
    errors = sorted({i["code"] for i in payload["issues"] if i["severity"] == "error"})
    assert len(errors) >= 2
    main(["--config", str(ws / "deck-builder.toml"), "check", str(deck)])
    hints = [ln for ln in capsys.readouterr().err.splitlines() if ln.startswith("for the fix:")]
    assert hints == [f"for the fix: deck-builder explain {errors[0]} (also {', '.join(errors[1:])})"]


def test_human_output_without_errors_has_no_explain_line(ws, capsys):
    main(["--config", str(ws / "deck-builder.toml"), "check", str(write_deck(ws, GOOD))])
    assert "for the fix:" not in capsys.readouterr().err


def test_init_creates_a_folder_that_doesnt_exist(tmp_path, capsys):
    root = tmp_path / "talks" / "q4"
    assert main(["init", "--dir", str(root), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert (root / "deck-builder.toml").is_file()
    assert str(root) in out["created"]


def test_init_on_a_file_is_a_clear_error(tmp_path, capsys):
    target = tmp_path / "deck.md"
    target.write_text("## A\n")
    assert main(["init", "--dir", str(target), "--json"]) == 2
    assert "init needs a folder" in json.loads(capsys.readouterr().out)["error"]


def test_paths_reports_workspace_and_deck_locations(ws, capsys):
    code, out = cli_json(ws, "paths", capsys=capsys)
    assert code == 0
    assert Path(out["workspace"]) == ws
    assert Path(out["decks"]) == ws / "decks"
    assert Path(out["out"]) == ws / "out"
    assert Path(out["scratch"]) == ws / "scratch"
    assert Path(out["cache"]) == ws / ".cache"

    deck = write_deck(ws, GOOD)
    code, out = cli_json(ws, "paths", str(deck), capsys=capsys)
    assert code == 0
    assert Path(out["deck"]["staging"]["deck"]["path"]) == deck
    assert out["deck"]["staging"]["deck"]["exists"] is True
    assert Path(out["deck"]["inputs"]["source"]["path"]) == deck.parent / "source"
    assert Path(out["deck"]["outputs"]["pptx"]["path"]) == ws / "out" / "decks.pptx"
    assert out["deck"]["outputs"]["pptx"]["exists"] is False


def test_new_scaffolds_deck_folder_and_passes_check(ws, capsys):
    code, out = cli_json(ws, "new", "q4-plan", "--brand", "stock", "--title", "Q4 Delivery Plan", capsys=capsys)
    assert code == 0, out
    deck_dir = ws / "decks" / "q4-plan"
    assert (deck_dir / "deck.md").is_file()
    assert (deck_dir / "source").is_dir()
    assert (deck_dir / "assets").is_dir()
    assert (deck_dir / "assets" / "screenshots").is_dir()
    assert "next" in out
    code, checked = cli_json(ws, "check", str(deck_dir), capsys=capsys)
    assert code == 0, checked["issues"]


def test_new_refuses_overwrite_without_force(ws, capsys):
    code, _ = cli_json(ws, "new", "q4-plan", "--brand", "stock", capsys=capsys)
    assert code == 0
    code, out = cli_json(ws, "new", "q4-plan", "--brand", "stock", capsys=capsys)
    assert code == 2
    assert "--force" in out["error"]


def test_stage_copies_inputs_and_returns_deck_md_refs(ws, tmp_path, capsys):
    code, _ = cli_json(ws, "new", "q4-plan", "--brand", "stock", capsys=capsys)
    assert code == 0
    note = tmp_path / "brief.md"
    note.write_text("# Brief\n", encoding="utf-8")
    shot = tmp_path / "screen.png"
    shot.write_bytes(b"\x89PNG\r\n\x1a\n")
    code, out = cli_json(ws, "stage", "q4-plan", str(note), capsys=capsys)
    assert code == 0, out
    assert out["staged"][0]["kind"] == "source"
    assert out["staged"][0]["ref"] == "source/brief.md"
    assert (ws / "decks" / "q4-plan" / "source" / "brief.md").is_file()
    assert note.is_file()  # original untouched

    code, out = cli_json(ws, "stage", "q4-plan", str(shot), "--as", "screenshot", capsys=capsys)
    assert code == 0, out
    assert out["staged"][0]["kind"] == "screenshot"
    assert out["staged"][0]["ref"] == "assets/screenshots/screen.png"
    assert (ws / "decks" / "q4-plan" / "assets" / "screenshots" / "screen.png").is_file()


def test_project_remembers_workspace_and_deck_names_from_subfolders(tmp_path, capsys, monkeypatch):
    assert main(["project", "init", "--dir", str(tmp_path), "--workspace", "presentations"]) == 0
    capsys.readouterr()
    monkeypatch.chdir(tmp_path / "presentations")
    assert main(["deck", "new", "brief", "--title", "Decision: North"]) == 0
    capsys.readouterr()
    assert main(["project", "paths", "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert "brief" in info["deck_names"]
    assert main(["deck", "check", "brief", "--spine", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["spine"][0]["title"] == "Decision: North"
    assert out["spine"][0]["layout"] == "title"
    assert not list(Path("out").glob("*.pptx"))
    assert main(["build", "brief", "--json"]) == 0
    assert Path(json.loads(capsys.readouterr().out)["output"]) == Path.cwd() / "out" / "brief.pptx"


def test_slug_cannot_hide_ambiguous_sources(ws, capsys):
    root = ws / "decks" / "review"
    root.mkdir()
    for name in ("deck.csv", "deck.md"):
        (root / name).touch()
    for cmd in ("paths", "check", "build"):
        code, out = cli_json(ws, cmd, "review", capsys=capsys)
        assert code == 2 and out["code"] == "AMBIGUOUS_DECK"


def test_token_only_change_requires_visual_review(ws, capsys):
    import yaml

    deck = write_deck(ws, GOOD)
    code, first = cli_json(ws, "build", str(deck), capsys=capsys)
    assert code == 0
    path = ws / "brands" / "stock" / "tokens.yaml"
    tokens = yaml.safe_load(path.read_text())
    tokens["table"]["header_fill"] = "ink"
    path.write_text(yaml.safe_dump(tokens))
    code, second = cli_json(ws, "build", str(deck), capsys=capsys)
    assert code == 0 and second["changed_slides"] == first["changed_slides"]


def test_project_deck_and_output_roots_are_shared_by_commands(ws, capsys):
    cfg = ws / "deck-builder.toml"
    cfg.write_text('decks_dir = "briefs"\noutput_dir = "delivery"\n' + cfg.read_text())
    code, created = cli_json(ws, "deck", "new", "forecast", capsys=capsys)
    assert code == 0 and Path(created["dir"]) == ws / "briefs" / "forecast"
    code, built = cli_json(ws, "deck", "build", "forecast", capsys=capsys)
    assert code == 0 and Path(built["output"]) == ws / "delivery" / "forecast.pptx"
    code, paths = cli_json(ws, "paths", "forecast", capsys=capsys)
    assert paths["deck"]["outputs"]["pptx"]["path"] == built["output"]
    cfg.write_text(cfg.read_text().replace('"delivery"', '"../delivery"'))
    code, error = cli_json(ws, "paths", capsys=capsys)
    assert code == 2 and "output_dir" in error["error"]


def test_paths_refuses_to_guess_output_for_unreadable_source(ws, capsys):
    deck = write_deck(ws, GOOD)
    deck.write_bytes(b"\xffbroken")
    code, out = cli_json(ws, "project", "paths", str(deck), capsys=capsys)
    assert code == 2 and out["error"]


def test_spine_marks_sources_only_on_the_slide_with_the_note(ws, capsys):
    deck = write_deck(ws, GOOD)
    code, out = cli_json(ws, "deck", "check", str(deck), "--spine", capsys=capsys)
    assert code == 0
    assert [s["source_note"] for s in out["spine"][:3]] == [False, True, False]
    code, out = cli_json(ws, "check", str(deck), "--spine", "--render", capsys=capsys)
    assert code == 2 and "Drop --render" in out["error"]
