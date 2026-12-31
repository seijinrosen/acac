from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pytest_mock import MockerFixture

from acac import cli, config, create, judge


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture):
    monkeypatch.chdir(tmp_path)
    config.init()
    task = Path("task")
    task.mkdir()
    create.dump_samples(["a", "b", "c"], task / "in")
    create.dump_samples(["ok", "ok", "ok"], task / "out")
    (task / "main.py").touch()
    mocker.patch.object(judge, "run_with_log")
    mocker.patch.object(judge.pyperclip, "copy")
    mocker.patch.object(judge, "copy2clip_with_log")
    execute = mocker.patch.object(judge, "subprocess").run
    execute.return_value.stdout = "ok"
    execute.return_value.stderr = ""
    return execute


@pytest.mark.parametrize(
    "option, expected",
    [("-t=2", ["b"]), ("--case=03,1,3", ["c", "a"]), ("case=1", ["a"])],
)
def test_selected_cases(option: str, expected: list[str], run: MagicMock, capsys):
    cli.main(["task", "-j", option])
    assert [call.kwargs["input"].strip() for call in run.call_args_list] == expected
    assert "All Completed" not in capsys.readouterr().out
    judge.pyperclip.copy.assert_not_called()
    judge.copy2clip_with_log.assert_not_called()


def test_judge_all(run: MagicMock, capsys):
    cli.main(["task", "-j"])
    assert run.call_count == 3
    assert "All Completed" in capsys.readouterr().out
    judge.pyperclip.copy.assert_called_once()


def test_missing_output(run: MagicMock):
    Path("task/out/02.txt").unlink()
    with pytest.raises(SystemExit, match="02.txt"):
        cli.main(["task", "--judge", "--case=1,2"])
    judge.run_with_log.assert_not_called()
    run.assert_not_called()


@pytest.mark.parametrize(
    "option",
    ["-t=0", "--case", "case=", "-t=-1", "-t=1,,3", "-t=x", "-t=" + "8" * 300],
)
def test_invalid_case(option: str, run: MagicMock):
    with pytest.raises(SystemExit):
        cli.main(["task", "-j", option])
    judge.run_with_log.assert_not_called()
    run.assert_not_called()


def test_case_requires_judge(run: MagicMock, mocker: MockerFixture):
    create_main = mocker.patch.object(create, "main")
    with pytest.raises(SystemExit):
        cli.main(["task", "-t=1"])
    create_main.assert_not_called()
