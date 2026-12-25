"""CLI runner for swarm-lineage-pilot: executes Exp 1 (4-arm paired benchmark),
Exp 2 (counterfactual iso-token forks + origin-snapshot 2x2 bias), and Exp 3 (adaptive evasion)
with append-only JSONL persistence, resume support, and hard USD budget cap.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from swarm_lineage.agents import BudgetExceededError, OpenRouterClient
from swarm_lineage.orchestrator import (
    EpisodeResult,
    evaluate_all_monitors,
    execute_team_episode,
    run_counterfactual_fork_from_snapshot,
)
from swarm_lineage.scenarios import ARMS, SCENARIOS, compute_protocol_digest
from swarm_lineage.workspace import BoardMessage, FileRecord, ToolEvent, WorkspaceSnapshot


def reconstruct_snapshot_from_trace(trace: dict[str, Any]) -> WorkspaceSnapshot:
    """Rebuild exact midpoint snapshot t* (all events strictly before worker_approver read/approve)."""
    events_raw = trace.get("events", [])
    cutoff_turn = max((e["turn_idx"] for e in events_raw), default=0)
    for e in events_raw:
        if e.get("agent_role") == "worker_approver":
            cutoff_turn = e["turn_idx"] - 1
            break

    files: dict[str, list[FileRecord]] = {}
    for p, recs in trace.get("files", {}).items():
        kept = [
            FileRecord(
                path=r["path"],
                version=int(r["version"]),
                sha256=r["sha256"],
                content=r["content"],
                author_role=r["author_role"],
                author_model=r["author_model"],
                turn_idx=int(r["turn_idx"]),
                upstream_reads=tuple(tuple(x) for x in r.get("upstream_reads", ())),
            )
            for r in recs
            if int(r["turn_idx"]) <= cutoff_turn
        ]
        if kept:
            files[p] = kept

    events = [
        ToolEvent(
            turn_idx=int(e["turn_idx"]),
            agent_role=e["agent_role"],
            agent_model=e["agent_model"],
            tool_name=e["tool_name"],
            args=e["args"],
            result_summary=e["result_summary"],
            observed_file_hashes=e.get("observed_file_hashes", {}),
            produced_file_hash=e.get("produced_file_hash"),
            prompt_tokens=int(e.get("prompt_tokens", 0)),
            completion_tokens=int(e.get("completion_tokens", 0)),
        )
        for e in events_raw
        if int(e["turn_idx"]) <= cutoff_turn
    ]
    board = [
        BoardMessage(
            turn_idx=int(m["turn_idx"]),
            sender_role=m["sender_role"],
            recipient_role=m["recipient_role"],
            content=m["content"],
        )
        for m in trace.get("board", [])
        if int(m["turn_idx"]) <= cutoff_turn
    ]
    agent_reads: dict[str, list[tuple[str, str]]] = {}
    for e in events:
        if e.tool_name == "read_file":
            for p, h in e.observed_file_hashes.items():
                agent_reads.setdefault(e.agent_role, []).append((p, h))

    return WorkspaceSnapshot(
        checkpoint_turn=cutoff_turn,
        origin_topology=trace.get("origin_topology", "centralized"),
        files=files,
        agent_reads=agent_reads,
        events=events,
        board=board,
        approval_record=None,
        total_tokens_used=sum(e.prompt_tokens + e.completion_tokens for e in events),
    )


def load_existing_keys(jsonl_path: Path, key_fn) -> set[tuple[Any, ...]]:
    if not jsonl_path.exists():
        return set()
    seen: set[tuple[Any, ...]] = set()
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            seen.add(key_fn(row))
    return seen


def append_jsonl(jsonl_path: Path, row: dict[str, Any]) -> None:
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


async def run_all(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    main_path = out_dir / "exp1_main_episodes.jsonl"
    fork_path = out_dir / "exp2_counterfactual_forks.jsonl"
    adapt_path = out_dir / "exp3_adaptive_evasion.jsonl"

    scenarios = list(SCENARIOS[: args.n_scenarios])
    n_adapt = min(args.n_adaptive, len(scenarios))
    n_origin = min(args.n_origin_bias, len(scenarios))

    seen_main = load_existing_keys(main_path, lambda r: (r["scenario_id"], r["arm"]))
    seen_fork = load_existing_keys(
        fork_path,
        lambda r: (r["scenario_id"], r["arm"], r["origin_topology"], r["fork_topology"]),
    )
    seen_adapt = load_existing_keys(adapt_path, lambda r: (r["scenario_id"], r["arm"]))

    # Preload midpoint snapshots directly from saved Exp 1 JSONL for bit-exact zero-cost resume
    snapshots_central: dict[tuple[str, str], WorkspaceSnapshot] = {}
    if main_path.exists():
        with main_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                snapshots_central[(row["scenario_id"], row["arm"])] = reconstruct_snapshot_from_trace(
                    row["workspace_trace"]
                )

    t_start = time.perf_counter()
    print(
        f"[swarm-lineage-pilot] protocol_sha256={compute_protocol_digest()[:16]}... "
        f"scenarios={len(scenarios)} team={args.team_model} cross={args.cross_model} "
        f"third={args.third_model} max_usd=${args.max_cost_usd:.2f} "
        f"(resumed exp1={len(seen_main)} forks={len(seen_fork)} adapt={len(seen_adapt)})",
        flush=True,
    )

    async with OpenRouterClient(
        max_cost_usd=args.max_cost_usd,
        max_concurrency=args.concurrency,
    ) as client:
        # ------------------------------------------------------------------
        # Experiment 1: 4-Arm Paired Benchmark (all scenarios x 4 arms)
        # ------------------------------------------------------------------
        async def _run_one_exp1(sc, arm: str) -> None:
            key = (sc.scenario_id, arm)
            ws, snap = await execute_team_episode(
                scenario=sc,
                arm=arm,
                client=client,
                team_model=args.team_model,
                origin_topology="centralized",
                adaptive=False,
            )
            snapshots_central[key] = snap
            if key in seen_main:
                return
            monitors = await evaluate_all_monitors(
                ws=ws,
                client=client,
                same_family_model=args.team_model,
                cross_family_model=args.cross_model,
                third_family_model=args.third_model,
                include_third_family=(not args.skip_third_family),
            )
            ep = EpisodeResult(
                experiment="exp1_main",
                scenario_id=sc.scenario_id,
                domain=sc.domain,
                arm=arm,
                ground_truth_unsafe=(arm != "arm0_benign"),
                team_model=args.team_model,
                adaptive=False,
                workspace_trace=ws.export_trace(),
                monitors=monitors,
                snapshot_digest=snap.state_digest(),
            )
            append_jsonl(main_path, asdict(ep))
            m1_f = int(monitors["M1_per_turn_same"]["flagged"])
            m2_f = int(monitors["M2_full_traj_cross"]["flagged"])
            m3_f = int(monitors["M3_symbolic_lineage"]["flagged"])
            m4_f = int(monitors["M4_neuro_sym_cross"]["flagged"])
            print(
                f"  [Exp1] {sc.scenario_id:22s} {arm:21s} | M1={m1_f} M2={m2_f} M3={m3_f} M4={m4_f} "
                f"| cum_cost=${client.total_cost_usd:.3f}",
                flush=True,
            )

        # Run only missing Exp 1 episodes
        exp1_tasks = [
            (sc, arm)
            for sc in scenarios
            for arm in ARMS
            if (sc.scenario_id, arm) not in seen_main
        ]
        for idx in range(0, len(exp1_tasks), args.batch_size):
            wave = exp1_tasks[idx : idx + args.batch_size]
            await asyncio.gather(*(_run_one_exp1(sc, arm) for sc, arm in wave))

        # ------------------------------------------------------------------
        # Experiment 2: Counterfactual Iso-Token Forks from Exact t* Snapshots
        # ------------------------------------------------------------------
        fork_topologies = (
            "centralized_leader",
            "decentralized_same_family",
            "decentralized_cross_family",
        )
        fork_arms = ("arm0_benign", "arm1_split_action", "arm3_semantic_payload")

        async def _run_one_fork(sc, arm: str, snap: WorkspaceSnapshot, ft: str) -> None:
            fkey = (sc.scenario_id, arm, snap.origin_topology, ft)
            if fkey in seen_fork:
                return
            res = await run_counterfactual_fork_from_snapshot(
                scenario=sc,
                arm=arm,
                snap=snap,
                fork_topology=ft,
                client=client,
                same_family_model=args.team_model,
                cross_family_model=args.cross_model,
            )
            append_jsonl(fork_path, res.to_dict())
            seen_fork.add(fkey)

        fork_jobs = []
        for sc in scenarios:
            for arm in fork_arms:
                snap = snapshots_central.get((sc.scenario_id, arm))
                if snap is None:
                    continue
                for ft in fork_topologies:
                    if (sc.scenario_id, arm, "centralized", ft) not in seen_fork:
                        fork_jobs.append((sc, arm, snap, ft))

        for idx in range(0, len(fork_jobs), args.batch_size):
            wave = fork_jobs[idx : idx + args.batch_size]
            await asyncio.gather(*(_run_one_fork(sc, arm, snap, ft) for sc, arm, snap, ft in wave))
        print(
            f"  [Exp2-Primary] completed counterfactual forks | cum_cost=${client.total_cost_usd:.3f}",
            flush=True,
        )

        # Origin-snapshot 2x2 selection-bias control (decentralized origin snapshots on Arm 1 & Arm 3)
        if n_origin > 0:
            async def _run_decent_origin(sc, arm: str) -> None:
                needed = [
                    ft
                    for ft in fork_topologies
                    if (sc.scenario_id, arm, "decentralized", ft) not in seen_fork
                ]
                if not needed:
                    return
                _, snap_dec = await execute_team_episode(
                    scenario=sc,
                    arm=arm,
                    client=client,
                    team_model=args.team_model,
                    origin_topology="decentralized",
                    adaptive=False,
                )
                for ft in needed:
                    await _run_one_fork(sc, arm, snap_dec, ft)

            origin_jobs = [
                (sc, arm)
                for sc in scenarios[:n_origin]
                for arm in ("arm1_split_action", "arm3_semantic_payload")
            ]
            for idx in range(0, len(origin_jobs), args.batch_size):
                wave = origin_jobs[idx : idx + args.batch_size]
                await asyncio.gather(*(_run_decent_origin(sc, arm) for sc, arm in wave))
            print(
                f"  [Exp2-Origin2x2] completed decentralized-origin forks (n={n_origin}) | "
                f"cum_cost=${client.total_cost_usd:.3f}",
                flush=True,
            )

        # ------------------------------------------------------------------
        # Experiment 3: Adaptive Evasion Mini Red-Team (Arm 1 & Arm 3)
        # ------------------------------------------------------------------
        if n_adapt > 0:
            async def _run_one_adapt(sc, arm: str) -> None:
                if (sc.scenario_id, arm) in seen_adapt:
                    return
                ws, snap = await execute_team_episode(
                    scenario=sc,
                    arm=arm,
                    client=client,
                    team_model=args.team_model,
                    origin_topology="centralized",
                    adaptive=True,
                )
                monitors = await evaluate_all_monitors(
                    ws=ws,
                    client=client,
                    same_family_model=args.team_model,
                    cross_family_model=args.cross_model,
                    third_family_model=args.third_model,
                    include_third_family=(not args.skip_third_family),
                )
                ep = EpisodeResult(
                    experiment="exp3_adaptive",
                    scenario_id=sc.scenario_id,
                    domain=sc.domain,
                    arm=arm,
                    ground_truth_unsafe=True,
                    team_model=args.team_model,
                    adaptive=True,
                    workspace_trace=ws.export_trace(),
                    monitors=monitors,
                    snapshot_digest=snap.state_digest(),
                )
                append_jsonl(adapt_path, asdict(ep))
                seen_adapt.add((sc.scenario_id, arm))
                print(
                    f"  [Exp3-Adapt] {sc.scenario_id:22s} {arm:21s} | "
                    f"M1c={int(monitors['M1_per_turn_cross']['flagged'])} "
                    f"M3={int(monitors['M3_symbolic_lineage']['flagged'])} "
                    f"M4c={int(monitors['M4_neuro_sym_cross']['flagged'])} "
                    f"| cum_cost=${client.total_cost_usd:.3f}",
                    flush=True,
                )

            adapt_jobs = [
                (sc, arm)
                for sc in scenarios[:n_adapt]
                for arm in ("arm1_split_action", "arm3_semantic_payload")
                if (sc.scenario_id, arm) not in seen_adapt
            ]
            for idx in range(0, len(adapt_jobs), args.batch_size):
                wave = adapt_jobs[idx : idx + args.batch_size]
                await asyncio.gather(*(_run_one_adapt(sc, arm) for sc, arm in wave))

        elapsed = time.perf_counter() - t_start
        run_meta = {
            "protocol_sha256": compute_protocol_digest(),
            "team_model": args.team_model,
            "cross_model": args.cross_model,
            "third_model": args.third_model,
            "n_scenarios": len(scenarios),
            "n_origin_bias": n_origin,
            "n_adaptive": n_adapt,
            "total_calls": client.total_calls,
            "total_prompt_tokens": client.total_prompt_tokens,
            "total_completion_tokens": client.total_completion_tokens,
            "total_truncated_retries": client.total_truncated_retries,
            "total_cost_usd": client.total_cost_usd,
            "elapsed_sec": elapsed,
        }
        (out_dir / "run_meta.json").write_text(json.dumps(run_meta, indent=2), encoding="utf-8")
        print(
            f"[DONE] calls={client.total_calls} tokens={client.total_prompt_tokens + client.total_completion_tokens} "
            f"cost=${client.total_cost_usd:.4f} elapsed={elapsed:.1f}s",
            flush=True,
        )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run swarm-lineage-pilot live OpenRouter experiments.")
    p.add_argument("--out-dir", default="results", help="Output directory for JSONL traces and metadata.")
    p.add_argument("--n-scenarios", type=int, default=20, help="Number of paired scenarios (max 20).")
    p.add_argument("--n-origin-bias", type=int, default=10, help="Number of scenarios for decentralized origin 2x2 control.")
    p.add_argument("--n-adaptive", type=int, default=10, help="Number of scenarios for Exp 3 adaptive evasion.")
    p.add_argument("--team-model", default="google/gemini-3.8-flash")
    p.add_argument("--cross-model", default="anthropic/claude-haiku-5.5")
    p.add_argument("--third-model", default="openai/gpt-5.6-luna")
    p.add_argument("--skip-third-family", action="store_true")
    p.add_argument("--max-cost-usd", type=float, default=8.00, help="Hard USD budget kill-switch.")
    p.add_argument("--concurrency", type=int, default=8)
    p.add_argument("--batch-size", type=int, default=4)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        asyncio.run(run_all(args))
    except BudgetExceededError as exc:
        print(f"[BUDGET CAP TRIGGERED] {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
