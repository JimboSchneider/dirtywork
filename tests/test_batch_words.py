"""`message` and `error` of a report from real runs, and a default of the command (issue #110)."""
from __future__ import annotations

import argparse
import os

import pytest

import dirtywork.__main__ as m

from .batch_helpers import LOOP, batch      # noqa: F401  (a fixture)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def test_a_stuck_run_keeps_the_words_of_the_worker(batch):     # noqa: F811
    code, report, err = batch.run([LOOP + "false"])
    run = report["runs"][0]
    assert (code, run["status"], run["message"]) == (1, "stuck", "I try again"), err
    assert run["error"] == "the same failing command ran 4 times in a row"


def test_four_runs_work_at_a_time_unless_jobs_says_otherwise():
    parser = argparse.ArgumentParser()
    m._add_batch_command(parser)
    assert parser.parse_args(["briefs.json", "--repo", "."]).jobs == 4
