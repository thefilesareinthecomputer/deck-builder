"""Every setup error a caller is likely to hit says what exists or which command to run next, so a model
driving the CLI from its output alone never reaches a dead end."""
import pytest
from test_check import GOOD

from conftest import cli_json
from deck_builder import confine, pipeline
from deck_builder.cli import main
from deck_builder.errors import EXIT_ENV, EnvError


@pytest.fixture
def q3(ws):
    deck = ws / "decks" / "q3" / "deck.md"
    deck.parent.mkdir()
    deck.write_text(GOOD, encoding="utf-8")
    return deck


@pytest.mark.parametrize("argv, says", [
    # a deck path that doesn't exist lists the decks under the nearest folder that does
    (["check", "{ws}/decks/nowhere/deck.md"], ["deck not found", "decks under", "decks/q3"]),
    # a folder that holds decks but isn't one names them
    (["check", "{ws}/decks"], ["no deck.md, deck.xlsx, deck.csv in", "decks/q3"]),
    # render takes a built .pptx; a missing one says how to build it
    (["render", "{ws}/out/q3.pptx"], ["not found", "deck-builder check <deck> --render"]),
    # inspect says what it takes
    (["inspect", "{ws}/missing.pptx"], ["not found", "inspect takes a .pptx or .potx file"]),
    # import of a deck file points to build, which makes the .pptx
    (["import", "{ws}/decks/q3/deck.md", "{ws}/decks/again", "--brand", "stock"],
     ["import takes an existing .pptx file", "deck-builder build"]),
])
def test_a_setup_error_says_what_exists_or_what_to_run(ws, q3, capsys, argv, says):
    code, out = cli_json(ws, *[a.format(ws=ws) for a in argv], capsys=capsys)
    assert code == EXIT_ENV
    for text in says:
        assert text in out["error"], (text, out["error"])


def test_a_deck_path_with_no_deck_anywhere_near_says_what_a_deck_is(ws, capsys):
    code, out = cli_json(ws, "check", str(ws / "decks" / "nowhere" / "deck.md"), capsys=capsys)
    assert code == EXIT_ENV
    assert "a deck is a deck.md, deck.xlsx or deck.csv" in out["error"] and "deck-builder init" in out["error"]


def test_a_missing_config_file_says_how_to_make_one(ws, capsys):
    code = main(["--config", str(ws / "missing.toml"), "brand", "list", "--json"])
    err = capsys.readouterr().out
    assert code == EXIT_ENV
    assert "config file not found" in err and "deck-builder init" in err


def test_a_coded_setup_error_points_to_explain_in_text_output(ws, capsys):
    code = main(["--config", str(ws / "deck-builder.toml"), "brand", "show", "nope"])
    err = capsys.readouterr().err
    assert code == EXIT_ENV
    assert err.splitlines()[0].startswith("error UNKNOWN_BRAND: no brand 'nope'")
    assert "for the fix: deck-builder explain UNKNOWN_BRAND" in err


def test_assets_takes_a_deck_folder_as_check_and_build_do(ws, q3, capsys):
    code, out = cli_json(ws, "assets", str(q3.parent), capsys=capsys)
    assert code == 0, out
    assert out["deck"] == str(q3)


@pytest.mark.parametrize("argv, says", [
    (["check", "{deck}", "--force"], "--force applies only with --render"),
    (["check", "{deck}", "--backend", "libreoffice"], "--backend applies only with --render"),
    (["brand", "show", "stock", "extra"], "brand show doesn't use the second argument; it takes the slug"),
    (["brand", "list", "--force"], "brand list doesn't use --force"),
    (["brand", "copy", "stock", "stock-two", "--out", "{ws}/elsewhere"], "brand copy doesn't use --out"),
])
def test_an_input_the_command_would_ignore_is_refused_with_what_it_takes(ws, q3, capsys, argv, says):
    code, out = cli_json(ws, *[a.format(ws=ws, deck=q3) for a in argv], capsys=capsys)
    assert code == EXIT_ENV
    assert says in out["error"], out["error"]


def test_a_deck_search_never_names_a_folder_outside_the_confined_area(tmp_path):
    """Inside an MCP call the "decks near here" hint stays inside the workspace, even when the configured
    workspace folder is missing (so the nearest existing folder is above it) or a deck folder is a symlink
    pointing out."""
    private = tmp_path / "outside" / "private-proj"
    private.mkdir(parents=True)
    (private / "deck.md").write_text("x", encoding="utf-8")
    missing_ws = tmp_path / "outside" / "ws"
    with confine.scoped(missing_ws), pytest.raises(EnvError) as e:
        pipeline.deck_path(missing_ws / "decks" / "x" / "deck.md")
    assert "private-proj" not in str(e.value) and "decks under" not in str(e.value)

    decks = tmp_path / "ws2" / "decks"
    decks.mkdir(parents=True)
    (decks / "lnk").symlink_to(private)
    with confine.scoped(tmp_path / "ws2"), pytest.raises(EnvError) as e:
        pipeline.deck_path(decks)
    assert "lnk" not in str(e.value)


@pytest.mark.parametrize("slide, says", [
    # a field line written after the content lands in the body as text
    ("## A\nlayout: content\n\n- one\n- two\n\ntakeaway: the point\n",
     "`takeaway:` comes after the slide's content, so it shows as text; field lines go right under the heading"),
    # a notes marker written any way but a bare `Notes:` line shows on the slide
    ("## A\nlayout: content\n\n- one\n\nSpeaker notes: Source: the log.\n",
     "shows on the slide; speaker notes start at a line holding only `Notes:`"),
    ("## A\nlayout: content\n\n- one\n\nNotes: Source: the log.\n",
     "shows on the slide; speaker notes start at a line holding only `Notes:`"),
])
def test_a_misplaced_field_or_notes_line_is_reported_where_it_lands(ws, capsys, slide, says):
    deck = ws / "decks" / "misplaced.md"
    deck.write_text("---\nbrand: stock\n---\n\n" + slide, encoding="utf-8")
    code, out = cli_json(ws, "check", str(deck), capsys=capsys)
    found = [i for i in out["issues"] if i["code"] == "MISPLACED_LINE"]
    assert found and found[0]["severity"] == "warning", out["issues"]
    assert says in found[0]["message"]


def test_a_field_line_after_a_chart_says_where_field_lines_go(ws, capsys):
    deck = ws / "decks" / "chart.md"
    deck.write_text("---\nbrand: stock\n---\n\n## A\nlayout: chart\n\n```chart\ntype: column\n"
                    "categories: [a, b]\nseries: [{name: s, values: [1, 2]}]\n```\n\ntakeaway: up\n",
                    encoding="utf-8")
    code, out = cli_json(ws, "check", str(deck), capsys=capsys)
    assert code == 1
    parse = next(i for i in out["issues"] if i["code"] == "PARSE")
    assert "`takeaway:` comes after the chart" in parse["message"]
    assert "field lines go right under the heading" in parse["message"]
