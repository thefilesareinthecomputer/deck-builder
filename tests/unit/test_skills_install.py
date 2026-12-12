import json
from pathlib import Path

import pytest

from deck_builder import skills
from deck_builder.cli import main

REPO = Path(__file__).resolve().parents[2]


def run(*argv, capsys):
    code = main([*argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


@pytest.fixture(autouse=True)
def cli_on_path(monkeypatch):
    monkeypatch.setattr("deck_builder.doctor.mcp_command", lambda: ["deck-builder"])


def test_install_refuses_without_the_cli_on_path_and_names_the_pinned_install(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("deck_builder.doctor.mcp_command", lambda: None)
    monkeypatch.setattr("deck_builder.__version__", "0.3.0.dev1")
    code, out = run("skills", "install", "--target", str(tmp_path), "--yes", capsys=capsys)
    assert code == 2
    assert ("uv tool install git+https://github.com/thefilesareinthecomputer/deck-builder@v<version> -c "
            "https://raw.githubusercontent.com/thefilesareinthecomputer/deck-builder/v<version>/constraints.txt"
            ) in out["error"]
    assert list(tmp_path.iterdir()) == []


def test_plan_changes_nothing_without_yes(tmp_path, capsys):
    code, out = run("skills", "install", "--target", str(tmp_path), capsys=capsys)
    assert code == 0 and out["applied"] is False
    assert {x["status"] for x in out["links"]} == {"create"}
    assert list(tmp_path.iterdir()) == []


def test_yes_links_skills_and_agents_and_is_idempotent(tmp_path, capsys):
    run("skills", "install", "--target", str(tmp_path), "--yes", capsys=capsys)
    link = tmp_path / "skills" / "deck-builder"
    assert link.is_symlink() and (link / "SKILL.md").is_file()
    assert (tmp_path / "agents" / "deck-builder-agent.md").is_symlink()
    code, out = run("skills", "install", "--target", str(tmp_path), "--yes", capsys=capsys)
    assert {x["status"] for x in out["links"]} == {"linked"}


def test_existing_files_and_foreign_links_are_left_alone(tmp_path, capsys):
    mine = tmp_path / "skills" / "deck-brand"
    mine.mkdir(parents=True)
    (mine / "SKILL.md").write_text("my own")
    (tmp_path / "skills" / "deck-onboard").symlink_to(tmp_path / "my-skills" / "deck-onboard")
    code, out = run("skills", "install", "--target", str(tmp_path), "--yes", capsys=capsys)
    assert code == 0
    assert [i["code"] for i in out["issues"]] == ["SKILL_CONFLICT", "SKILL_CONFLICT"]
    assert (mine / "SKILL.md").read_text() == "my own"
    assert str((tmp_path / "skills" / "deck-onboard").readlink()) == str(tmp_path / "my-skills" / "deck-onboard")


def test_an_earlier_install_link_is_replaced_even_when_dangling(tmp_path, capsys):
    """A link from before skills shipped in the package (into a clone), or into a tool environment an update
    moved: both point at <...>/claude/skills/<name> or <...>/.claude/skills/<name>."""
    old = tmp_path / "skills" / "deck-builder"
    old.parent.mkdir(parents=True)
    gone = tmp_path / "gone-clone" / ".claude" / "skills" / "deck-builder"
    old.symlink_to(gone)
    code, out = run("skills", "install", "--target", str(tmp_path), capsys=capsys)
    planned = next(x for x in out["links"] if x["target"] == str(old))
    assert planned["status"] == "relink" and planned["was"] == str(gone)  # the plan shows what it replaces
    main(["skills", "install", "--target", str(tmp_path)])
    assert f" (was {gone})" in capsys.readouterr().out
    run("skills", "install", "--target", str(tmp_path), "--yes", capsys=capsys)
    assert old.resolve() == (REPO / ".claude" / "skills" / "deck-builder").resolve()


def test_run_from_source_links_the_clones_own_claude_folder_from_any_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert skills.source_root() == REPO / ".claude"


def test_an_installed_package_links_its_own_copy(tmp_path, monkeypatch):
    package = tmp_path / "site-packages" / "deck_builder"
    (package / "claude" / "skills" / "deck-builder").mkdir(parents=True)
    (package / "claude" / "skills" / "deck-builder" / "SKILL.md").write_text("packaged")
    monkeypatch.setattr("deck_builder.skills.__file__", str(package / "skills.py"))
    assert skills.source_root() == package / "claude"


def test_an_install_without_skills_is_an_environment_error(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("deck_builder.skills.__file__", str(tmp_path / "site" / "deck_builder" / "skills.py"))
    code, out = run("skills", "install", capsys=capsys)
    assert code == 2 and "has no skills to link" in out["error"] and "Install" in out["error"]
