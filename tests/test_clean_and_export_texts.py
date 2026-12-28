"""Issue #237 and issue #238, stack review: the status after an export of a killed run, the text that
says what --force does, the stash folders `runs clean` takes, and the two ways on for a first run."""
from __future__ import annotations

from dirtywork.resume import finish_by_hand_note, occupied_ways_on
from dirtywork.sandbox import docker_args


def in_use(slug="slug1"):
    return (f"If docker says that the volume is in use, first remove the leftover container with "
            f"'docker rm -f dw-{slug}-export'")


def test_the_in_use_advice_names_the_export_container(tmp_path):
    assert docker_args.export_container_name("slug1") == "dw-slug1-export"
    assert in_use() in finish_by_hand_note(tmp_path, "slug1", "dw-slug1-work")
    assert in_use() not in finish_by_hand_note(tmp_path, "slug1", None)
    assert occupied_ways_on("slug1", "dw-slug1-work").endswith(in_use())
