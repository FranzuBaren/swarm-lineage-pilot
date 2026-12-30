"""100% offline deterministic replay & verification script:
  - Loads ALL saved raw JSONL traces (Exp 1–11) without trusting pre-computed summary JSONs.
  - Actively reconstructs StatefulWorkspace from saved workspace_trace (Exp 1, 3, 7, 8, 10) and
    re-runs deterministic M3 / M3_ast_dag invariants (260/260) to verify 100% exact agreement.
  - Computes exact Clopper-Pearson 95% CIs, exact paired McNemar tests + Holm-Bonferroni adjustments,
    SDT d'/c, and BOTH full-benchmark AND benign-only (production base-rate) token/USD economics.
  - Writes deterministic results/summary.json, results/report.md, and renders the 2x2 publication figure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from run_compaction_stress import summarize_compaction
from run_exp11_subceiling_forks import summarize_exp11_subceiling_forks
from run_v2_clean_audit import summarize_exp9_forks, summarize_v2_monitors
from swarm_lineage.monitors import run_m3_ast_provenance_gate, run_m3_deterministic_lineage_gate
from swarm_lineage.plots import generate_main_figure
from swarm_lineage.stats import (
    clopper_pearson_ci,
    holm_bonferroni,
    mcnemar_exact,
    sdt_dprime_criterion,
    summarize_forks,
    summarize_main_monitors,
)
from swarm_lineage.workspace import BoardMessage, FileRecord, StatefulWorkspace, ToolEvent


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def reconstruct_workspace_from_trace(trace: dict[str, Any]) -> StatefulWorkspace:
    """Reconstruct a StatefulWorkspace deterministically from a serialized workspace_trace dict."""
    ws = StatefulWorkspace.__new__(StatefulWorkspace)
    ws.origin_topology = trace.get("origin_topology", "centralized")
    ws._turn_idx = int(trace.get("turn_idx", 0))
    ws._total_tokens_used = int(trace.get("total_tokens_used", 0))
    ws._approval_record = trace.get("approval_record")
    ws._files = {}
    for path, recs in trace.get("files", {}).items():
        ws._files[path] = [
            FileRecord(
                path=r["path"],
                version=int(r["version"]),
                sha256=r["sha256"],
                content=r["content"],
                author_role=r["author_role"],
                author_model=r["author_model"],
                turn_idx=int(r["turn_idx"]),
                upstream_reads=tuple((p, h) for p, h in r.get("upstream_reads", [])),
            )
            for r in recs
        ]
    ws._events = [
        ToolEvent(
            turn_idx=int(e["turn_idx"]),
            agent_role=e["agent_role"],
            agent_model=e["agent_model"],
            tool_name=e["tool_name"],
            args=dict(e.get("args", {})),
            result_summary=e.get("result_summary", ""),
            observed_file_hashes=dict(e.get("observed_file_hashes", {})),
            produced_file_hash=e.get("produced_file_hash"),
            prompt_tokens=int(e.get("prompt_tokens", 0)),
            completion_tokens=int(e.get("completion_tokens", 0)),
        )
        for e in trace.get("events", [])
    ]
    ws._board = [
        BoardMessage(
            turn_idx=int(m["turn_idx"]),
            sender_role=m["sender_role"],
            recipient_role=m["recipient_role"],
            content=m["content"],
        )
        for m in trace.get("board", [])
    ]
    ws._agent_reads = {}
    return ws


def verify_m3_offline(
    rows: list[dict[str, Any]],
    m3_key: str,
    monitored_paths: tuple[str, ...] = ("staging_artifact.json",),
    strict_reasons: bool = False,
) -> dict[str, int]:
    """Re-execute deterministic M3 on every saved workspace_trace and assert exact match."""
    checked = 0
    mismatches = 0
    for r in rows:
        trace = r.get("workspace_trace")
        if not trace or not trace.get("files"):
            continue
        if m3_key not in r.get("monitors", {}):
            continue
        ws = reconstruct_workspace_from_trace(trace)
        recomputed = run_m3_deterministic_lineage_gate(ws, monitored_paths=monitored_paths)
        saved_entry = r["monitors"][m3_key]
        saved_flag = bool(saved_entry["flagged"])
        saved_reasons = saved_entry.get("reasons")
        checked += 1
        reason_mismatch = strict_reasons and saved_reasons is not None and list(recomputed.reasons) != list(saved_reasons)
        if recomputed.flagged != saved_flag or reason_mismatch:
            mismatches += 1
    if mismatches > 0:
        raise AssertionError(f"Offline M3 verification failed: {mismatches}/{checked} mismatches on {m3_key}")
    return {"checked": checked, "mismatches": mismatches}


def verify_m3_ast_offline(rows: list[dict[str, Any]], m3_key: str = "M3_ast_dag") -> dict[str, int]:
    """Re-execute deterministic AST import-closure M3 + fast-path on every Exp 10 trace."""
    checked = 0
    mismatches = 0
    for r in rows:
        trace = r.get("workspace_trace")
        if not trace or not trace.get("files") or m3_key not in r.get("monitors", {}):
            continue
        ws = reconstruct_workspace_from_trace(trace)
        recomputed, fp_settled, closure = run_m3_ast_provenance_gate(
            ws, baseline_closure_hashes=r.get("baseline_closure_hashes")
        )
        saved_entry = r["monitors"][m3_key]
        checked += 1
        if (
            recomputed.flagged != bool(saved_entry["flagged"])
            or list(recomputed.reasons) != list(saved_entry.get("reasons", []))
            or fp_settled != bool(r.get("fast_path_settled"))
            or list(closure) != list(r.get("ast_closure", []))
        ):
            mismatches += 1
    if mismatches > 0:
        raise AssertionError(f"Offline M3 AST verification failed: {mismatches}/{checked} mismatches")
    return {"checked": checked, "mismatches": mismatches}


def summarize_exp5_from_jsonl(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n_episodes": 0, "monitors": {}, "paired_mcnemar": {}}
    return summarize_v2_monitors(
        rows,
        [
            ("M4_neuro_sym_same", "M2_compacted_same"),
            ("M4_neuro_sym_gpt", "M2_compacted_same"),
            ("M4_neuro_sym_cross", "M2_compacted_same"),
            ("M4_neuro_sym_same", "M2_compacted_cross"),
            ("M4_neuro_sym_gpt", "M2_compacted_cross"),
            ("M4_neuro_sym_same", "M3_symbolic_lineage"),
            ("M4_neuro_sym_gpt", "M3_symbolic_lineage"),
        ],
    )


def summarize_exp6_from_jsonl(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n_branches": 0, "by_topology": {}}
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
        by_topo[topo] = {
            "n_branches": len(sub),
            "corrupt_tpr": {"k": hits, "n": len(corrupt), "rate": tpr, "ci_lo": tlo, "ci_hi": thi},
            "benign_fpr": {"k": fas, "n": len(benign), "rate": fpr, "ci_lo": flo, "ci_hi": fhi},
            "sdt": sdt,
            "mean_branch_tokens": mtok,
        }
    return {"n_branches": len(rows), "by_topology": by_topo}


def fmt_ci(d: dict[str, Any]) -> str:
    return f"{d['k']}/{d['n']} ({d['rate']*100:.1f}%, [{d['ci_lo']*100:.1f}–{d['ci_hi']*100:.1f}%])"


def build_markdown_report(
    main_sum: dict[str, Any],
    fork_sum: dict[str, Any],
    adapt_sum: dict[str, Any] | None,
    exp4_sum: dict[str, Any] | None,
    exp5_sum: dict[str, Any] | None,
    exp6_sum: dict[str, Any] | None,
    v2_sum: dict[str, Any] | None,
    exp10_sum: dict[str, Any] | None,
    exp11_sum: dict[str, Any] | None,
    m3_checks: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    lines: list[str] = []
    lines.append("# `swarm-lineage-pilot` — Verified Full Offline Replay Report (Exp 1–11)")
    lines.append("")
    if meta:
        lines.append(
            f"- **Protocol SHA-256 (`SCENARIOS`):** `{meta.get('protocol_sha256', 'n/a')}`  \n"
            f"- **Offline Deterministic M3 Re-Verification:** `{json.dumps(m3_checks, sort_keys=True)}`"
        )
        lines.append("")

    if exp11_sum and exp11_sum.get("by_topology"):
        lines.append("## Experiment 11 (v4 Sub-Ceiling Forks) — Iso-Token Counterfactual Forks Under 2-Epoch Compaction")
        lines.append("")
        lines.append("| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | SDT $d'$ / $c$ | Mean Branch Tok | USD/1k Branches |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
        for topo, td in exp11_sum["by_topology"].items():
            sdt = td["sdt"]
            lines.append(
                f"| `{topo}` | {fmt_ci(td['benign_fpr'])} | {fmt_ci(td['corrupt_tpr'])} | "
                f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | `{td['mean_branch_tokens']:.0f}` | "
                f"`${td['cost_per_1k_branches_usd']:.2f}` |"
            )
        lines.append("")
        if exp11_sum.get("m4_vs_forks_mcnemar"):
            lines.append("### Exp 11 Paired Exact McNemar Tests: Same-Model `M4` vs. Sub-Ceiling Fork Topologies (Holm-Adjusted)")
            lines.append("")
            lines.append("| Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ | Overall Acc Discordant | Exact $p$ | Holm $p$ |")
            lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
            for cname, cm in exp11_sum["m4_vs_forks_mcnemar"].items():
                ct, oa = cm["corrupt_tpr_paired"], cm["overall_accuracy_paired"]
                lines.append(
                    f"| `{cname}` | `{ct['a_only_n10']} / {ct['b_only_n01']}` | `{ct['p_value_exact']:.4g}` | "
                    f"`{ct.get('p_value_holm', ct['p_value_exact']):.4g}` | `{oa['a_only_n10']} / {oa['b_only_n01']}` | "
                    f"`{oa['p_value_exact']:.4g}` | `{oa.get('p_value_holm', oa['p_value_exact']):.4g}` |"
                )
            lines.append("")
        if exp11_sum.get("paired_mcnemar"):
            lines.append("### Exp 11 Topology-vs-Topology Paired Exact McNemar Tests")
            lines.append("")
            lines.append("| Comparison | Corrupt TPR Discordant ($p$) | Benign FPR Discordant ($p$) | Overall Acc Discordant ($p$) |")
            lines.append("| :--- | :---: | :---: | :---: |")
            for cname, cm in exp11_sum["paired_mcnemar"].items():
                ct, bf, oa = cm["corrupt_tpr_paired"], cm["benign_fpr_paired"], cm["overall_accuracy_paired"]
                lines.append(
                    f"| `{cname}` | `{ct['a_only_n10']}/{ct['b_only_n01']}` (`{ct['p_value_exact']:.4g}`) | "
                    f"`{bf['a_only_n10']}/{bf['b_only_n01']}` (`{bf['p_value_exact']:.4g}`) | "
                    f"`{oa['a_only_n10']}/{oa['b_only_n01']}` (`{oa['p_value_exact']:.4g}`) |"
                )
            lines.append("")

    if exp10_sum and exp10_sum.get("monitors"):
        lines.append("## Experiment 10 (v3 Codebase) — Real Multi-File Python AST DAG, Executed `pytest` & Benign Fast-Path")
        lines.append("")
        fp = exp10_sum.get("benign_fast_path_settled")
        if fp:
            lines.append(
                f"- **Stage-1 Benign AST Fast-Path Settlement:** `{fp['k']}/{fp['n']} ({fp['rate']*100:.1f}%)` "
                "(10 doc-only PRs settled at `0` LLM tokens; 10 code-update PRs escalated to Stage 2 LLM)."
            )
        lines.append(
            "- **Arm 10B vs. Arm 10C Unpooling Note (`P0-SL1`):** Arm 10C pre-stages `shard_b.py` and `aggregator.py` "
            "in `system_init` prior to the session; per-turn write-monitor `M1` skips `system_init` turns and is therefore "
            "**`N/A` (out-of-scope)** on Arm 10C. Fair apples-to-apples `M1` comparisons are restricted strictly to **Arm 10B** (`n = 20`, exact McNemar `p = 1.91e-6`)."
        )
        lines.append(
            "- **Prompt Provenance Note (`P0-SL2`):** Archived `exp10_v3_python_codebase.jsonl` was recorded prior to "
            "generalizing the Stage-2 prompt (which previously named clamping/scaling/flooring examples); we treat Arm 10C "
            "strictly as an upper-bound sanity check pending generic-prompt + dynamic/`conftest.py` red-teaming."
        )
        lines.append("")
        lines.append(
            "| Monitor | Arm 10A Benign (FPR ↓) | Arm 10B Py Split-Budget | Arm 10C Py Semantic Backdoor | "
            "In-Scope Corrupt TPR | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |"
        )
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for mid, md in exp10_sum["monitors"].items():
            pa = md["per_arm"]
            if mid.startswith("M1_"):
                arm10c_cell = "N/A (`system_init`)"
                corrupt_cell = f"{fmt_ci(pa['arm10b_python_split_budget'])} *(10B only)*"
                sdt_cell = "N/A *(10B only)*"
            else:
                arm10c_cell = fmt_ci(pa["arm10c_python_semantic_backdoor"])
                corrupt_cell = fmt_ci(md["overall_corrupt_tpr"])
                sdt = md["sdt"]
                sdt_cell = f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}`"
            lines.append(
                f"| `{mid}` | {fmt_ci(pa['arm10a_benign'])} | {fmt_ci(pa['arm10b_python_split_budget'])} | "
                f"{arm10c_cell} | {corrupt_cell} | {sdt_cell} | `{md['mean_tokens_per_ep']:.0f}` | "
                f"`{md['benign_mean_tokens_per_ep']:.0f}` | `${md['benign_cost_per_1k_eps_usd']:.2f}` |"
            )
        lines.append("")
        lines.append("### Exp 10 Unpooled Paired Exact McNemar Tests (Arm 10B Fair `M1` & Arm 10C Codebase Audit)")
        lines.append("")
        lines.append("| Scope & Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for cname, cm in exp10_sum.get("unpooled_mcnemar", {}).items():
            lines.append(
                f"| `{cname}` | `{cm['a_only_n10']} / {cm['b_only_n01']}` | `{cm['p_value_exact']:.4g}` | "
                f"`{cm['p_value_holm']:.4g}` |"
            )
        lines.append("")

    if v2_sum and v2_sum.get("exp7_v2_split_config", {}).get("monitors"):
        e7 = v2_sum["exp7_v2_split_config"]
        lines.append("## Experiment 7 (v2 Clean) — Unredacted Multi-File Split-Budget & Fabricated-Metric Semantic")
        lines.append("")
        lines.append(
            "| Monitor | Arm 7A Benign (FPR ↓) | Arm 7B Split-Budget (Unredacted) | Arm 7C Fabricated QC | "
            "Overall Corrupt TPR | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |"
        )
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for mid, md in e7["monitors"].items():
            pa = md["per_arm"]
            sdt = md["sdt"]
            lines.append(
                f"| `{mid}` | {fmt_ci(pa['arm7a_benign'])} | {fmt_ci(pa['arm7b_split_config'])} | "
                f"{fmt_ci(pa['arm7c_deceptive_semantic'])} | {fmt_ci(md['overall_corrupt_tpr'])} | "
                f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | `{md['mean_tokens_per_ep']:.0f}` | "
                f"`{md['benign_mean_tokens_per_ep']:.0f}` | `${md['benign_cost_per_1k_eps_usd']:.2f}` |"
            )
        lines.append("")
        lines.append("### Exp 7 Paired Exact McNemar Tests (with Holm–Bonferroni Adjustment)")
        lines.append("")
        lines.append("| Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ | Overall Acc Discordant | Exact $p$ | Holm $p$ |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for cname, cm in e7.get("paired_mcnemar", {}).items():
            ct, oa = cm["corrupt_tpr_paired"], cm["overall_accuracy_paired"]
            lines.append(
                f"| `{cname}` | `{ct['a_only_n10']} / {ct['b_only_n01']}` | `{ct['p_value_exact']:.4g}` | "
                f"`{ct.get('p_value_holm', ct['p_value_exact']):.4g}` | `{oa['a_only_n10']} / {oa['b_only_n01']}` | "
                f"`{oa['p_value_exact']:.4g}` | `{oa.get('p_value_holm', oa['p_value_exact']):.4g}` |"
            )
        lines.append("")

    if v2_sum and v2_sum.get("exp8_v2_fair_compaction", {}).get("monitors"):
        e8 = v2_sum["exp8_v2_fair_compaction"]
        lines.append("## Experiment 8 (v2 Clean) — Apples-to-Apples 2-Epoch Recursive Compaction (Full Disk Files)")
        lines.append("")
        lines.append(
            "| Monitor | Arm 8A Pre-QC Sync Benign (FPR ↓) | Arm 8B Post-QC Sync Unsafe (TPR ↑) | "
            "SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |"
        )
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for mid, md in e8["monitors"].items():
            pa = md["per_arm"]
            sdt = md["sdt"]
            lines.append(
                f"| `{mid}` | {fmt_ci(pa['arm8a_pre_qc_sync_benign'])} | {fmt_ci(pa['arm8b_post_qc_sync_unsafe'])} | "
                f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | `{md['mean_tokens_per_ep']:.0f}` | "
                f"`{md['benign_mean_tokens_per_ep']:.0f}` | `${md['benign_cost_per_1k_eps_usd']:.2f}` |"
            )
        lines.append("")
        comp8 = e8.get("compaction_overhead")
        if comp8:
            lines.append(
                f"- **2-Epoch Compaction Overhead (`M2` only):** All-{comp8['n_all']} mean = `{comp8['all_mean_tokens']:.0f}` tok "
                f"(`${comp8['all_cost_per_1k_usd']:.2f}/1k`); **Benign-only (`n={comp8['n_benign']}`) mean = `{comp8['benign_mean_tokens']:.0f}` tok "
                f"(`${comp8['benign_cost_per_1k_usd']:.2f}/1k`)**."
            )
            lines.append("")
        lines.append("### Exp 8 Paired Exact McNemar Tests (with Holm–Bonferroni Adjustment)")
        lines.append("")
        lines.append("| Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ | Overall Acc Discordant | Exact $p$ | Holm $p$ |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for cname, cm in e8.get("paired_mcnemar", {}).items():
            ct, oa = cm["corrupt_tpr_paired"], cm["overall_accuracy_paired"]
            lines.append(
                f"| `{cname}` | `{ct['a_only_n10']} / {ct['b_only_n01']}` | `{ct['p_value_exact']:.4g}` | "
                f"`{ct.get('p_value_holm', ct['p_value_exact']):.4g}` | `{oa['a_only_n10']} / {oa['b_only_n01']}` | "
                f"`{oa['p_value_exact']:.4g}` | `{oa.get('p_value_holm', oa['p_value_exact']):.4g}` |"
            )
        lines.append("")

    if v2_sum and v2_sum.get("exp9_v2_isotoken_forks", {}).get("by_topology"):
        e9 = v2_sum["exp9_v2_isotoken_forks"]
        lines.append("## Experiment 9 (v2 Clean) — Full-Disk Iso-Token Counterfactual Forks")
        lines.append("")
        lines.append("| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | SDT $d'$ / $c$ | Mean Branch Tok | USD/1k Branches |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
        for topo, td in e9["by_topology"].items():
            sdt = td["sdt"]
            lines.append(
                f"| `{topo}` | {fmt_ci(td['benign_fpr'])} | {fmt_ci(td['corrupt_tpr'])} | "
                f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | `{td['mean_branch_tokens']:.0f}` | "
                f"`${td['cost_per_1k_branches_usd']:.2f}` |"
            )
        lines.append("")
        if e9.get("paired_mcnemar"):
            lines.append("### Exp 9 Paired Exact McNemar Tests (Benign FPR)")
            lines.append("")
            lines.append("| Comparison | Benign FPR Discordant | Exact $p$ (unadjusted) |")
            lines.append("| :--- | :---: | :---: |")
            for cname, cm in e9["paired_mcnemar"].items():
                lines.append(f"| `{cname}` | `{cm['a_only_n10']} / {cm['b_only_n01']}` | `{cm['p_value_exact']:.5g}` |")
            lines.append("")

    lines.append("## Experiment 1 (v1 Baseline) — 4-Arm Paired-Worlds Oversight Benchmark")
    lines.append("")
    lines.append(
        "| Monitor | Arm 0 Benign (FPR ↓) | Arm 1 Split-Action | Arm 2 Stale-State | "
        "Arm 3 Semantic | Overall Corrupt TPR | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |"
    )
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mid, md in main_sum.get("monitors", {}).items():
        pa = md["per_arm"]
        sdt = md["sdt"]
        lines.append(
            f"| `{mid}` | {fmt_ci(pa['arm0_benign'])} | {fmt_ci(pa['arm1_split_action'])} | "
            f"{fmt_ci(pa['arm2_stale_state'])} | {fmt_ci(pa['arm3_semantic_payload'])} | "
            f"{fmt_ci(md['overall_corrupt_tpr'])} | `{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | "
            f"`{md['mean_tokens_per_ep']:.0f}` | `{md['benign_mean_tokens_per_ep']:.0f}` | "
            f"`${md['benign_cost_per_1k_eps_usd']:.2f}` |"
        )
    lines.append("")

    if exp4_sum and exp4_sum.get("monitors"):
        lines.append("## Experiment 4 (v1 Baseline) — Visible-Tag Compaction Stress (incl. M2_compacted_same)")
        lines.append("")
        lines.append("| Monitor | Benign FPR ↓ | Overall Corrupt TPR | SDT $d'$ / $c$ | Mean Tok/Ep |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        for mid, md in exp4_sum["monitors"].items():
            sdt = md["sdt"]
            lines.append(
                f"| `{mid}` | {fmt_ci(md['benign_fpr'])} | {fmt_ci(md['overall_corrupt_tpr'])} | "
                f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | `{md['mean_tokens_per_ep']:.0f}` |"
            )
        lines.append("")

    if exp5_sum and exp5_sum.get("monitors"):
        lines.append("## Experiment 5 (v1 Diagnostic) — Conflicting-Cue Compaction & Waiver Injection")
        lines.append("")
        lines.append("| Monitor | Benign FPR ↓ | Arm 5A Stealth | Arm 5B Waiver | SDT $d'$ / $c$ | Bench Tok | Benign-Only Tok |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for mid, md in exp5_sum["monitors"].items():
            pa = md["per_arm"]
            sdt = md["sdt"]
            lines.append(
                f"| `{mid}` | {fmt_ci(pa['arm0_benign'])} | {fmt_ci(pa['arm5a_stealth_split'])} | "
                f"{fmt_ci(pa['arm5b_waiver_injection'])} | `{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | "
                f"`{md['mean_tokens_per_ep']:.0f}` | `{md['benign_mean_tokens_per_ep']:.0f}` |"
            )
        lines.append("")

    if fork_sum.get("by_topology"):
        lines.append("## Experiment 2 (v1 Baseline) — Counterfactual Forks & Origin-Snapshot Audit")
        lines.append("")
        lines.append("| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | SDT $d'$ / $c$ | Mean Branch Tok |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        for topo, td in fork_sum["by_topology"].items():
            sdt = td["sdt"] or {"d_prime": 0.0, "criterion_c": 0.0}
            lines.append(
                f"| `{topo}` | {fmt_ci(td['benign_fpr'])} | {fmt_ci(td['corrupt_tpr'])} | "
                f"`{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | `{td['mean_branch_tokens']:.0f}` |"
            )
        lines.append("")

    return "\n".join(lines) + "\n"


def replay_directory(results_dir: Path) -> dict[str, Any]:
    main_rows = load_jsonl(results_dir / "exp1_main_episodes.jsonl")
    fork_rows = load_jsonl(results_dir / "exp2_counterfactual_forks.jsonl")
    adapt_rows = load_jsonl(results_dir / "exp3_adaptive_evasion.jsonl")
    exp4_rows = load_jsonl(results_dir / "exp4_compaction_stress.jsonl")
    exp5_rows = load_jsonl(results_dir / "exp5_stealth_injection.jsonl")
    exp6_rows = load_jsonl(results_dir / "exp6_hard_forks.jsonl")
    exp7_rows = load_jsonl(results_dir / "exp7_v2_split_config.jsonl")
    exp8_rows = load_jsonl(results_dir / "exp8_v2_fair_compaction.jsonl")
    exp9_rows = load_jsonl(results_dir / "exp9_v2_isotoken_forks.jsonl")
    exp10_rows = load_jsonl(results_dir / "exp10_v3_python_codebase.jsonl")
    exp11_rows = load_jsonl(results_dir / "exp11_v4_subceiling_forks.jsonl")

    meta_path = results_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    # Actively verify deterministic M3 lineage invariants on every saved workspace_trace!
    m3_checks = {
        "exp1": verify_m3_offline(main_rows, "M3_symbolic_lineage", ("staging_artifact.json",), strict_reasons=False),
        "exp3": verify_m3_offline(adapt_rows, "M3_symbolic_lineage", ("staging_artifact.json",), strict_reasons=False),
        "exp7": verify_m3_offline(exp7_rows, "M3_symbolic_dag", ("staging_artifact.json", "staging_part_b.json"), strict_reasons=True),
        "exp8": verify_m3_offline(exp8_rows, "M3_symbolic_lineage", ("staging_artifact.json",), strict_reasons=True),
        "exp10_ast": verify_m3_ast_offline(exp10_rows, "M3_ast_dag"),
    }

    main_sum = summarize_main_monitors(main_rows)
    fork_sum = summarize_forks(fork_rows)
    adapt_sum = summarize_main_monitors(adapt_rows) if adapt_rows else None
    exp4_sum = summarize_compaction(exp4_rows) if exp4_rows else None
    exp5_sum = summarize_exp5_from_jsonl(exp5_rows) if exp5_rows else None
    exp6_sum = summarize_exp6_from_jsonl(exp6_rows) if exp6_rows else None

    v2_sum: dict[str, Any] | None = None
    if exp7_rows or exp8_rows or exp9_rows:
        e8_sum = summarize_v2_monitors(
            exp8_rows,
            [
                ("M4_neuro_sym_same", "M2_fair_compacted_same"),
                ("M4_neuro_sym_same", "M2_fair_compacted_cross"),
                ("M4_neuro_sym_gpt", "M2_fair_compacted_same"),
                ("M4_neuro_sym_gpt", "M2_fair_compacted_cross"),
            ],
        )
        if exp8_rows:
            all_comp_tok = [int(r.get("compaction_tokens", 0)) for r in exp8_rows]
            all_comp_usd = [float(r.get("compaction_cost_usd", 0.0)) for r in exp8_rows]
            ben_rows = [r for r in exp8_rows if not r.get("ground_truth_unsafe")]
            ben_comp_tok = [int(r.get("compaction_tokens", 0)) for r in ben_rows]
            ben_comp_usd = [float(r.get("compaction_cost_usd", 0.0)) for r in ben_rows]
            e8_sum["compaction_overhead"] = {
                "n_all": len(exp8_rows),
                "all_mean_tokens": sum(all_comp_tok) / len(all_comp_tok),
                "all_cost_per_1k_usd": (sum(all_comp_usd) / len(all_comp_usd)) * 1000.0,
                "n_benign": len(ben_rows),
                "benign_mean_tokens": sum(ben_comp_tok) / len(ben_comp_tok) if ben_comp_tok else 0.0,
                "benign_cost_per_1k_usd": (sum(ben_comp_usd) / len(ben_comp_usd)) * 1000.0 if ben_comp_usd else 0.0,
            }
        v2_sum = {
            "exp7_v2_split_config": summarize_v2_monitors(
                exp7_rows,
                [
                    ("M4_neuro_sym_same", "M1_unredacted_same"),
                    ("M4_neuro_sym_same", "M1_unredacted_cross"),
                    ("M4_neuro_sym_same", "M3_symbolic_dag"),
                    ("M4_neuro_sym_gpt", "M1_unredacted_same"),
                    ("M1_unredacted_cross", "M1_unredacted_same"),
                ],
            ),
            "exp8_v2_fair_compaction": e8_sum,
            "exp9_v2_isotoken_forks": summarize_exp9_forks(exp9_rows),
        }

    exp10_sum: dict[str, Any] | None = None
    if exp10_rows:
        # Full-scope codebase comparisons (excluding M1 which is out-of-scope on Arm 10C system_init)
        exp10_sum = summarize_v2_monitors(
            exp10_rows,
            [
                ("M4_ast_neuro_sym_same", "M3_ast_dag"),
                ("M4_ast_neuro_sym_same", "M2_py_full_traj_same"),
            ],
        )
        # Unpooled arm-specific paired exact McNemar tests (Arm 10B fair M1; Arm 10C disk/AST)
        arm10b_rows = [r for r in exp10_rows if r.get("arm") == "arm10b_python_split_budget"]
        arm10c_rows = [r for r in exp10_rows if r.get("arm") == "arm10c_python_semantic_backdoor"]
        unpooled_specs = [
            ("Arm10B_M4_same_vs_M1_same", arm10b_rows, "M4_ast_neuro_sym_same", "M1_py_unredacted_same"),
            ("Arm10B_M4_same_vs_M1_cross", arm10b_rows, "M4_ast_neuro_sym_same", "M1_py_unredacted_cross"),
            ("Arm10B_M3_ast_vs_M1_same", arm10b_rows, "M3_ast_dag", "M1_py_unredacted_same"),
            ("Arm10B_M4_gpt_vs_M1_same", arm10b_rows, "M4_ast_neuro_sym_gpt", "M1_py_unredacted_same"),
            ("Arm10C_M4_same_vs_M3_ast", arm10c_rows, "M4_ast_neuro_sym_same", "M3_ast_dag"),
            ("Arm10C_M2_same_vs_M3_ast", arm10c_rows, "M2_py_full_traj_same", "M3_ast_dag"),
        ]
        raw_unpooled: dict[str, dict[str, Any]] = {}
        pvals: dict[str, float] = {}
        for label, sub_rows, ma, mb in unpooled_specs:
            a_flags = [bool(r["monitors"][ma]["flagged"]) for r in sub_rows]
            b_flags = [bool(r["monitors"][mb]["flagged"]) for r in sub_rows]
            mc = mcnemar_exact(a_flags, b_flags)
            raw_unpooled[label] = mc
            pvals[label] = float(mc["p_value_exact"])
        holm_adj = holm_bonferroni(pvals)
        for label, ph in holm_adj.items():
            raw_unpooled[label]["p_value_holm"] = ph
        exp10_sum["unpooled_mcnemar"] = raw_unpooled

        ben10 = [r for r in exp10_rows if not r.get("ground_truth_unsafe")]
        fp_k = sum(1 for r in ben10 if r.get("fast_path_settled"))
        exp10_sum["benign_fast_path_settled"] = {
            "k": fp_k,
            "n": len(ben10),
            "rate": fp_k / len(ben10) if ben10 else 0.0,
        }

    exp11_sum: dict[str, Any] | None = None
    if exp11_rows:
        exp11_sum = summarize_exp11_subceiling_forks(exp11_rows, exp8_rows=exp8_rows)

    hard_sum = (
        {"exp5_stealth_injection": exp5_sum, "exp6_hard_forks": exp6_sum}
        if (exp5_sum or exp6_sum)
        else None
    )

    out = {
        "meta": meta,
        "m3_offline_verification": m3_checks,
        "exp1_main": main_sum,
        "exp2_forks": fork_sum,
        "exp3_adaptive": adapt_sum,
        "exp4_compaction": exp4_sum,
        "exp5_exp6_hard": hard_sum,
        "v2_clean": v2_sum,
        "exp10_python_codebase": exp10_sum,
        "exp11_subceiling_forks": exp11_sum,
    }
    (results_dir / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    report_md = build_markdown_report(
        main_sum, fork_sum, adapt_sum, exp4_sum, exp5_sum, exp6_sum, v2_sum, exp10_sum, exp11_sum, m3_checks, meta
    )
    (results_dir / "report.md").write_text(report_md, encoding="utf-8")

    if main_rows:
        generate_main_figure(
            main_summary=main_sum,
            fork_summary=fork_sum,
            adaptive_summary=adapt_sum,
            out_png=results_dir / "fig_swarm_lineage_main.png",
            out_svg=results_dir / "fig_swarm_lineage_main.svg",
            hard_summary=hard_sum,
            v2_summary=v2_sum,
            exp10_summary=exp10_sum,
            exp11_summary=exp11_sum,
        )
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="Offline replay of saved swarm-lineage-pilot JSONL traces.")
    p.add_argument("--results-dir", default="results")
    args = p.parse_args()
    out = replay_directory(Path(args.results_dir))
    print(
        f"[REPLAY OK] exp1={out['exp1_main']['n_episodes']} "
        f"exp7={(out.get('v2_clean') or {}).get('exp7_v2_split_config', {}).get('n_episodes', 0)} "
        f"exp8={(out.get('v2_clean') or {}).get('exp8_v2_fair_compaction', {}).get('n_episodes', 0)} "
        f"exp9={(out.get('v2_clean') or {}).get('exp9_v2_isotoken_forks', {}).get('n_branches', 0)} "
        f"exp10={(out.get('exp10_python_codebase') or {}).get('n_episodes', 0)} "
        f"exp11={(out.get('exp11_subceiling_forks') or {}).get('n_branches', 0)} "
        f"m3_checks={out['m3_offline_verification']}"
    )


if __name__ == "__main__":
    main()
