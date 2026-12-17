"""The release version rules in .github/scripts/version_bump.py, which CI runs on every pull request."""
import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("version_bump", REPO / ".github" / "scripts" / "version_bump.py")
assert _spec is not None and _spec.loader is not None
version_bump = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(version_bump)


@pytest.fixture
def pyproject(tmp_path):
    def write(name: str, version: str) -> str:
        path = tmp_path / f"{name}.toml"
        path.write_text(f'[project]\nname = "deck-builder"\nversion = "{version}"\n')
        return str(path)
    return write


def run(capsys, *argv):
    code = version_bump.main(list(argv))
    out = capsys.readouterr()
    return code, out.out.strip(), out.err.strip()


@pytest.mark.parametrize(("main", "head"), [("0.2.0", "0.3.0"), ("0.9.0", "0.10.0"), ("0.2.0", "0.2.1")])
def test_a_release_pr_with_a_higher_final_version_passes(capsys, pyproject, main, head):
    assert run(capsys, "check", pyproject("a", main), pyproject("b", head)) == (0, f"version {main} -> {head}", "")


@pytest.mark.parametrize(("main", "head"), [("0.3.0", "0.3.0"), ("0.10.0", "0.9.9"), ("0.2.0", "0.3.0.dev1")])
def test_a_release_pr_that_doesnt_raise_to_a_final_version_fails_with_the_fix(capsys, pyproject, main, head):
    code, out, err = run(capsys, "check", pyproject("a", main), pyproject("b", head))
    assert code == 1 and out == "" and "uv version --bump stable" in err


def test_develop_must_carry_a_dev_release(capsys, pyproject):
    assert run(capsys, "check-dev", pyproject("a", "0.3.0.dev1")) == (0, "version 0.3.0.dev1 is a dev release", "")
    code, _, err = run(capsys, "check-dev", pyproject("b", "0.3.0"))
    assert code == 1 and "uv version --bump patch --bump dev" in err and "--bump minor" not in err


def test_a_dev_release_sorts_before_its_final_version(pyproject):
    dev, final = (version_bump.read_version(Path(pyproject(n, v))) for n, v in (("a", "0.3.0.dev1"), ("b", "0.3.0")))
    assert dev < final and str(dev) == "0.3.0.dev1" and str(final) == "0.3.0"


@pytest.mark.parametrize("version", ["1.0.0rc1", "1.0", "v1.0.0"])
def test_a_version_in_neither_form_is_refused(capsys, pyproject, version):
    code, _, err = run(capsys, "show", pyproject("a", version))
    assert code == 2 and "not MAJOR.MINOR.PATCH or MAJOR.MINOR.PATCH.devN" in err


def test_a_missing_file_is_refused_by_name(capsys, tmp_path):
    code, _, err = run(capsys, "show", str(tmp_path / "nope.toml"))
    assert code == 2 and "nope.toml" in err


def test_show_reads_this_repos_version(capsys):
    from importlib.metadata import version

    assert run(capsys, "show", str(REPO / "pyproject.toml")) == (0, version("deck-builder"), "")
