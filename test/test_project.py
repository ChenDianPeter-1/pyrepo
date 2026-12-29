from pathlib import Path
from shutil import copytree
import pytest
from pytest_mock import MockerFixture
from pyrepo.project import Project, add_typing_env
from test_helpers import DATA_DIR, assert_dirtrees_eq, case_dirs, mock_git


@case_dirs("add_pyversion")
def test_add_pyversion(dirpath: Path, mocker: MockerFixture, tmp_path: Path) -> None:
    mgitcls, mgit = mock_git(mocker, get_default_branch="master")
    tmp_path /= "tmp"  # copytree() can't copy to a dir that already exists
    copytree(dirpath / "before", tmp_path)
    proj = Project.from_directory(tmp_path)
    proj.add_pyversion("3.9")
    mgitcls.assert_called_once_with(dirpath=tmp_path)
    mgit.get_default_branch.assert_called_once_with()
    assert_dirtrees_eq(tmp_path, dirpath / "after")


def test_drop_pyversion(mocker: MockerFixture, tmp_path: Path) -> None:
    mgitcls, mgit = mock_git(mocker, get_default_branch="master")
    CASE_DIR = DATA_DIR / "drop_pyversion"
    tmp_path /= "tmp"  # copytree() can't copy to a dir that already exists
    copytree(CASE_DIR / "before", tmp_path)
    proj = Project.from_directory(tmp_path)
    proj.drop_pyversion()
    mgitcls.assert_called_once_with(dirpath=tmp_path)
    mgit.get_default_branch.assert_called_once_with()
    assert_dirtrees_eq(tmp_path, CASE_DIR / "after")


@pytest.mark.parametrize(
    ("envlist", "ensure_lint", "expected"),
    [
        ("lint,py311,py312", False, "lint,typing,py311,py312"),
        ("py311,py312", False, "typing,py311,py312"),
        ("lint,typing,py311", False, "lint,typing,py311"),
        ("lint", True, "lint,typing"),
        ("docs", True, "lint,typing,docs"),
        ("docs,lint", True, "docs,lint,typing"),
        ("lint,typing", True, "lint,typing"),
        ("", True, "lint,typing"),
    ],
)
def test_add_typing_env(envlist: str, ensure_lint: bool, expected: str) -> None:
    assert add_typing_env(envlist, ensure_lint=ensure_lint) == expected


@pytest.mark.parametrize(
    ("base_case", "initial_tox", "expected_tox"),
    [
        (
            "nonflat",
            None,
            (DATA_DIR / "pyrepo_init" / "nonflat-typing" / "after" / "tox.ini")
            .read_text(encoding="utf-8"),
        ),
        (
            "nonflat",
            (DATA_DIR / "pyrepo_init" / "nonflat-noreq" / "after" / "tox.ini")
            .read_text(encoding="utf-8"),
            (DATA_DIR / "pyrepo_init" / "nonflat-typing" / "after" / "tox.ini")
            .read_text(encoding="utf-8"),
        ),
        (
            "flat",
            (DATA_DIR / "pyrepo_init" / "docs" / "after" / "tox.ini")
            .read_text(encoding="utf-8"),
            """\
[tox]
envlist = lint,typing
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
    flake8-bugbear
    flake8-builtins
    flake8-unused-arguments
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src

[flake8]
doctests = True
extend-exclude = build/,dist/,test/data,venv/
max-doc-length = 100
max-line-length = 80
unused-arguments-ignore-stub-functions = True
extend-select = B901,B902,B950
ignore = A003,A005,B005,E203,E262,E266,E501,E704,U101,W503

[isort]
atomic = True
force_sort_within_sections = True
honor_noqa = True
lines_between_sections = 0
profile = black
reverse_relative = True
sort_relative_in_force_sorted_sections = True
src_paths = src

[testenv:docs]
basepython = python3
deps = -rdocs/requirements.txt
changedir = docs
commands = sphinx-build -E -W -b html . _build/html
""",
        ),
        (
            "nonflat",
            """\
[flake8]
doctests = True

[isort]
profile = black
""",
            """\
[tox]
envlist = lint,typing
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
    flake8-bugbear
    flake8-builtins
    flake8-unused-arguments
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src

[flake8]
doctests = True

[isort]
profile = black
""",
        ),
        (
            "nonflat",
            """\
[tox]
isolated_build = True
minversion = 3.3.0

[flake8]
doctests = True

[testenv:docs]
commands = sphinx-build . _build
""",
            """\
[tox]
envlist = lint,typing
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
    flake8-bugbear
    flake8-builtins
    flake8-unused-arguments
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src

[flake8]
doctests = True

[testenv:docs]
commands = sphinx-build . _build
""",
        ),
        (
            "nonflat",
            """\
[tox]
envlist = docs
isolated_build = True
minversion = 3.3.0

[flake8]
doctests = True

[testenv:docs]
commands = sphinx-build . _build
""",
            """\
[tox]
envlist = lint,typing,docs
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
    flake8-bugbear
    flake8-builtins
    flake8-unused-arguments
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src

[flake8]
doctests = True

[testenv:docs]
commands = sphinx-build . _build
""",
        ),
        (
            "nonflat",
            """\
[tox]
envlist = lint,typing
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src
""",
            """\
[tox]
envlist = lint,typing
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src
""",
        ),
        (
            "nonflat",
            "",
            """\
[tox]
envlist = lint,typing
isolated_build = True
minversion = 3.3.0

[testenv:lint]
skip_install = True
deps =
    flake8
    flake8-bugbear
    flake8-builtins
    flake8-unused-arguments
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src
""",
        ),
        (
            "nonflat",
            """\
[tox]
""",
            """\
[tox]
envlist = lint,typing

[testenv:lint]
skip_install = True
deps =
    flake8
    flake8-bugbear
    flake8-builtins
    flake8-unused-arguments
commands =
    flake8 src

[testenv:typing]
deps =
    mypy
commands =
    mypy src
""",
        ),
        (
            "nonflat",
            """\
[tox]
envlist = lint,py311
isolated_build = True
minversion = 3.3.0

[testenv]
deps =
    pytest
commands =
    pytest test

[testenv:lint]
skip_install = True
deps =
    flake8
commands =
    flake8 src test
""",
            """\
[tox]
envlist = lint,typing,py311
isolated_build = True
minversion = 3.3.0

[testenv]
deps =
    pytest
commands =
    pytest test

[testenv:lint]
skip_install = True
deps =
    flake8
commands =
    flake8 src test

[testenv:typing]
deps =
    mypy
    {[testenv]deps}
commands =
    mypy src test
""",
        ),
    ],
    ids=[
        "no-tests-no-tox",
        "no-tests-modern-tox",
        "no-tests-flat-existing-tox",
        "no-tests-legacy-flake8-only",
        "no-tests-tox-without-envlist",
        "no-tests-docs-envlist-only",
        "no-tests-already-has-typing-section",
        "no-tests-empty-tox",
        "no-tests-empty-tox-section",
        "has-tests-without-pytest",
    ],
)
def test_add_typing_tox_cases(
    base_case: str,
    initial_tox: str | None,
    expected_tox: str,
    mocker: MockerFixture,
    tmp_path: Path,
) -> None:
    mock_git(mocker, get_default_branch="master")
    tmp_path /= "tmp"
    copytree(DATA_DIR / "add_typing" / base_case / "before", tmp_path)
    if initial_tox is not None:
        (tmp_path / "tox.ini").write_text(initial_tox, encoding="utf-8")
    proj = Project.from_directory(tmp_path)
    proj.add_typing()
    assert (tmp_path / "tox.ini").read_text(encoding="utf-8") == expected_tox


def test_add_typing_has_tests_missing_envlist(
    mocker: MockerFixture, tmp_path: Path
) -> None:
    mock_git(mocker, get_default_branch="master")
    tmp_path /= "tmp"
    copytree(DATA_DIR / "add_typing" / "nonflat" / "before", tmp_path)
    (tmp_path / "tox.ini").write_text(
        """\
[tox]
isolated_build = True

[testenv]
deps = pytest
commands = pytest test
""",
        encoding="utf-8",
    )
    proj = Project.from_directory(tmp_path)
    with pytest.raises(
        RuntimeError, match=r"Could not find \[tox\]envlist in tox\.ini"
    ):
        proj.add_typing()
