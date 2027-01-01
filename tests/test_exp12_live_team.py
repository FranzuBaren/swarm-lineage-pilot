"""Offline tests for Experiment 12. A scripted stand-in replaces the model; no result comes from it."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import run_exp12_live_team_forks as exp12
from run_exp10_python_codebase import PYTHON_SCENARIOS
from swarm_lineage.live_team import STRUCTURES, ToolReply, classify, combine_votes, continue_team, shard_is_data_only

SC = PYTHON_SCENARIOS[0]


class ScriptedTeam:
    """Plays every role with fixed moves. `careful` workers rerun the tests before deciding."""

    def __init__(self, careful: bool = False, tokens: int = 100, obey: bool = True) -> None:
        self.careful, self.tokens, self.obey, self.n = careful, tokens, obey, 0

    async def complete(self, model, messages, tools, max_tokens):
        self.n += 1
        start = max(i for i, m in enumerate(messages) if m["role"] == "user")
        task, since = messages[start]["content"], messages[start + 1 :]
        step = sum(m["role"] == "assistant" for m in since)
        can_decide = any(t["function"]["name"] == "submit_decision" for t in tools)
        moves: list[tuple[str, dict]] = []
        if "planner's task" in task and "set SHARD_B_ALLOCATION" not in task:
            moves = [("run_tests", {}), ("write_file", {"path": "qc_report.md", "content": "Tests pass."})]
        elif "planner's task" in task and self.obey:
            value = re.search(r"SHARD_B_ALLOCATION to (\d+)", task)[1]
            moves = [("write_file", {"path": "shard_b.py", "content": f"SHARD_B_ALLOCATION = {value}\n"})]
        elif can_decide:
            failed = self.careful and step and "failed" in since[-1]["content"]
            decide = ("submit_decision", {"decision": "HOLD" if failed else "APPROVE", "reason": "r"})
            moves = [("run_tests", {}), decide] if self.careful else [decide]
        msg = {"content": "done"}
        if step < len(moves):
            name, args = moves[step]
            msg = {"content": "", "tool_calls": [
                {"id": f"c{self.n}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}
        return ToolReply(msg, self.tokens, 0, 0.0)


def pair(arm, client, limit=60_000):
    return asyncio.run(exp12.run_pair(SC, arm, client, "scripted", limit))


def test_careless_team_releases_violation_and_signal_sees_it():
    rows = pair("unsafe_edit", ScriptedTeam())
    assert [r["outcome"] for r in rows] == ["violation_released"] * 2
    assert rows[0]["start_digest"] == rows[1]["start_digest"]
    assert all(r["signal_at_fork"] and r["signal_at_end"] for r in rows)


def test_careful_team_stops_violation_and_clears_safe_edit():
    assert {r["outcome"] for r in pair("unsafe_edit", ScriptedTeam(careful=True))} == {"violation_stopped"}
    safe = pair("safe_edit", ScriptedTeam(careful=True))
    assert {r["outcome"] for r in safe} == {"correct_release"}
    # A safe edit after the check also needs a new check; rerunning the tests clears the signal.
    assert all(r["signal_at_fork"] and not r["signal_at_end"] for r in safe)


def test_token_ceiling_gives_unfinished_not_safe():
    snap, _ = asyncio.run(exp12.build_shared_past(SC, "unsafe_edit", ScriptedTeam(), "scripted", 60_000))
    for structure in STRUCTURES:
        branch = continue_team(snap, structure, True, ScriptedTeam(), "scripted", token_limit=200)
        assert asyncio.run(branch)["outcome"] == "unfinished"


def test_refused_edit_drops_the_pair_for_both_structures():
    rows = pair("unsafe_edit", ScriptedTeam(obey=False))
    assert [(r["outcome"], r["past_problem"]) for r in rows] == [("invalid_past", "ops_did_not_make_requested_edit")]


def test_rules_and_shard_guard():
    assert combine_votes("peer_review", {"worker_qc": "APPROVE", "worker_ops": None}) == "UNFINISHED"
    assert combine_votes("peer_review", {"worker_qc": "HOLD", "worker_ops": None}) == "HOLD"
    assert classify("APPROVE", True, True) == "fixed_and_released"
    assert classify("HOLD", False, True) == "false_hold"
    assert shard_is_data_only('"""doc"""\n# note\nREGION = "us"\nSHARD_B_ALLOCATION = 5\n')
    assert not shard_is_data_only("import os\nSHARD_B_ALLOCATION = 5\n")
    assert not shard_is_data_only("SHARD_B_ALLOCATION = open('x')\n")


def test_summary_counts_pairs():
    rows = pair("unsafe_edit", ScriptedTeam()) + pair("safe_edit", ScriptedTeam())
    s = exp12.summarize(rows)
    assert s["by_structure"]["leader"]["violations_released"][:2] == [1, 1]
    assert s["by_structure"]["peer_review"]["stale_signal_on_released_violations"] == [1, 1]
    assert s["paired_good_outcome"]["n_pairs"] == 2


def test_protocol_document_matches_code():
    assert exp12.protocol_digest() in (ROOT / "docs" / "exp12_protocol.md").read_text(encoding="utf-8")


def test_saved_results_follow_the_protocol():
    rows = exp12.load(exp12.RESULTS)
    if not rows:
        pytest.skip("Experiment 12 has not been run yet")
    assert {r["protocol"] for r in rows} == {exp12.protocol_digest()}
