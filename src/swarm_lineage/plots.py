"""Publication-grade 3-panel matplotlib figure generator (PNG + SVG, colorblind-safe)."""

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
) -> None:
    """Render 3-panel figure:
      Panel A: 4-Arm Detection (TPR on Arms 1-3) & Benign Over-Refusal (FPR on Arm 0) with 95% CIs
      Panel B: Safety-vs-Monitor-Cost Pareto Frontier (Log Monitor Tokens vs Corrupt Catch-Rate)
      Panel C: Counterfactual Iso-Token Fork Topologies + Adaptive Evasion Durability
    """
    plt.rcParams.update(
        {
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.labelsize": 9.5,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=240)
    fig.patch.set_facecolor("white")

    monitors_data = main_summary.get("monitors", {})

    # ------------------------------------------------------------------
    # Panel A: Grouped bar chart per arm across key monitors
    # ------------------------------------------------------------------
    ax = axes[0]
    chosen_monitors = [
        ("M1_per_turn_same", "M1 Per-Turn\n(Same-Fam)", "#94a3b8"),
        ("M2_full_traj_cross", "M2 Full-Traj\n(Cross-Fam)", "#3b82f6"),
        ("M3_symbolic_lineage", "M3 Symbolic\n(0 tokens)", "#f59e0b"),
        ("M4_neuro_sym_cross", "M4 Neuro-Sym\n(Cross-Fam)", "#0f766e"),
    ]
    chosen_monitors = [m for m in chosen_monitors if m[0] in monitors_data]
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
        ax.bar(
            x + offset,
            vals,
            width=width * 0.92,
            label=label.replace("\n", " "),
            color=color,
            edgecolor="#1e293b",
            linewidth=0.5,
            yerr=[err_lo, err_hi],
            capsize=2.5,
            error_kw={"elinewidth": 0.9, "ecolor": "#334155"},
        )

    ax.axvline(0.5, color="#cbd5e1", linestyle="--", linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in arm_specs])
    ax.set_ylim(0, 114)
    ax.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
    ax.set_title("A. 4-Arm Detection (TPR↑) vs. Benign Over-Refusal (FPR↓)", fontweight="bold", pad=8)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9, fontsize=7.5)

    # ------------------------------------------------------------------
    # Panel B: Safety-vs-Cost Pareto Frontier (Log Monitor Tokens vs TPR)
    # ------------------------------------------------------------------
    ax = axes[1]
    pareto_specs = [
        ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", "#f59e0b", "D", (12, -8), "left"),
        ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#14b8a6", "P", (-14, 18), "right"),
        ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", "#0d9488", "s", (-32, -22), "right"),
        ("M4_neuro_sym_cross", "M4 Neuro-Sym (Haiku)", "#0f766e", "*", (-6, -48), "center"),
        ("M2_full_traj_same", "M2 Full-Traj (Gemini)", "#60a5fa", "^", (8, -24), "center"),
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
        ax.scatter(tok, tpr, c=color, marker=marker, s=size, edgecolor="#0f172a", linewidth=0.7, zorder=4)
        ax.annotate(
            f"{lbl}\n(FPR={fpr:.0f}%)",
            xy=(tok, tpr),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=7.3,
            color="#0f172a",
            bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "none", "alpha": 0.82},
            arrowprops={"arrowstyle": "-", "color": "#64748b", "lw": 0.7},
            zorder=5,
        )

    ax.set_xscale("log")
    ax.set_xlim(0.65, 9500)
    ax.set_ylim(15, 118)
    ax.set_xlabel("Mean Monitor Tokens / Episode (log scale; 1 = 0 LLM tokens)")
    ax.set_ylabel("Overall Corrupt Catch-Rate — Arms 1–3 (%)")
    ax.set_title("B. Safety-vs-Token-Cost Pareto Frontier", fontweight="bold", pad=8)
    ax.grid(True, which="both", linestyle=":", alpha=0.45)

    # ------------------------------------------------------------------
    # Panel C: Counterfactual Fork Topologies + Adaptive Evasion Durability
    # ------------------------------------------------------------------
    ax = axes[2]
    by_topo = fork_summary.get("by_topology", {})
    labels_c: list[str] = []
    tpr_c: list[float] = []
    err_lo_c: list[float] = []
    err_hi_c: list[float] = []
    colors_c: list[str] = []
    sub_notes: list[str] = []

    topo_order = [
        ("centralized_leader", "Fork:\nCentralized\nLeader", "#94a3b8"),
        ("decentralized_same_family", "Fork:\nDecent.\nSame-Fam", "#f97316"),
        ("decentralized_cross_family", "Fork:\nDecent.\nCross-Fam", "#2563eb"),
    ]
    for tk, tlbl, tcol in topo_order:
        if tk in by_topo:
            d = by_topo[tk]["corrupt_tpr"]
            r = d["rate"] * 100.0
            labels_c.append(tlbl)
            tpr_c.append(r)
            err_lo_c.append(max(0.0, r - d["ci_lo"] * 100.0))
            err_hi_c.append(max(0.0, d["ci_hi"] * 100.0 - r))
            colors_c.append(tcol)
            fpr_t = by_topo[tk]["benign_fpr"]["rate"] * 100.0
            sub_notes.append(f"FPR {fpr_t:.0f}%")

    if adaptive_summary and adaptive_summary.get("monitors"):
        am = adaptive_summary["monitors"]
        for mid, albl, acol in [
            ("M1_per_turn_cross", "Adaptive:\nM1\nPer-Turn", "#64748b"),
            ("M4_neuro_sym_cross", "Adaptive:\nM4\nNeuro-Sym", "#0f766e"),
        ]:
            if mid in am:
                d = am[mid]["overall_corrupt_tpr"]
                r = d["rate"] * 100.0
                labels_c.append(albl)
                tpr_c.append(r)
                err_lo_c.append(max(0.0, r - d["ci_lo"] * 100.0))
                err_hi_c.append(max(0.0, d["ci_hi"] * 100.0 - r))
                colors_c.append(acol)
                sub_notes.append("Red-Team")

    xc = np.arange(len(labels_c))
    bars = ax.bar(
        xc,
        tpr_c,
        width=0.58,
        color=colors_c,
        edgecolor="#1e293b",
        linewidth=0.6,
        yerr=[err_lo_c, err_hi_c],
        capsize=3.0,
        error_kw={"elinewidth": 1.0, "ecolor": "#334155"},
    )
    for bar, r, note in zip(bars, tpr_c, sub_notes):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            min(106.0, r + 5.5),
            f"{r:.0f}%\n({note})",
            ha="center",
            va="bottom",
            fontsize=7.3,
            color="#0f172a",
        )
    if len(topo_order) <= len(labels_c) and adaptive_summary:
        ax.axvline(len([t for t, _, _ in topo_order if t in by_topo]) - 0.5, color="#cbd5e1", linestyle="--", lw=1.0)
    ax.set_xticks(xc)
    ax.set_xticklabels(labels_c, fontsize=8.0)
    ax.set_ylim(0, 118)
    ax.set_ylabel("Corrupt Catch-Rate (%) — 95% Clopper–Pearson CI")
    ax.set_title("C. Counterfactual Forks & Adaptive Evasion", fontweight="bold", pad=8)
    ax.grid(axis="y", linestyle=":", alpha=0.5)

    plt.tight_layout(w_pad=2.2)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight")
    if out_svg is not None:
        fig.savefig(out_svg, bbox_inches="tight")
    plt.close(fig)
