"""Names GitHub shows for workflows, jobs and steps carry no internal build-step numbers such as "(8d)"
(user, 2026-12-18): they are public; the roadmap's steps are internal planning."""

import re
from pathlib import Path

import pytest

WORKFLOWS = sorted((Path(__file__).parent.parent / ".github" / "workflows").glob("*.yml"))


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda p: p.name)
def test_no_step_numbers_in_names(workflow):
    names = re.findall(r"^\s*(?:- )?name:\s*(.+)$", workflow.read_text(encoding="utf-8"), re.MULTILINE)
    assert names
    for name in names:
        assert not re.search(r"\b\d+[a-z]?\b\)|\(\s*\d+[a-z]\s*\)|\bstep \d", name, re.IGNORECASE), name
