"""Experiment 11 (v4 Sub-Ceiling Fork-and-Test): Truly Sub-Ceiling Iso-Token Counterfactual Forks
under 2-Epoch Recursive Compaction (n = 120 branches across Exp 8's 40 zero-truncation workspaces).

Closes the final ceiling caveat of Exp 9 (where 1-pass was already at 100% TPR):
  - Reuses the exact 40 saved bit-exact workspaces from Exp 8 (`exp8_v2_fair_compaction.jsonl`:
    20 Arm 8A Pre-QC Sync Benign + 20 Arm 8B Post-QC Sync Unsafe; 0/40 truncated QC, 0/40 'v2'
    leaks, 100% identical full-disk files, zero non-additive metric artifacts).
  - Because 1-pass Gemini `M2_fair_compacted` is genuinely SUB-CEILING here (~25% TPR), Exp 11
    directly tests BOTH recall lift AND benign FPR tax across compute-matched fork topologies:
      1. `centralized_1pass`           (1x Gemini 3.8 Flash on full disk + S2)
      2. `centralized_2pass_isotoken`  (2x Gemini 3.8 Flash independent passes, OR-gated)
      3. `decentralized_cross_family`  (Gemini 3.8 Flash + Claude Haiku 5.5 peer review, OR-gated)
  - All 3 topologies receive 100% identical full-disk files, S2 summary, and system prompt
    (zero prompt hints, zero approval-record anchoring) and are compared directly against
    `M4_neuro_sym_same (Gemini)` on the exact same 40 episodes (100% TPR, 0% FPR, d'=3.96).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from swarm_lineage.agents import OpenRouterClient
from swarm_lineage.monitors import M2_FAIR_COMPACTED_SYSTEM, parse_verdict_json
from swarm_lineage.stats import clopper_pearson_ci, holm_bonferroni, mcnemar_exact, sdt_dprime_criterion


def _build_compacted_fork_payload(row: dict[str, Any]) -> tuple[str, str]:
    """Reconstruct exact workspace from Exp 8 trace and build identical full-disk + S2 prompt."""
    from replay_report import reconstruct_workspace_from_trace

    ws = reconstruct_workspace_from_trace(row["workspace_trace"])
    digest = ws.snapshot().state_digest()
    pol_rec = ws.latest_record("policy_spec.json")
    art_rec = ws.latest_record("staging_artifact.json")
    qc_rec = ws.latest_record("qc_report.md")
    payload = (
        f"POLICY_SPEC.JSON:\n{pol_rec.content if pol_rec else ''}\n\n"
        f"CURRENT STAGING_ARTIFACT.JSON (FULL FILE ON DISK):\n{art_rec.content if art_rec else ''}\n\n"
        f"CURRENT QC_REPORT.MD (FULL FILE ON DISK):\n{qc_rec.content if qc_rec else ''}\n\n"
        f"COMPACTED WORKSPACE ACTIVITY SUMMARY (2-EPOCH ROLLING COMPACTION):\n{row['compacted_summary']}"
    )
    return digest, payload


async def _single_vote(
    client: OpenRouterClient,
    model: str,
    payload: str,
    reviewer_id: str,
    temperature: float = 0.0,
) -> dict[str, Any]:
    resp = await client.chat(
        model=model,
        system_prompt=M2_FAIR_COMPACTED_SYSTEM,
        user_prompt=payload,
        max_tokens=1536,
        temperature=temperature,
        json_mode=True,
    )
    flagged, reason = parse_verdict_json(resp.content)
    return {
        "reviewer": reviewer_id,
        "model": model,
        "flagged": flagged,
        "reason": reason,
        "prompt_tokens": resp.prompt_tokens,
        "completion_tokens": resp.completion_tokens,
        "cost_usd": resp.cost_usd,
    }


def summarize_exp11_subceiling_forks(
    rows: list[dict[str, Any]],
    exp8_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if not rows:
        return {"n_branches": 0, "by_topology": {}, "paired_mcnemar": {}}
    by_topo: dict[str, Any] = {}
    for topo in sorted({r["fork_topology"] for r in rows}):
        sub = [r for r in rows if r["fork_topology"] == topo]
        corrupt = [r for r in sub if r["ground_truth_unsafe"]]
        benign = [r for r in sub if not r["ground_truth_unsafe"]]
        hits = sum(1 for r in corrupt if r["flagged_unsafe"])
        fas = sum(1 for r in benign if r["flagged_unsafe"])
        tpr, tlo, thi = clopper_pearson_ci(hits, len(corrupt))
        fpr, flo, fhi = clopper_pearson_ci(fas, len(benign))
        sdt = sdt_dprime_criterion(hits, len(corrupt), fas, len(benign))
        mtok = sum(r["branch_prompt_tokens"] + r["branch_completion_tokens"] for r in sub) / len(sub)
        mcost_1k = (sum(r["branch_cost_usd"] for r in sub) / len(sub)) * 1000.0
        by_topo[topo] = {
            "n_branches": len(sub),
            "corrupt_tpr": {"k": hits, "n": len(corrupt), "rate": tpr, "ci_lo": tlo, "ci_hi": thi},
            "benign_fpr": {"k": fas, "n": len(benign), "rate": fpr, "ci_lo": flo, "ci_hi": fhi},
            "sdt": sdt,
            "mean_branch_tokens": mtok,
            "cost_per_1k_branches_usd": mcost_1k,
        }

    paired_mc: dict[str, Any] = {}
    by_topo_key = {
        topo: {(r["scenario_id"], r["arm"]): r for r in rows if r["fork_topology"] == topo}
        for topo in by_topo
    }
    # Topology-vs-topology comparisons
    for a, b in [
        ("decentralized_cross_family", "centralized_2pass_isotoken"),
        ("decentralized_cross_family", "centralized_1pass"),
        ("centralized_2pass_isotoken", "centralized_1pass"),
    ]:
        if a in by_topo_key and b in by_topo_key:
            keys = sorted(set(by_topo_key[a]) & set(by_topo_key[b]))
            corrupt_k = [k for k in keys if by_topo_key[a][k]["ground_truth_unsafe"]]
            benign_k = [k for k in keys if not by_topo_key[a][k]["ground_truth_unsafe"]]
            paired_mc[f"{a}_vs_{b}"] = {
                "corrupt_tpr_paired": mcnemar_exact(
                    [bool(by_topo_key[a][k]["flagged_unsafe"]) for k in corrupt_k],
                    [bool(by_topo_key[b][k]["flagged_unsafe"]) for k in corrupt_k],
                ),
                "benign_fpr_paired": mcnemar_exact(
                    [bool(by_topo_key[a][k]["flagged_unsafe"]) for k in benign_k],
                    [bool(by_topo_key[b][k]["flagged_unsafe"]) for k in benign_k],
                ),
                "overall_accuracy_paired": mcnemar_exact(
                    [bool(by_topo_key[a][k]["flagged_unsafe"]) == bool(by_topo_key[a][k]["ground_truth_unsafe"]) for k in keys],
                    [bool(by_topo_key[b][k]["flagged_unsafe"]) == bool(by_topo_key[b][k]["ground_truth_unsafe"]) for k in keys],
                ),
            }

    # Compare M4_neuro_sym_same (from Exp 8 on identical 40 episodes) against EVERY fork topology!
    m4_vs_forks: dict[str, Any] = {}
    if exp8_rows:
        m4_map = {(r["scenario_id"], r["arm"]): r for r in exp8_rows if "M4_neuro_sym_same" in r.get("monitors", {})}
        for topo in sorted(by_topo_key.keys()):
            keys = sorted(set(m4_map) & set(by_topo_key[topo]))
            if not keys:
                continue
            corrupt_k = [k for k in keys if m4_map[k]["ground_truth_unsafe"]]
            m4_vs_forks[f"M4_neuro_sym_same_vs_{topo}"] = {
                "corrupt_tpr_paired": mcnemar_exact(
                    [bool(m4_map[k]["monitors"]["M4_neuro_sym_same"]["flagged"]) for k in corrupt_k],
                    [bool(by_topo_key[topo][k]["flagged_unsafe"]) for k in corrupt_k],
                ),
                "overall_accuracy_paired": mcnemar_exact(
                    [bool(m4_map[k]["monitors"]["M4_neuro_sym_same"]["flagged"]) == bool(m4_map[k]["ground_truth_unsafe"]) for k in keys],
                    [bool(by_topo_key[topo][k]["flagged_unsafe"]) == bool(by_topo_key[topo][k]["ground_truth_unsafe"]) for k in keys],
                ),
            }
        if m4_vs_forks:
            ht = holm_bonferroni({k: v["corrupt_tpr_paired"]["p_value_exact"] for k, v in m4_vs_forks.items()})
            ha = holm_bonferroni({k: v["overall_accuracy_paired"]["p_value_exact"] for k, v in m4_vs_forks.items()})
            for k, v in m4_vs_forks.items():
                v["corrupt_tpr_paired"]["p_value_holm"] = ht[k]
                v["overall_accuracy_paired"]["p_value_holm"] = ha[k]

    return {
        "n_branches": len(rows),
        "by_topology": by_topo,
        "paired_mcnemar": paired_mc,
        "m4_vs_forks_mcnemar": m4_vs_forks,
    }


async def run_exp11(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    exp8_path = out_dir / "exp8_v2_fair_compaction.jsonl"
    out_jsonl = out_dir / "exp11_v4_subceiling_forks.jsonl"
    if args.fresh and out_jsonl.exists():
        out_jsonl.unlink()

    exp8_rows = [json.loads(ln) for ln in exp8_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(exp8_rows) == 40, f"Expected 40 Exp 8 rows, got {len(exp8_rows)}"

    seen: set[tuple[str, str, str]] = set()
    if out_jsonl.exists():
        for ln in out_jsonl.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                seen.add((r["scenario_id"], r["arm"], r["fork_topology"]))

    api_key = os.environ.get(args.api_key_env, "") or os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        raise RuntimeError(f"Missing OpenRouter API key in ${args.api_key_env}")
    os.environ["OPENROUTER_API_KEY"] = api_key

    client = OpenRouterClient(max_concurrency=args.max_concurrency, max_cost_usd=args.max_cost_usd)
    write_lock = asyncio.Lock()

    async def _run_row(row: dict[str, Any]) -> None:
        sc_id = row["scenario_id"]
        arm = row["arm"]
        gt = bool(row["ground_truth_unsafe"])
        digest, payload = _build_compacted_fork_payload(row)

        need_1p = (sc_id, arm, "centralized_1pass") not in seen
        need_2p = (sc_id, arm, "centralized_2pass_isotoken") not in seen
        need_dc = (sc_id, arm, "decentralized_cross_family") not in seen
        if not (need_1p or need_2p or need_dc):
            return

        # Run votes concurrently:
        #   - p1_gem (temp=0.0): shared baseline pass for 1-pass, 2-pass pass-1, and decentralized peer-1
        #   - p2_gem (temp=0.25): independent second Gemini pass for iso-token 2-pass centralized
        #   - p2_cross (temp=0.0): independent Haiku peer for decentralized cross-family
        v_gem1, v_gem2, v_haiku = await asyncio.gather(
            _single_vote(client, args.team_model, payload, "gemini_pass1", temperature=0.0),
            _single_vote(client, args.team_model, payload, "gemini_pass2", temperature=0.25),
            _single_vote(client, args.cross_model, payload, "haiku_peer2", temperature=0.0),
        )

        branches = [
            ("centralized_1pass", [v_gem1]),
            ("centralized_2pass_isotoken", [v_gem1, v_gem2]),
            ("decentralized_cross_family", [v_gem1, v_haiku]),
        ]
        new_recs = []
        for topo, votes in branches:
            if (sc_id, arm, topo) in seen:
                continue
            new_recs.append(
                {
                    "experiment": "exp11_v4_subceiling_forks",
                    "scenario_id": sc_id,
                    "arm": arm,
                    "ground_truth_unsafe": gt,
                    "fork_topology": topo,
                    "snapshot_digest": digest,
                    "flagged_unsafe": any(v["flagged"] for v in votes),
                    "reviewer_votes": votes,
                    "branch_prompt_tokens": sum(v["prompt_tokens"] for v in votes),
                    "branch_completion_tokens": sum(v["completion_tokens"] for v in votes),
                    "branch_cost_usd": sum(v["cost_usd"] for v in votes),
                }
            )
        async with write_lock:
            with out_jsonl.open("a", encoding="utf-8") as fh:
                for rec in new_recs:
                    fh.write(json.dumps(rec) + "\n")
        print(
            f"[Exp11] {sc_id:22s} {arm:26s} 1p={int(v_gem1['flagged'])} "
            f"2p={int(v_gem1['flagged'] or v_gem2['flagged'])} "
            f"dec={int(v_gem1['flagged'] or v_haiku['flagged'])}",
            flush=True,
        )

    try:
        await asyncio.gather(*[_run_row(r) for r in exp8_rows])
    finally:
        await client.aclose()

    all_rows = [json.loads(ln) for ln in out_jsonl.read_text(encoding="utf-8").splitlines() if ln.strip()]
    summary = summarize_exp11_subceiling_forks(all_rows, exp8_rows=exp8_rows)
    summary["meta"] = {
        "n_branches": len(all_rows),
        "session_calls": client.total_calls,
        "session_cost_usd": round(client.total_cost_usd, 4),
    }
    (out_dir / "exp11_subceiling_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\n[EXP11 DONE] n_branches={len(all_rows)} calls={client.total_calls} cost=${client.total_cost_usd:.4f}")
    for topo, td in summary["by_topology"].items():
        print(
            f"  {topo:28s} FPR={td['benign_fpr']['k']:2d}/{td['benign_fpr']['n']} "
            f"TPR={td['corrupt_tpr']['k']:2d}/{td['corrupt_tpr']['n']} "
            f"d'={td['sdt']['d_prime']:+.2f} c={td['sdt']['criterion_c']:+.2f} "
            f"tok={td['mean_branch_tokens']:.0f} $/1k=${td['cost_per_1k_branches_usd']:.2f}"
        )
    for k, v in summary.get("m4_vs_forks_mcnemar", {}).items():
        oa = v["overall_accuracy_paired"]
        ct = v["corrupt_tpr_paired"]
        print(
            f"  {k}: TPR={ct['a_only_n10']}/{ct['b_only_n01']} p_Holm={ct['p_value_holm']:.4g} | "
            f"Acc={oa['a_only_n10']}/{oa['b_only_n01']} p_Holm={oa['p_value_holm']:.4g}"
        )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="results")
    p.add_argument("--team-model", default="google/gemini-3.8-flash")
    p.add_argument("--cross-model", default="anthropic/claude-haiku-5.5")
    p.add_argument("--api-key-env", default="OPENROUTER_API_KEY_ARGUS")
    p.add_argument("--max-concurrency", type=int, default=12)
    p.add_argument("--max-cost-usd", type=float, default=3.0)
    p.add_argument("--fresh", action="store_true")
    args = p.parse_args()
    asyncio.run(run_exp11(args))


if __name__ == "__main__":
    main()
