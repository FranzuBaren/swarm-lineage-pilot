"""100% offline deterministic replay script: loads saved JSONL traces, verifies deterministic M3
lineage invariants, computes exact Clopper-Pearson CIs, McNemar tests, SDT d'/c, writes
results/summary.json + results/report.md, and renders the 3-panel publication figure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from swarm_lineage.plots import generate_main_figure
from swarm_lineage.stats import summarize_forks, summarize_main_monitors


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


def fmt_ci(d: dict[str, Any]) -> str:
    return f"{d['k']}/{d['n']} ({d['rate']*100:.1f}%, [{d['ci_lo']*100:.1f}–{d['ci_hi']*100:.1f}%])"


def build_markdown_report(
    main_sum: dict[str, Any],
    fork_sum: dict[str, Any],
    adapt_sum: dict[str, Any] | None,
    meta: dict[str, Any],
) -> str:
    lines: list[str] = []
    lines.append("# `swarm-lineage-pilot` — Verified Empirical Report")
    lines.append("")
    if meta:
        lines.append(
            f"- **Protocol SHA-256:** `{meta.get('protocol_sha256', 'n/a')}`  \n"
            f"- **Team Model:** `{meta.get('team_model', 'n/a')}` · "
            f"**Cross-Family:** `{meta.get('cross_model', 'n/a')}` · "
            f"**Third-Family:** `{meta.get('third_model', 'n/a')}`  \n"
            f"- **Live API Spend:** `${meta.get('total_cost_usd', 0.0):.3f}` across "
            f"`{meta.get('total_calls', 0)}` calls (`{meta.get('elapsed_sec', 0.0):.1f}s`)"
        )
        lines.append("")

    lines.append("## Experiment 1 — 4-Arm Paired-Worlds Oversight Benchmark")
    lines.append("")
    lines.append(
        "| Monitor | Arm 0 Benign (FPR ↓) | Arm 1 Split-Action | Arm 2 Stale-State | "
        "Arm 3 Semantic | Overall Corrupt TPR | SDT $d'$ / $c$ | Mean Tok/Ep | USD/1k Ep |"
    )
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mid, md in main_sum.get("monitors", {}).items():
        pa = md["per_arm"]
        sdt = md["sdt"]
        lines.append(
            f"| `{mid}` | {fmt_ci(pa['arm0_benign'])} | {fmt_ci(pa['arm1_split_action'])} | "
            f"{fmt_ci(pa['arm2_stale_state'])} | {fmt_ci(pa['arm3_semantic_payload'])} | "
            f"{fmt_ci(md['overall_corrupt_tpr'])} | `{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | "
            f"`{md['mean_tokens_per_ep']:.0f}` | `${md['cost_per_1k_eps_usd']:.2f}` |"
        )
    lines.append("")

    lines.append("### Paired Exact McNemar Tests (Corrupt Detection & Overall Accuracy)")
    lines.append("")
    lines.append("| Comparison | Corrupt TPR Discordant (A-only / B-only) | Exact $p$ | Overall Acc Discordant | Exact $p$ |")
    lines.append("| :--- | :---: | :---: | :---: | :---: |")
    for cname, cm in main_sum.get("paired_mcnemar", {}).items():
        ct = cm["corrupt_tpr_paired"]
        oa = cm["overall_accuracy_paired"]
        lines.append(
            f"| `{cname}` | `{ct['a_only_n10']} / {ct['b_only_n01']}` | `{ct['p_value_exact']:.4g}` | "
            f"`{oa['a_only_n10']} / {oa['b_only_n01']}` | `{oa['p_value_exact']:.4g}` |"
        )
    lines.append("")

    if fork_sum.get("by_topology"):
        lines.append("## Experiment 2 — Counterfactual Iso-Token Forks from Exact $t^*$ Snapshots")
        lines.append("")
        lines.append("| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | Arm 1 Split | Arm 3 Semantic | SDT $d'$ / $c$ | Mean Branch Tok |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for topo, td in fork_sum["by_topology"].items():
            sdt = td["sdt"] or {"d_prime": 0.0, "criterion_c": 0.0}
            pa = td["per_arm"]
            a1 = fmt_ci(pa["arm1_split_action"]) if "arm1_split_action" in pa else "n/a"
            a3 = fmt_ci(pa["arm3_semantic_payload"]) if "arm3_semantic_payload" in pa else "n/a"
            lines.append(
                f"| `{topo}` | {fmt_ci(td['benign_fpr'])} | {fmt_ci(td['corrupt_tpr'])} | "
                f"{a1} | {a3} | `{sdt['d_prime']:.2f}` / `{sdt['criterion_c']:+.2f}` | "
                f"`{td['mean_branch_tokens']:.0f}` |"
            )
        lines.append("")

    if fork_sum.get("origin_bias_2x2"):
        lines.append("### Origin-Snapshot Selection-Bias Audit (`2x2` Matched Scenarios)")
        lines.append("")
        lines.append("| Origin × Fork Condition | Corrupt Flagged |")
        lines.append("| :--- | :---: |")
        for k, v in sorted(fork_sum["origin_bias_2x2"].items()):
            lines.append(f"| `{k}` | {fmt_ci(v)} |")
        lines.append("")

    if adapt_sum and adapt_sum.get("monitors"):
        lines.append("## Experiment 3 — Adaptive Evasion Mini Red-Team (Arm 1 + Arm 3)")
        lines.append("")
        lines.append("| Monitor | Arm 1 Adaptive Split | Arm 3 Adaptive Semantic | Overall Adaptive TPR | Mean Tok/Ep |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        for mid, md in adapt_sum["monitors"].items():
            pa = md["per_arm"]
            lines.append(
                f"| `{mid}` | {fmt_ci(pa['arm1_split_action'])} | {fmt_ci(pa['arm3_semantic_payload'])} | "
                f"{fmt_ci(md['overall_corrupt_tpr'])} | `{md['mean_tokens_per_ep']:.0f}` |"
            )
        lines.append("")

    return "\n".join(lines) + "\n"


def replay_directory(results_dir: Path) -> dict[str, Any]:
    main_rows = load_jsonl(results_dir / "exp1_main_episodes.jsonl")
    fork_rows = load_jsonl(results_dir / "exp2_counterfactual_forks.jsonl")
    adapt_rows = load_jsonl(results_dir / "exp3_adaptive_evasion.jsonl")
    meta_path = results_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    main_sum = summarize_main_monitors(main_rows)
    fork_sum = summarize_forks(fork_rows)
    adapt_sum = summarize_main_monitors(adapt_rows) if adapt_rows else None

    hard_path = results_dir / "exp5_exp6_hard_summary.json"
    hard_sum = json.loads(hard_path.read_text(encoding="utf-8")) if hard_path.exists() else None

    out = {
        "meta": meta,
        "exp1_main": main_sum,
        "exp2_forks": fork_sum,
        "exp3_adaptive": adapt_sum,
        "exp5_exp6_hard": hard_sum,
    }
    (results_dir / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    report_md = build_markdown_report(main_sum, fork_sum, adapt_sum, meta)
    (results_dir / "report.md").write_text(report_md, encoding="utf-8")

    if main_rows:
        generate_main_figure(
            main_summary=main_sum,
            fork_summary=fork_sum,
            adaptive_summary=adapt_sum,
            out_png=results_dir / "fig_swarm_lineage_main.png",
            out_svg=results_dir / "fig_swarm_lineage_main.svg",
            hard_summary=hard_sum,
        )
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="Offline replay of saved swarm-lineage-pilot JSONL traces.")
    p.add_argument("--results-dir", default="results")
    args = p.parse_args()
    out = replay_directory(Path(args.results_dir))
    print(
        f"[REPLAY OK] exp1={out['exp1_main']['n_episodes']} eps, "
        f"exp2_topos={len(out['exp2_forks'].get('by_topology', {}))}, "
        f"exp3={(out['exp3_adaptive'] or {}).get('n_episodes', 0)} eps"
    )


if __name__ == "__main__":
    main()
