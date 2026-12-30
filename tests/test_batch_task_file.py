"""A `task_file` of a briefs file stays in the folder of that file (issue #110): its text goes to
the model server and into the report, and the briefs may come from someone else."""
from __future__ import annotations

import os

import pytest

from dirtywork import batch_plan

from .test_batch_plan import _args, repo                          # noqa: F401  (a fixture)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")

SECRET = "the text of a private key"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """The folder of the briefs file, with a secret outside it and in the user's home."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    (tmp_path / "home" / "x").write_text(SECRET)
    (tmp_path / "x").write_text(SECRET)
    made = tmp_path / "briefs"
    (made / "sub").mkdir(parents=True)
    (made / "sub" / "t.md").write_text("in a subfolder")
    (made / "out.md").symlink_to(tmp_path / "x")
    (made / "in.md").symlink_to(made / "sub" / "t.md")
    (made / "up").symlink_to(tmp_path)
    return made


def _plan(tmp_path, repo, folder, task_file):
    return batch_plan.prepare(_args(tmp_path, repo, [{"task_file": task_file}], folder=folder))


@pytest.mark.parametrize("path", ["../x", "{outside}", "~/x", "out.md", "up/x", "up/no-such"])
def test_a_task_file_outside_is_refused(tmp_path, repo, folder, path):     # noqa: F811
    path = path.format(outside=tmp_path / "x")
    with pytest.raises(batch_plan.Refused) as e:
        _plan(tmp_path, repo, folder, path)
    assert str(e.value) == (
        f"brief 1: task file '{path}' is outside the folder of the briefs file")


@pytest.mark.parametrize("path", [".env", ".ssh/key", "shown.md", "sub/../.env"])
def test_a_hidden_task_file_is_refused(tmp_path, repo, folder, path):     # noqa: F811
    (folder / ".ssh").mkdir()
    for name in (".env", ".ssh/key"):
        (folder / name).write_text(SECRET)
    (folder / "shown.md").symlink_to(folder / ".env")
    with pytest.raises(batch_plan.Refused) as e:
        _plan(tmp_path, repo, folder, path)
    assert str(e.value) == (
        f"brief 1: task file '{path}' is hidden: a part of its path starts with a dot")


@pytest.mark.parametrize("path", ["sub/t.md", "in.md", "{folder}/sub/t.md"])
def test_a_task_file_inside_is_read(tmp_path, repo, folder, path):     # noqa: F811
    plan = _plan(tmp_path, repo, folder, path.format(folder=folder))
    assert [job.task for job in plan.jobs] == ["in a subfolder"]


def test_the_folder_of_the_briefs_may_be_reached_through_a_link(tmp_path, repo, folder):     # noqa: F811
    (tmp_path / "link").symlink_to(folder)
    plan = _plan(tmp_path, repo, tmp_path / "link", "sub/t.md")
    assert [job.task for job in plan.jobs] == ["in a subfolder"]


def test_the_folder_itself_may_be_hidden(tmp_path, repo, folder):     # noqa: F811
    folder.rename(tmp_path / ".briefs")
    plan = _plan(tmp_path, repo, tmp_path / ".briefs", "sub/t.md")
    assert [job.task for job in plan.jobs] == ["in a subfolder"]
