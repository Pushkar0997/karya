"""Unit tests for karya AST analyzer, blueprints, and Harbor emitter."""

from pathlib import Path
from karya.blueprints import get_click_blueprints


def test_five_distinct_blueprints():
    bps = get_click_blueprints()
    assert len(bps) == 5
    ids = {b.task_id for b in bps}
    subsystems = {b.subsystem for b in bps}
    assert len(ids) == 5
    assert len(subsystems) == 5
    for b in bps:
        assert len(b.fail_to_pass) >= 2
        assert len(b.pass_to_pass) >= 2
        assert len(b.mutant_ops) >= 1
        assert "solve.sh" not in b.instruction_md
