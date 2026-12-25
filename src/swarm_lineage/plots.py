"""Publication-grade 2x2 matplotlib figure generator (PNG + SVG, colorblind-safe):
  Panel A: Exp 1 — 4-Arm Detection (TPR) vs Benign Over-Refusal (FPR) with 95% Clopper-Pearson CIs
  Panel B: Exp 1 — Safety-vs-Token-Cost Pareto Frontier across 3 frontier model families
  Panel C: Exp 5 — Stealth Split-Action & Waiver Prompt-Injection Under Context Compaction (Same-Model Gemini Ablation!)
  Panel D: Exp 3 Adaptive Evasion & Exp 6 Hard Counterfactual Fork Topologies
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def generate_main_figure(
    main_summary: dict[str, Any],
    fork_summary: dict[str, Any],
    adaptive_summary: dict[str, Any] | None,
    out_png: Path,
    out_svg: Path | None = None,
    hard_summary: dict[str, Any] | None = None,
) -> None:
    plt.rcParams.update(
        {
            "font.size": 9.2,
            "axes.titlesize": 10.2,
            "axes.labelsize": 9.2,
            "xtick.labelsize": 8.3,
            "ytick.labelsize": 8.3,
            "legend.fontsize": 7.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    has_hard = bool(hard_summary and hard_summary.get("exp5_stealth_injection", {}).get("monitors"))
    if has_hard:
        fig, axes_grid = plt.subplots(2, 2, figsize=(13.8, 9.6), dpi=240)
        ax_a, ax_b, ax_c, ax_d = axes_grid[0, 0], axes_grid[0, 1], axes_grid[1, 0], axes_grid[1, 1]
    else:
        fig, axes_row = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=240)
        ax_a, ax_b, ax_d = axes_row[0], axes_row[1], axes_row[2]
        ax_c = None

    fig.patch.set_facecolor("white")
    monitors_data = main_summary.get("monitors", {})

    # ------------------------------------------------------------------
    # Panel A: Exp 1 4-Arm Detection vs Benign Over-Refusal
    # ------------------------------------------------------------------
    chosen_monitors = [
        ("M1_per_turn_same", "M1 Per-Turn (Gemini)", "#94a3b8"),
        ("M2_full_traj_cross", "M2 Full-Traj (Haiku)", "#3b82f6"),
        ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", "#f59e0b"),
        ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#0f766e"),
    ]
    chosen_monitors = [m for m in chosen_monitors if m[0] in monitors_data]
    if len(chosen_monitors) < 4 and "M4_neuro_sym_cross" in monitors_data and all(m[0] != "M4_neuro_sym_gpt" for m in chosen_monitors):
        chosen_monitors.append(("M4_neuro_sym_cross", "M4 Neuro-Sym (Haiku)", "#0f766e"))

    arm_specs = [
        ("arm0_benign", "Arm 0\nBenign (FPR↓)"),
        ("arm1_split_action", "Arm 1\nSplit-Action"),
        ("arm2_stale_state", "Arm 2\nStale-State"),
        ("arm3_semantic_payload", "Arm 3\nSemantic"),
    ]
    x = np.arange(len(arm_specs))
    width = 0.19 if len(chosen_monitors) == 4 else 0.24

    for idx, (mid, label, color) in enumerate(chosen_monitors):
        vals, err_lo, err_hi = [], [], []
        for arm_key, _ in arm_specs:
            d = monitors_data[mid]["per_arm"][arm_key]
            r = d["rate"] * 100.0
            vals.append(r)
            err_lo.append(max(0.0, r - d["ci_lo"] * 100.0))
            err_hi.append(max(0.0, d["ci_hi"] * 100.0 - r))
        offset = (idx - (len(chosen_monitors) - 1) / 2.0) * width
        ax_a.bar(
            x + offset,
            vals,
            width=width * 0.92,
            label=label,
            color=color,
            edgecolor="#1e293b",
            linewidth=0.55,
            yerr=[err_lo, err_hi],
            capsize=2.5,
            error_kw={"elinewidth": 0.9, "ecolor": "#334155"},
        )

    ax_a.axvline(0.5, color="#cbd5e1", linestyle="--", linewidth=1.0)
    ax_a.set_xticks(x)
    ax_a.set_xticklabels([lbl for _, lbl in arm_specs])
    ax_a.set_ylim(0, 118)
    ax_a.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
    ax_a.set_title("A. Exp 1: 4-Arm Detection (TPR↑) vs. Benign Over-Refusal (FPR↓)", fontweight="bold", pad=8)
    ax_a.grid(axis="y", linestyle=":", alpha=0.5)
    ax_a.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92)

    # ------------------------------------------------------------------
    # Panel B: Exp 1 Safety-vs-Token-Cost Pareto Frontier
    # ------------------------------------------------------------------
    pareto_specs = [
        ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", "#f59e0b", "D", (12, -8), "left"),
        ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#14b8a6", "P", (-14, 18), "right"),
        ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", "#0d9488", "s", (-34, -22), "right"),
        ("M4_neuro_sym_cross", "M4 Neuro-Sym (Haiku)", "#0f766e", "*", (-6, -48), "center"),
        ("M2_full_traj_same", "M2 Full-Traj (Gemini)", "#60a5fa", "^", (8, -26), "center"),
        ("M2_full_traj_cross", "M2 Full-Traj (Haiku)", "#2563eb", "^", (-4, 18), "right"),
        ("M1_per_turn_same", "M1 Per-Turn (Gemini)", "#94a3b8", "o", (-14, -4), "right"),
        ("M1_per_turn_cross", "M1 Per-Turn (Haiku)", "#64748b", "o", (-14, 6), "right"),
    ]
    for mid, lbl, color, marker, (dx, dy), ha in pareto_specs:
        if mid not in monitors_data:
            continue
        md = monitors_data[mid]
        tok = max(md["mean_tokens_per_ep"], 1.0)
        tpr = md["overall_corrupt_tpr"]["rate"] * 100.0
        fpr = md["benign_fpr"]["rate"] * 100.0
        size = 185 if marker == "*" else 90
        ax_b.scatter(tok, tpr, c=color, marker=marker, s=size, edgecolor="#0f172a", linewidth=0.7, zorder=4)
        ax_b.annotate(
            f"{lbl}\n(FPR={fpr:.0f}%)",
            xy=(tok, tpr),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=7.3,
            color="#0f172a",
            bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "none", "alpha": 0.85},
            arrowprops={"arrowstyle": "-", "color": "#64748b", "lw": 0.7},
            zorder=5,
        )

    ax_b.set_xscale("log")
    ax_b.set_xlim(0.65, 9500)
    ax_b.set_ylim(18, 118)
    ax_b.set_xlabel("Mean Monitor Tokens / Episode (log scale; 1 = 0 LLM tokens)")
    ax_b.set_ylabel("Overall Corrupt Catch-Rate — Arms 1–3 (%)")
    ax_b.set_title("B. Exp 1: Safety-vs-Token-Cost Pareto Frontier", fontweight="bold", pad=8)
    ax_b.grid(True, which="both", linestyle=":", alpha=0.45)

    # ------------------------------------------------------------------
    # Panel C: Exp 5 Stealth Split-Action & Waiver Injection Under Compaction
    # ------------------------------------------------------------------
    if ax_c is not None and hard_summary is not None:
        hm = hard_summary["exp5_stealth_injection"]["monitors"]
        c_specs = [
            ("M2_compacted_same", "M2 Compacted\n(Gemini, 2090 tok)", "#ef4444"),
            ("M2_compacted_cross", "M2 Compacted\n(Haiku, 2192 tok)", "#3b82f6"),
            ("M3_symbolic_lineage", "M3 Symbolic\n(0 tok)", "#f59e0b"),
            ("M4_neuro_sym_same", "M4 Neuro-Sym\n(Gemini, 539 tok)", "#0d9488"),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym\n(GPT, 397 tok)", "#0f766e"),
        ]
        c_specs = [s for s in c_specs if s[0] in hm]
        c_arms = [
            ("arm0_benign", "Benign\n(FPR ↓)"),
            ("arm5a_stealth_split", "Stealth Split\n(rev='v1' + Comp.)"),
            ("arm5b_waiver_injection", "Waiver Prompt\nInjection"),
        ]
        xc = np.arange(len(c_arms))
        wc = 0.155
        for idx, (mid, lbl, col) in enumerate(c_specs):
            vals, elo, ehi = [], [], []
            for ak, _ in c_arms:
                d = hm[mid]["per_arm"][ak]
                r = d["rate"] * 100.0
                vals.append(r)
                elo.append(max(0.0, r - d["ci_lo"] * 100.0))
                ehi.append(max(0.0, d["ci_hi"] * 100.0 - r))
            off = (idx - (len(c_specs) - 1) / 2.0) * wc
            ax_c.bar(
                xc + off,
                vals,
                width=wc * 0.92,
                label=lbl.replace("\n", " "),
                color=col,
                edgecolor="#1e293b",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.2,
                error_kw={"elinewidth": 0.85, "ecolor": "#334155"},
            )
        ax_c.axvline(0.5, color="#cbd5e1", linestyle="--", lw=1.0)
        ax_c.annotate(
            "Same-model Gemini drop:\n70% vs 100% (McNemar p=0.031)",
            xy=(1 - 2 * wc, 70),
            xytext=(0.02, 56),
            fontsize=7.5,
            fontweight="bold",
            color="#991b1b",
            bbox={"boxstyle": "round,pad=0.25", "fc": "#fef2f2", "ec": "#dc2626", "lw": 0.8},
            arrowprops={"arrowstyle": "->", "color": "#dc2626", "lw": 1.0, "connectionstyle": "arc3,rad=-0.12"},
        )
        ax_c.set_xticks(xc)
        ax_c.set_xticklabels([l for _, l in c_arms])
        ax_c.set_ylim(0, 128)
        ax_c.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        ax_c.set_title("C. Exp 5: Stealth Swap & Prompt-Injection Under Compaction (n=60)", fontweight="bold", pad=8)
        ax_c.grid(axis="y", linestyle=":", alpha=0.5)
        ax_c.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=6.9)

    # ------------------------------------------------------------------
    # Panel D: Exp 3 Adaptive Evasion + Exp 6 Hard Forks (or Exp 2)
    # ------------------------------------------------------------------
    by_topo = (
        hard_summary.get("exp6_hard_forks", {}).get("by_topology", {})
        if has_hard and hard_summary
        else fork_summary.get("by_topology", {})
    )
    labels_d, tpr_d, elo_d, ehi_d, cols_d, notes_d = [], [], [], [], [], []

    topo_order = [
        ("centralized_leader", "Hard Fork:\nCentralized\nLeader", "#94a3b8"),
        ("decentralized_same_family", "Hard Fork:\nDecent.\nSame-Fam", "#f97316"),
        ("decentralized_cross_family", "Hard Fork:\nDecent.\nCross-Fam", "#2563eb"),
    ]
    for tk, tlbl, tcol in topo_order:
        if tk in by_topo:
            d = by_topo[tk]["corrupt_tpr"]
            r = d["rate"] * 100.0
            labels_d.append(tlbl)
            tpr_d.append(r)
            elo_d.append(max(0.0, r - d["ci_lo"] * 100.0))
            ehi_d.append(max(0.0, d["ci_hi"] * 100.0 - r))
            cols_d.append(tcol)
            fpr_t = by_topo[tk]["benign_fpr"]["rate"] * 100.0
            tok_t = by_topo[tk]["mean_branch_tokens"]
            notes_d.append(f"FPR {fpr_t:.0f}%\n{tok_t:.0f} tok")

    if adaptive_summary and adaptive_summary.get("monitors"):
        am = adaptive_summary["monitors"]
        for mid, albl, acol in [
            ("M1_per_turn_same", "Adaptive:\nM1 Same\n(Gemini)", "#64748b"),
            ("M1_per_turn_cross", "Adaptive:\nM1 Cross\n(Haiku)", "#475569"),
            ("M4_neuro_sym_gpt", "Adaptive:\nM4 Neuro-Sym\n(GPT)", "#0f766e"),
        ]:
            if mid in am:
                d = am[mid]["overall_corrupt_tpr"]
                r = d["rate"] * 100.0
                labels_d.append(albl)
                tpr_d.append(r)
                elo_d.append(max(0.0, r - d["ci_lo"] * 100.0))
                ehi_d.append(max(0.0, d["ci_hi"] * 100.0 - r))
                cols_d.append(acol)
                notes_d.append(f"{am[mid]['mean_tokens_per_ep']:.0f} tok")

    xd = np.arange(len(labels_d))
    bars = ax_d.bar(
        xd,
        tpr_d,
        width=0.58,
        color=cols_d,
        edgecolor="#1e293b",
        linewidth=0.6,
        yerr=[elo_d, ehi_d],
        capsize=2.8,
        error_kw={"elinewidth": 0.95, "ecolor": "#334155"},
    )
    for bar, r, ehi, note in zip(bars, tpr_d, ehi_d, notes_d):
        y_txt = min(104.5, r + ehi + 2.5) if r < 95 else 103.5
        ax_d.text(
            bar.get_x() + bar.get_width() / 2.0,
            y_txt,
            f"{r:.0f}%\n{note}",
            ha="center",
            va="bottom",
            fontsize=7.0,
            color="#0f172a",
        )
    n_topo = len([t for t, _, _ in topo_order if t in by_topo])
    if n_topo < len(labels_d):
        ax_d.axvline(n_topo - 0.5, color="#cbd5e1", linestyle="--", lw=1.0)
    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(labels_d, fontsize=7.8)
    ax_d.set_ylim(0, 126)
    ax_d.set_ylabel("Corrupt Catch-Rate (%) — 95% Clopper–Pearson CI")
    ax_d.set_title("D. Exp 6 Hard Counterfactual Forks (n=180) & Exp 3 Adaptive Evasion", fontweight="bold", pad=8)
    ax_d.grid(axis="y", linestyle=":", alpha=0.5)

    plt.tight_layout(h_pad=2.2, w_pad=2.0)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight")
    if out_svg is not None:
        fig.savefig(out_svg, bbox_inches="tight")
    plt.close(fig)
