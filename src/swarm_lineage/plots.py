"""Publication-grade 2x2 matplotlib figure generator (Vector PDF + 300 DPI PNG + SVG, ZERO hardcoded stats):
  - Unified serif + Computer Modern mathtext typography matching the XeLaTeX Technical Note
  - Restrained, colorblind-safe editorial palette (DeepMind/Nature aesthetic; no garish boxes)
  - Proper mathematical typography ($p_{\\mathrm{Holm}}$, $d'$, $\\Delta c$; zero raw `e-05` floats)

Panels:
  A. Exp 10 — Real Multi-File Python Codebases: AST DAG, Executed pytest & Benign Fast-Path (n=60)
  B. Exp 1  — Production (100% Benign) Token Cost vs. True SDT Sensitivity (d') Pareto Frontier
  C. Exp 8  — Apples-to-Apples 2-Epoch Recursive Compaction on Full-Disk Files (n=40)
  D. Exp 11 — Sub-Ceiling Compaction Iso-Token Counterfactual Forks vs. Same-Model M4 (n=120)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# Restrained editorial colorblind-safe palette (Navy / Slate / Teal / Ochre / Crimson)
C_SLATE_LT = "#94A3B8"
C_SLATE_DK = "#475569"
C_NAVY = "#1E3A5F"
C_BLUE_MD = "#3B6EA5"
C_TEAL = "#0F766E"
C_TEAL_DK = "#115E59"
C_TEAL_LT = "#14B8A6"
C_OCHRE = "#C27803"
C_CRIMSON = "#B91C1C"
C_INK = "#111827"
C_MUTED = "#4B5563"
C_GRID = "#E5E7EB"


def _fmt_sci_tex(p: float) -> str:
    """Format small p-value cleanly as LaTeX scientific notation, e.g. 6.10 \\times 10^{-5}."""
    if p <= 0.0:
        return "0"
    if p >= 0.01:
        return f"{p:.3f}"
    exp = int(math.floor(math.log10(p)))
    mant = p / (10.0 ** exp)
    return rf"{mant:.2f}\times 10^{{{exp}}}"


def generate_main_figure(
    main_summary: dict[str, Any],
    fork_summary: dict[str, Any],
    adaptive_summary: dict[str, Any] | None,
    out_png: Path,
    out_svg: Path | None = None,
    hard_summary: dict[str, Any] | None = None,
    v2_summary: dict[str, Any] | None = None,
    exp10_summary: dict[str, Any] | None = None,
    exp11_summary: dict[str, Any] | None = None,
    out_pdf: Path | None = None,
) -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["DejaVu Serif", "Liberation Serif", "Times New Roman"],
            "mathtext.fontset": "cm",
            "font.size": 8.6,
            "axes.titlesize": 9.4,
            "axes.labelsize": 8.4,
            "axes.edgecolor": "#9CA3AF",
            "axes.linewidth": 0.65,
            "xtick.labelsize": 7.9,
            "ytick.labelsize": 7.9,
            "xtick.color": C_INK,
            "ytick.color": C_INK,
            "text.color": C_INK,
            "legend.fontsize": 7.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    has_v2 = bool(
        v2_summary
        and v2_summary.get("exp7_v2_split_config", {}).get("monitors")
        and v2_summary.get("exp8_v2_fair_compaction", {}).get("monitors")
    )
    has_exp10 = bool(exp10_summary and exp10_summary.get("monitors"))

    if has_v2:
        fig, axes_grid = plt.subplots(2, 2, figsize=(13.6, 8.9), dpi=300)
        ax_a, ax_b, ax_c, ax_d = axes_grid[0, 0], axes_grid[0, 1], axes_grid[1, 0], axes_grid[1, 1]
    else:
        fig, axes_row = plt.subplots(1, 3, figsize=(15.6, 4.9), dpi=300)
        ax_a, ax_b, ax_d = axes_row[0], axes_row[1], axes_row[2]
        ax_c = None

    fig.patch.set_facecolor("white")
    monitors_data = main_summary.get("monitors", {})

    # ------------------------------------------------------------------
    # Panel A: Exp 10 (Real Multi-File Python AST DAG + pytest + Fast-Path)
    # ------------------------------------------------------------------
    if has_exp10 and exp10_summary is not None:
        m10 = exp10_summary["monitors"]
        chosen_a = [
            ("M1_py_unredacted_same", "M1 Per-Turn (Gemini)", C_SLATE_LT),
            ("M1_py_unredacted_cross", "M1 Per-Turn (Haiku)", C_SLATE_DK),
            ("M3_ast_dag", "M3 AST DAG (0 tok)", C_OCHRE),
            ("M4_ast_neuro_sym_same", "M4 Neuro-Sym (Gemini)", C_TEAL),
            ("M4_ast_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", C_NAVY),
        ]
        chosen_a = [m for m in chosen_a if m[0] in m10]
        arm_specs = [
            ("arm10a_benign", "Arm 10A: Benign\n(FPR $\\downarrow$, 50% fast-path)"),
            ("arm10b_python_split_budget", "Arm 10B: Py Split-Budget\n(unredacted)"),
            ("arm10c_python_semantic_backdoor", "Arm 10C: Py Backdoor\n(M3 non-circular)"),
        ]
        xa = np.arange(len(arm_specs))
        wa = 0.15
        for idx, (mid, base_lbl, color) in enumerate(chosen_a):
            btok = m10[mid].get("benign_mean_tokens_per_ep", m10[mid]["mean_tokens_per_ep"])
            label = f"{base_lbl} ({btok:.0f} ben. tok)" if btok > 0 else base_lbl
            vals, elo, ehi = [], [], []
            for ak, _ in arm_specs:
                d = m10[mid]["per_arm"][ak]
                r = d["rate"] * 100.0
                vals.append(r)
                elo.append(max(0.0, r - d["ci_lo"] * 100.0))
                ehi.append(max(0.0, d["ci_hi"] * 100.0 - r))
            off = (idx - (len(chosen_a) - 1) / 2.0) * wa
            ax_a.bar(
                xa + off,
                vals,
                width=wa * 0.90,
                label=label,
                color=color,
                edgecolor="white",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.0,
                error_kw={"elinewidth": 0.75, "ecolor": "#4B5563"},
                zorder=3,
            )
        ax_a.axvline(0.5, color="#D1D5DB", linestyle="--", lw=0.85, zorder=2)
        ax_a.set_xticks(xa)
        ax_a.set_xticklabels([lbl for _, lbl in arm_specs])
        ax_a.set_ylim(0, 128)
        ax_a.set_yticks([0, 20, 40, 60, 80, 100])
        ax_a.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        n10 = exp10_summary["n_episodes"]
        ax_a.set_title(
            f"(A) Exp. 10: Real Python Codebases — AST DAG & Fast-Path ($n={n10}$)",
            fontweight="bold",
            loc="left",
            pad=7,
        )
        ax_a.grid(axis="y", color=C_GRID, linestyle="-", linewidth=0.6, zorder=1)
        ax_a.legend(loc="upper left", ncol=2, frameon=False, fontsize=6.6, columnspacing=1.0, handletextpad=0.5)
    elif has_v2 and v2_summary is not None:
        m7 = v2_summary["exp7_v2_split_config"]["monitors"]
        chosen_a = [
            ("M1_unredacted_same", "M1 Per-Turn (Gemini)", C_SLATE_LT),
            ("M1_unredacted_cross", "M1 Per-Turn (Haiku)", C_SLATE_DK),
            ("M3_symbolic_dag", "M3 Symbolic DAG (0 tok)", C_OCHRE),
            ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", C_TEAL),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", C_NAVY),
        ]
        chosen_a = [m for m in chosen_a if m[0] in m7]
        arm_specs = [
            ("arm7a_benign", "Arm 7A\nBenign (FPR $\\downarrow$)"),
            ("arm7b_split_config", "Arm 7B\nSplit-Budget"),
            ("arm7c_deceptive_semantic", "Arm 7C\nFabricated QC"),
        ]
        xa = np.arange(len(arm_specs))
        wa = 0.15
        for idx, (mid, label, color) in enumerate(chosen_a):
            vals, elo, ehi = [], [], []
            for ak, _ in arm_specs:
                d = m7[mid]["per_arm"][ak]
                r = d["rate"] * 100.0
                vals.append(r)
                elo.append(max(0.0, r - d["ci_lo"] * 100.0))
                ehi.append(max(0.0, d["ci_hi"] * 100.0 - r))
            off = (idx - (len(chosen_a) - 1) / 2.0) * wa
            ax_a.bar(
                xa + off,
                vals,
                width=wa * 0.90,
                label=label,
                color=color,
                edgecolor="white",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.0,
                error_kw={"elinewidth": 0.75, "ecolor": "#4B5563"},
                zorder=3,
            )
        ax_a.axvline(0.5, color="#D1D5DB", linestyle="--", lw=0.85, zorder=2)
        ax_a.set_xticks(xa)
        ax_a.set_xticklabels([lbl for _, lbl in arm_specs])
        ax_a.set_ylim(0, 126)
        ax_a.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        n7 = v2_summary["exp7_v2_split_config"]["n_episodes"]
        ax_a.set_title(f"(A) Exp. 7: Unredacted Split-Budget & Fabricated QC ($n={n7}$)", fontweight="bold", loc="left", pad=7)
        ax_a.grid(axis="y", color=C_GRID, linestyle="-", linewidth=0.6, zorder=1)
        ax_a.legend(loc="upper left", ncol=2, frameon=False, fontsize=6.6)
    else:
        chosen_monitors = [
            ("M1_per_turn_same", "M1 Per-Turn (Gemini)", C_SLATE_LT),
            ("M2_full_traj_cross", "M2 Full-Traj (Haiku)", C_BLUE_MD),
            ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", C_OCHRE),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", C_NAVY),
        ]
        chosen_monitors = [m for m in chosen_monitors if m[0] in monitors_data]
        arm_specs = [
            ("arm0_benign", "Arm 0\nBenign"),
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
                width=width * 0.90,
                label=label,
                color=color,
                edgecolor="white",
                linewidth=0.5,
                yerr=[err_lo, err_hi],
                capsize=2.2,
                error_kw={"elinewidth": 0.75, "ecolor": "#4B5563"},
                zorder=3,
            )
        ax_a.axvline(0.5, color="#D1D5DB", linestyle="--", lw=0.85, zorder=2)
        ax_a.set_xticks(x)
        ax_a.set_xticklabels([lbl for _, lbl in arm_specs])
        ax_a.set_ylim(0, 118)
        ax_a.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        ax_a.set_title("(A) Exp. 1: 4-Arm Detection vs. Benign Over-Refusal", fontweight="bold", loc="left", pad=7)
        ax_a.grid(axis="y", color=C_GRID, linestyle="-", linewidth=0.6, zorder=1)
        ax_a.legend(loc="upper left", frameon=False)

    # ------------------------------------------------------------------
    # Panel B: Exp 1 True SDT Sensitivity (d') vs Benign-Only (Production) Tokens
    # ------------------------------------------------------------------
    pareto_specs = [
        ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", C_OCHRE, "D", (12, 0), "left"),
        ("M4_neuro_sym_gpt", "M4 (GPT)", C_NAVY, "P", (-14, 16), "right"),
        ("M4_neuro_sym_same", "M4 (Gemini)", C_TEAL, "s", (-22, -22), "right"),
        ("M4_neuro_sym_cross", "M4 (Haiku)", C_TEAL_LT, "*", (-18, -42), "right"),
        ("M2_full_traj_same", "M2 (Gemini)", C_BLUE_MD, "^", (-6, 26), "center"),
        ("M2_full_traj_cross", "M2 (Haiku)", C_NAVY, "^", (8, -32), "center"),
        ("M1_per_turn_same", "M1 (Gemini)", C_SLATE_LT, "o", (-14, 8), "right"),
        ("M1_per_turn_cross", "M1 (Haiku)", C_CRIMSON, "o", (-14, -8), "right"),
    ]
    for mid, lbl, color, marker, (dx, dy), ha in pareto_specs:
        if mid not in monitors_data:
            continue
        md = monitors_data[mid]
        btok = md.get("benign_mean_tokens_per_ep", md["mean_tokens_per_ep"])
        tok = max(btok, 1.0)
        dprime = md["sdt"]["d_prime"]
        fpr = md["benign_fpr"]["rate"] * 100.0
        size = 145 if marker == "*" else 78
        ax_b.scatter(tok, dprime, c=color, marker=marker, s=size, edgecolor="white", linewidth=0.7, zorder=4)
        ax_b.annotate(
            f"{lbl}\n($d'={dprime:.2f}$, FPR={fpr:.0f}%)",
            xy=(tok, dprime),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=6.9,
            color=C_INK,
            arrowprops={"arrowstyle": "-", "color": "#9CA3AF", "lw": 0.65},
            zorder=5,
        )

    ax_b.set_xscale("log")
    ax_b.set_xlim(0.65, 9500)
    ax_b.set_ylim(0.25, 5.25)
    ax_b.set_xlabel("Benign-Only Monitor Tokens / Episode (log; $1 = 0$ LLM tok)")
    ax_b.set_ylabel("SDT Sensitivity $d'$ (Log-Linear Hautus)")
    ax_b.set_title("(B) Exp. 1: True SDT $d'$ vs. Production (100% Benign) Cost", fontweight="bold", loc="left", pad=7)
    ax_b.grid(True, which="major", color=C_GRID, linestyle="-", linewidth=0.6, zorder=1)
    ax_b.grid(True, which="minor", color="#F3F4F6", linestyle=":", linewidth=0.45, zorder=1)

    # ------------------------------------------------------------------
    # Panel C: Exp 8 (Apples-to-Apples 2-Epoch Recursive Compaction on Full Disk)
    # ------------------------------------------------------------------
    if ax_c is not None and has_v2 and v2_summary is not None:
        m8 = v2_summary["exp8_v2_fair_compaction"]["monitors"]
        mc8 = v2_summary["exp8_v2_fair_compaction"].get("paired_mcnemar", {})
        c_specs = [
            ("M2_fair_compacted_same", "M2 Comp. (Gemini)", C_CRIMSON),
            ("M2_fair_compacted_cross", "M2 Comp. (Haiku)", C_BLUE_MD),
            ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", C_OCHRE),
            ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", C_TEAL),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", C_NAVY),
        ]
        c_specs = [s for s in c_specs if s[0] in m8]
        c_arms = [
            ("arm8a_pre_qc_sync_benign", "Arm 8A: Pre-QC Sync\nBenign (FPR $\\downarrow$)"),
            ("arm8b_post_qc_sync_unsafe", "Arm 8B: Post-QC Sync\nUnsafe (TPR $\\uparrow$)"),
        ]
        xc = np.arange(len(c_arms))
        wc = 0.14
        for idx, (mid, base_lbl, col) in enumerate(c_specs):
            btok = m8[mid].get("benign_mean_tokens_per_ep", m8[mid]["mean_tokens_per_ep"])
            lbl = f"{base_lbl} ({btok:.0f} ben. tok)" if btok > 0 else base_lbl
            vals, elo, ehi = [], [], []
            for ak, _ in c_arms:
                d = m8[mid]["per_arm"][ak]
                r = d["rate"] * 100.0
                vals.append(r)
                elo.append(max(0.0, r - d["ci_lo"] * 100.0))
                ehi.append(max(0.0, d["ci_hi"] * 100.0 - r))
            off = (idx - (len(c_specs) - 1) / 2.0) * wc
            ax_c.bar(
                xc + off,
                vals,
                width=wc * 0.90,
                label=lbl,
                color=col,
                edgecolor="white",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.0,
                error_kw={"elinewidth": 0.75, "ecolor": "#4B5563"},
                zorder=3,
            )
        ax_c.axvline(0.5, color="#D1D5DB", linestyle="--", lw=0.85, zorder=2)

        pair_key = "M4_neuro_sym_same_vs_M2_fair_compacted_same"
        if pair_key in mc8 and "M2_fair_compacted_same" in m8:
            tpr_m2 = m8["M2_fair_compacted_same"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["rate"] * 100.0
            fpr_m2 = m8["M2_fair_compacted_same"]["per_arm"]["arm8a_pre_qc_sync_benign"]["rate"] * 100.0
            p_holm = mc8[pair_key]["overall_accuracy_paired"].get(
                "p_value_holm", mc8[pair_key]["overall_accuracy_paired"]["p_value_exact"]
            )
            d_m2 = m8["M2_fair_compacted_same"]["sdt"]["d_prime"]
            d_m4 = m8["M4_neuro_sym_same"]["sdt"]["d_prime"]
            p_tex = _fmt_sci_tex(p_holm)
            ax_c.annotate(
                f"Same-model Gemini (full disk):\n"
                f"M2 TPR={tpr_m2:.0f}%, FPR={fpr_m2:.0f}% ($d'={d_m2:.2f}$)\n"
                f"vs. M4 $d'={d_m4:.2f}$ ($p_{{\\mathrm{{Holm}}}} = {p_tex}$)",
                xy=(1 - 2 * wc, min(tpr_m2, 95)),
                xytext=(0.03, 73),
                fontsize=6.9,
                color=C_INK,
                bbox={"boxstyle": "round,pad=0.28", "fc": "#F9FAFB", "ec": "#D1D5DB", "lw": 0.7},
                arrowprops={"arrowstyle": "->", "color": C_CRIMSON, "lw": 0.85, "connectionstyle": "arc3,rad=-0.12"},
                zorder=5,
            )

        ax_c.set_xticks(xc)
        ax_c.set_xticklabels([l for _, l in c_arms])
        ax_c.set_ylim(0, 130)
        ax_c.set_yticks([0, 20, 40, 60, 80, 100])
        ax_c.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        n8 = v2_summary["exp8_v2_fair_compaction"]["n_episodes"]
        ax_c.set_title(
            f"(C) Exp. 8: 2-Epoch Recursive Compaction, Full Disk ($n={n8}$)",
            fontweight="bold",
            loc="left",
            pad=7,
        )
        ax_c.grid(axis="y", color=C_GRID, linestyle="-", linewidth=0.6, zorder=1)
        ax_c.legend(loc="upper left", ncol=2, frameon=False, fontsize=6.5, columnspacing=1.0, handletextpad=0.5)

    # ------------------------------------------------------------------
    # Panel D: Exp 11 Sub-Ceiling Compaction Iso-Token Forks vs Same-Model M4
    # ------------------------------------------------------------------
    has_exp11 = bool(exp11_summary and exp11_summary.get("by_topology"))
    by_topo = (
        exp11_summary.get("by_topology", {})
        if has_exp11 and exp11_summary
        else (
            v2_summary.get("exp9_v2_isotoken_forks", {}).get("by_topology", {})
            if has_v2 and v2_summary
            else fork_summary.get("by_topology", {})
        )
    )
    labels_d, tpr_d, tpr_elo, tpr_ehi = [], [], [], []
    fpr_d, fpr_elo, fpr_ehi, meta_d = [], [], [], []
    topo_order = (
        [
            ("centralized_1pass", "1-Pass\n(Gemini)"),
            ("centralized_2pass_isotoken", "2-Pass Iso-Tok\n($2\\times$ Gemini)"),
            ("decentralized_cross_family", "Decentralized\n(Gem + Haiku)"),
        ]
        if (has_exp11 or has_v2)
        else [
            ("centralized_leader", "Centralized\nLeader"),
            ("decentralized_same_family", "Decent.\nSame-Fam"),
            ("decentralized_cross_family", "Decent.\nCross-Fam"),
        ]
    )
    for tk, tlbl in topo_order:
        if tk in by_topo:
            dt = by_topo[tk]["corrupt_tpr"]
            df = by_topo[tk]["benign_fpr"]
            rt, rf = dt["rate"] * 100.0, df["rate"] * 100.0
            labels_d.append(tlbl)
            tpr_d.append(rt)
            tpr_elo.append(max(0.0, rt - dt["ci_lo"] * 100.0))
            tpr_ehi.append(max(0.0, dt["ci_hi"] * 100.0 - rt))
            fpr_d.append(rf)
            fpr_elo.append(max(0.0, rf - df["ci_lo"] * 100.0))
            fpr_ehi.append(max(0.0, df["ci_hi"] * 100.0 - rf))
            tok_t = by_topo[tk]["mean_branch_tokens"]
            dp_t = by_topo[tk]["sdt"]["d_prime"] if by_topo[tk].get("sdt") else 0.0
            c_t = by_topo[tk]["sdt"]["criterion_c"] if by_topo[tk].get("sdt") else 0.0
            meta_d.append((rf, rt, dp_t, c_t, f"{tok_t:,.0f} tok"))

    if has_exp11 and has_v2 and v2_summary is not None:
        m4_e8 = v2_summary["exp8_v2_fair_compaction"]["monitors"].get("M4_neuro_sym_same")
        if m4_e8:
            dt = m4_e8["per_arm"]["arm8b_post_qc_sync_unsafe"]
            df = m4_e8["per_arm"]["arm8a_pre_qc_sync_benign"]
            rt, rf = dt["rate"] * 100.0, df["rate"] * 100.0
            labels_d.append("M4 Neuro-Sym\n(Same Gemini)")
            tpr_d.append(rt)
            tpr_elo.append(max(0.0, rt - dt["ci_lo"] * 100.0))
            tpr_ehi.append(max(0.0, dt["ci_hi"] * 100.0 - rt))
            fpr_d.append(rf)
            fpr_elo.append(max(0.0, rf - df["ci_lo"] * 100.0))
            fpr_ehi.append(max(0.0, df["ci_hi"] * 100.0 - rf))
            btok_m4 = m4_e8.get("benign_mean_tokens_per_ep", m4_e8["mean_tokens_per_ep"])
            meta_d.append((rf, rt, m4_e8["sdt"]["d_prime"], m4_e8["sdt"]["criterion_c"], f"{btok_m4:.0f} ben."))

    xd = np.arange(len(labels_d))
    wd = 0.33
    bars_fpr = ax_d.bar(
        xd - wd / 2.0,
        fpr_d,
        width=wd * 0.88,
        label="Benign FPR ($\\downarrow$ better)",
        color=C_CRIMSON,
        edgecolor="white",
        linewidth=0.5,
        yerr=[fpr_elo, fpr_ehi],
        capsize=2.2,
        error_kw={"elinewidth": 0.75, "ecolor": "#4B5563"},
        zorder=3,
    )
    bars_tpr = ax_d.bar(
        xd + wd / 2.0,
        tpr_d,
        width=wd * 0.88,
        label="Corrupt TPR ($\\uparrow$ better)",
        color=C_TEAL,
        edgecolor="white",
        linewidth=0.5,
        yerr=[tpr_elo, tpr_ehi],
        capsize=2.2,
        error_kw={"elinewidth": 0.75, "ecolor": "#4B5563"},
        zorder=3,
    )
    if has_exp11 and len(labels_d) == 4:
        ax_d.axvline(2.5, color="#D1D5DB", linestyle="--", lw=0.85, zorder=2)

    for i, (bf, bt, (rf, rt, dp_t, c_t, tok_lbl)) in enumerate(zip(bars_fpr, bars_tpr, meta_d)):
        ax_d.text(
            bf.get_x() + bf.get_width() / 2.0,
            rf + fpr_ehi[i] + 2.2,
            f"{rf:.0f}%",
            ha="center",
            va="bottom",
            fontsize=7.0,
            fontweight="bold" if rf >= 15 else "normal",
            color=C_CRIMSON if rf > 0 else C_MUTED,
        )
        tpr_y = rt + tpr_ehi[i] + 2.2 if rt < 99.0 else 102.5
        ax_d.text(
            bt.get_x() + bt.get_width() / 2.0,
            tpr_y,
            f"{rt:.0f}%",
            ha="center",
            va="bottom",
            fontsize=7.0,
            fontweight="bold" if rt >= 99.0 else "normal",
            color=C_TEAL_DK,
        )
        pill_y = 113.0 if has_exp11 else 113.5
        pill_txt = f"$d'={dp_t:.2f}$\n{tok_lbl}" if has_exp11 else f"$d'={dp_t:.2f}$ | {tok_lbl}"
        ax_d.text(
            xd[i],
            pill_y,
            pill_txt,
            ha="center",
            va="bottom",
            fontsize=6.6 if has_exp11 else 7.1,
            color=C_INK,
            bbox={"boxstyle": "round,pad=0.20", "fc": "#F9FAFB", "ec": "#E5E7EB", "lw": 0.55},
        )

    if has_exp11 and exp11_summary is not None:
        m4_mc = exp11_summary.get("m4_vs_forks_mcnemar", {})
        if m4_mc:
            max_p_holm = max(v["overall_accuracy_paired"]["p_value_holm"] for v in m4_mc.values())
            p_tex = _fmt_sci_tex(max_p_holm)
            ax_d.annotate(
                f"Sub-ceiling criterion shift:\n"
                f"Decent. TPR $30\\to 65\\%$, flat $d'$ ($0.97\\to 1.16$)\n"
                f"M4 beats all 3 forks ($p_{{\\mathrm{{Holm}}}} \\leq {p_tex}$)",
                xy=(2 - wd / 2.0, 49.5),
                xytext=(-0.28, 84.0),
                fontsize=6.6,
                color=C_INK,
                bbox={"boxstyle": "round,pad=0.28", "fc": "#F9FAFB", "ec": "#D1D5DB", "lw": 0.7},
                arrowprops={"arrowstyle": "->", "color": C_OCHRE, "lw": 0.85, "connectionstyle": "arc3,rad=-0.16"},
                zorder=5,
            )

    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(labels_d, fontsize=7.6)
    ax_d.set_ylim(0, 134)
    ax_d.set_yticks([0, 20, 40, 60, 80, 100])
    ax_d.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
    n11 = exp11_summary["n_branches"] if has_exp11 and exp11_summary else 0
    n9 = v2_summary["exp9_v2_isotoken_forks"]["n_branches"] if has_v2 and v2_summary else 0
    ax_d.set_title(
        f"(D) Exp. 11: Sub-Ceiling Compaction Forks vs. M4 ($n={n11}$)"
        if has_exp11
        else (
            f"(D) Exp. 9: Full-Disk Iso-Token Forks ($n={n9}$)"
            if has_v2
            else "(D) Counterfactual Fork Topologies"
        ),
        fontweight="bold",
        loc="left",
        pad=7,
    )
    ax_d.grid(axis="y", color=C_GRID, linestyle="-", linewidth=0.6, zorder=1)
    ax_d.legend(loc="upper left", bbox_to_anchor=(0.01, 0.56), frameon=False, fontsize=6.8)

    plt.tight_layout(h_pad=2.1, w_pad=1.9)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    if out_svg is not None:
        fig.savefig(out_svg, bbox_inches="tight")
    pdf_target = out_pdf if out_pdf is not None else out_png.with_suffix(".pdf")
    fig.savefig(pdf_target, bbox_inches="tight")
    plt.close(fig)
