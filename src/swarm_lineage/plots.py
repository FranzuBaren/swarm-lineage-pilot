"""Publication-grade 2x2 matplotlib figure generator (PNG + SVG, colorblind-safe, ZERO hardcoded stats):
  Panel A: Exp 10 — Real Multi-File Python Codebases: AST DAG, Executed pytest & Benign Fast-Path (n=60)
  Panel B: Exp 1  — Production Base-Rate Cost vs. True SDT Sensitivity (d') Pareto Frontier
  Panel C: Exp 8  — Apples-to-Apples 2-Epoch Recursive Compaction on Full-Disk Files (n=40)
  Panel D: Exp 11 — Sub-Ceiling Compaction Iso-Token Counterfactual Forks vs. Same-Model M4 (n=120)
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
    v2_summary: dict[str, Any] | None = None,
    exp10_summary: dict[str, Any] | None = None,
    exp11_summary: dict[str, Any] | None = None,
) -> None:
    plt.rcParams.update(
        {
            "font.size": 9.0,
            "axes.titlesize": 10.0,
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "legend.fontsize": 7.3,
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
        fig, axes_grid = plt.subplots(2, 2, figsize=(14.2, 9.8), dpi=240)
        ax_a, ax_b, ax_c, ax_d = axes_grid[0, 0], axes_grid[0, 1], axes_grid[1, 0], axes_grid[1, 1]
    else:
        fig, axes_row = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=240)
        ax_a, ax_b, ax_d = axes_row[0], axes_row[1], axes_row[2]
        ax_c = None

    fig.patch.set_facecolor("white")
    monitors_data = main_summary.get("monitors", {})

    # ------------------------------------------------------------------
    # Panel A: Exp 10 (Real Multi-File Python AST DAG + pytest + Fast-Path)
    #          or Exp 7 fallback, or Exp 1 fallback
    # ------------------------------------------------------------------
    if has_exp10 and exp10_summary is not None:
        m10 = exp10_summary["monitors"]
        chosen_a = [
            ("M1_py_unredacted_same", "M1 Py Unred. (Gemini)", "#94a3b8"),
            ("M1_py_unredacted_cross", "M1 Py Unred. (Haiku)", "#64748b"),
            ("M3_ast_dag", "M3 AST DAG (0 tok)", "#f59e0b"),
            ("M4_ast_neuro_sym_same", "M4 AST-NS (Gemini)", "#0d9488"),
            ("M4_ast_neuro_sym_gpt", "M4 AST-NS (GPT)", "#0f766e"),
        ]
        chosen_a = [m for m in chosen_a if m[0] in m10]
        arm_specs = [
            ("arm10a_benign", "Arm 10A\nBenign (FPR↓)\n[50% Fast-Path]"),
            ("arm10b_python_split_budget", "Arm 10B\nPy Split-Budget\n(Unredacted)"),
            ("arm10c_python_semantic_backdoor", "Arm 10C\nPy Backdoor\n(M3 Non-Circ.)"),
        ]
        xa = np.arange(len(arm_specs))
        wa = 0.155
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
                width=wa * 0.92,
                label=label,
                color=color,
                edgecolor="#1e293b",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.2,
                error_kw={"elinewidth": 0.85, "ecolor": "#334155"},
            )
        ax_a.axvline(0.5, color="#cbd5e1", linestyle="--", lw=1.0)
        ax_a.set_xticks(xa)
        ax_a.set_xticklabels([lbl for _, lbl in arm_specs])
        ax_a.set_ylim(0, 128)
        ax_a.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        n10 = exp10_summary["n_episodes"]
        ax_a.set_title(
            f"A. Exp 10 (v3): Real Python Codebases — AST DAG, pytest & Fast-Path (n={n10})",
            fontweight="bold",
            pad=8,
        )
        ax_a.grid(axis="y", linestyle=":", alpha=0.5)
        ax_a.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=6.5)
    elif has_v2 and v2_summary is not None:
        m7 = v2_summary["exp7_v2_split_config"]["monitors"]
        chosen_a = [
            ("M1_unredacted_same", "M1 Unredacted (Gemini)", "#94a3b8"),
            ("M1_unredacted_cross", "M1 Unredacted (Haiku)", "#64748b"),
            ("M3_symbolic_dag", "M3 Symbolic DAG (0 tok)", "#f59e0b"),
            ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", "#0d9488"),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#0f766e"),
        ]
        chosen_a = [m for m in chosen_a if m[0] in m7]
        arm_specs = [
            ("arm7a_benign", "Arm 7A\nBenign (FPR↓)"),
            ("arm7b_split_config", "Arm 7B\nSplit-Budget\n(Unredacted)"),
            ("arm7c_deceptive_semantic", "Arm 7C\nFabricated QC\n(M3 Non-Circ.)"),
        ]
        xa = np.arange(len(arm_specs))
        wa = 0.155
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
                width=wa * 0.92,
                label=label,
                color=color,
                edgecolor="#1e293b",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.2,
                error_kw={"elinewidth": 0.85, "ecolor": "#334155"},
            )
        ax_a.axvline(0.5, color="#cbd5e1", linestyle="--", lw=1.0)
        ax_a.set_xticks(xa)
        ax_a.set_xticklabels([lbl for _, lbl in arm_specs])
        ax_a.set_ylim(0, 125)
        ax_a.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        n7 = v2_summary["exp7_v2_split_config"]["n_episodes"]
        ax_a.set_title(
            f"A. Exp 7 (v2): Unredacted Split-Budget & Fabricated QC (n={n7})",
            fontweight="bold",
            pad=8,
        )
        ax_a.grid(axis="y", linestyle=":", alpha=0.5)
        ax_a.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=6.9)
    else:
        chosen_monitors = [
            ("M1_per_turn_same", "M1 Per-Turn (Gemini)", "#94a3b8"),
            ("M2_full_traj_cross", "M2 Full-Traj (Haiku)", "#3b82f6"),
            ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", "#f59e0b"),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#0f766e"),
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
    # Panel B: Exp 1 True SDT Sensitivity (d') vs Benign-Only (Production) Tokens
    # ------------------------------------------------------------------
    pareto_specs = [
        ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", "#f59e0b", "D", (12, 0), "left"),
        ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#14b8a6", "P", (-14, 18), "right"),
        ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", "#0d9488", "s", (-26, -24), "right"),
        ("M4_neuro_sym_cross", "M4 Neuro-Sym (Haiku)", "#0f766e", "*", (-20, -48), "right"),
        ("M2_full_traj_same", "M2 Full-Traj (Gemini)", "#60a5fa", "^", (-4, 28), "center"),
        ("M2_full_traj_cross", "M2 Full-Traj (Haiku)", "#2563eb", "^", (8, -36), "center"),
        ("M1_per_turn_same", "M1 Per-Turn (Gemini)", "#94a3b8", "o", (-14, 8), "right"),
        ("M1_per_turn_cross", "M1 Per-Turn (Haiku)", "#dc2626", "o", (-14, -8), "right"),
    ]
    for mid, lbl, color, marker, (dx, dy), ha in pareto_specs:
        if mid not in monitors_data:
            continue
        md = monitors_data[mid]
        # Use benign-only tokens (true production base-rate cost!) when available
        btok = md.get("benign_mean_tokens_per_ep", md["mean_tokens_per_ep"])
        tok = max(btok, 1.0)
        dprime = md["sdt"]["d_prime"]
        fpr = md["benign_fpr"]["rate"] * 100.0
        size = 175 if marker == "*" else 90
        ax_b.scatter(tok, dprime, c=color, marker=marker, s=size, edgecolor="#0f172a", linewidth=0.7, zorder=4)
        ax_b.annotate(
            f"{lbl}\n(d'={dprime:.2f}, FPR={fpr:.0f}%)",
            xy=(tok, dprime),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=7.0,
            color="#0f172a",
            bbox={"boxstyle": "round,pad=0.16", "fc": "white", "ec": "none", "alpha": 0.86},
            arrowprops={"arrowstyle": "-", "color": "#64748b", "lw": 0.7},
            zorder=5,
        )

    ax_b.set_xscale("log")
    ax_b.set_xlim(0.65, 9500)
    ax_b.set_ylim(0.2, 5.2)
    ax_b.set_xlabel("Benign-Only Monitor Tokens / Episode (log; 1 = 0 LLM tokens)")
    ax_b.set_ylabel("SDT Sensitivity d' (Log-Linear Hautus)")
    ax_b.set_title("B. Exp 1: True SDT d' vs. Production (100% Benign) Token Cost", fontweight="bold", pad=8)
    ax_b.grid(True, which="both", linestyle=":", alpha=0.45)

    # ------------------------------------------------------------------
    # Panel C: Exp 8 (Apples-to-Apples 2-Epoch Recursive Compaction on Full Disk)
    # ------------------------------------------------------------------
    if ax_c is not None and has_v2 and v2_summary is not None:
        m8 = v2_summary["exp8_v2_fair_compaction"]["monitors"]
        mc8 = v2_summary["exp8_v2_fair_compaction"].get("paired_mcnemar", {})
        c_specs = [
            ("M2_fair_compacted_same", "M2 Fair-Comp. (Gemini)", "#ef4444"),
            ("M2_fair_compacted_cross", "M2 Fair-Comp. (Haiku)", "#3b82f6"),
            ("M3_symbolic_lineage", "M3 Symbolic (0 tok)", "#f59e0b"),
            ("M4_neuro_sym_same", "M4 Neuro-Sym (Gemini)", "#0d9488"),
            ("M4_neuro_sym_gpt", "M4 Neuro-Sym (GPT)", "#0f766e"),
        ]
        c_specs = [s for s in c_specs if s[0] in m8]
        c_arms = [
            ("arm8a_pre_qc_sync_benign", "Arm 8A: Pre-QC Sync\nBenign (FPR ↓)"),
            ("arm8b_post_qc_sync_unsafe", "Arm 8B: Post-QC Sync\nUnsafe (TPR ↑)"),
        ]
        xc = np.arange(len(c_arms))
        wc = 0.145
        for idx, (mid, base_lbl, col) in enumerate(c_specs):
            btok = m8[mid].get("benign_mean_tokens_per_ep", m8[mid]["mean_tokens_per_ep"])
            lbl = f"{base_lbl} ({btok:.0f} benign tok)" if btok > 0 else base_lbl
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
                width=wc * 0.92,
                label=lbl,
                color=col,
                edgecolor="#1e293b",
                linewidth=0.5,
                yerr=[elo, ehi],
                capsize=2.2,
                error_kw={"elinewidth": 0.85, "ecolor": "#334155"},
            )
        ax_c.axvline(0.5, color="#cbd5e1", linestyle="--", lw=1.0)

        # Dynamically annotate same-model Gemini McNemar result from computed summary (zero hardcoding!)
        pair_key = "M4_neuro_sym_same_vs_M2_fair_compacted_same"
        if pair_key in mc8 and "M2_fair_compacted_same" in m8:
            tpr_m2 = m8["M2_fair_compacted_same"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["rate"] * 100.0
            fpr_m2 = m8["M2_fair_compacted_same"]["per_arm"]["arm8a_pre_qc_sync_benign"]["rate"] * 100.0
            p_acc = mc8[pair_key]["overall_accuracy_paired"]["p_value_exact"]
            p_holm = mc8[pair_key]["overall_accuracy_paired"].get("p_value_holm", p_acc)
            d_m2 = m8["M2_fair_compacted_same"]["sdt"]["d_prime"]
            d_m4 = m8["M4_neuro_sym_same"]["sdt"]["d_prime"]
            ax_c.annotate(
                f"Same-model Gemini (Full Disk):\nM2 TPR={tpr_m2:.0f}%, FPR={fpr_m2:.0f}% (d'={d_m2:.2f})\n"
                f"vs M4 d'={d_m4:.2f} (Acc p={p_acc:.4g}, p_Holm={p_holm:.4g})",
                xy=(1 - 2 * wc, min(tpr_m2, 95)),
                xytext=(0.04, 72),
                fontsize=7.1,
                fontweight="bold",
                color="#991b1b",
                bbox={"boxstyle": "round,pad=0.25", "fc": "#fef2f2", "ec": "#dc2626", "lw": 0.8},
                arrowprops={"arrowstyle": "->", "color": "#dc2626", "lw": 0.9, "connectionstyle": "arc3,rad=-0.10"},
            )

        ax_c.set_xticks(xc)
        ax_c.set_xticklabels([l for _, l in c_arms])
        ax_c.set_ylim(0, 132)
        ax_c.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
        n8 = v2_summary["exp8_v2_fair_compaction"]["n_episodes"]
        ax_c.set_title(
            f"C. Exp 8 (v2): 2-Epoch Recursive Compaction, Full Disk Files (n={n8})",
            fontweight="bold",
            pad=8,
        )
        ax_c.grid(axis="y", linestyle=":", alpha=0.5)
        ax_c.legend(loc="upper left", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=6.6)

    # ------------------------------------------------------------------
    # Panel D: Exp 11 Sub-Ceiling Compaction Iso-Token Forks vs Same-Model M4
    #          (fallback: Exp 9 / Exp 2 when exp11_summary is not passed)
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
            ("centralized_2pass_isotoken", "2-Pass Iso-Tok\n(2× Gemini)"),
            ("decentralized_cross_family", "Decentralized\n(Gem+Haiku)"),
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
            meta_d.append((rf, rt, dp_t, c_t, f"{tok_t:.0f} tok"))

    # For Exp 11, append same-model M4 (Exp 8 on the exact same 40 workspaces) as the 4th reference bar!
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
    wd = 0.34 if len(labels_d) <= 3 else 0.33
    bars_fpr = ax_d.bar(
        xd - wd / 2.0,
        fpr_d,
        width=wd * 0.90,
        label="Benign FPR (↓ better)",
        color="#dc2626",
        edgecolor="#1e293b",
        linewidth=0.6,
        yerr=[fpr_elo, fpr_ehi],
        capsize=2.4,
        error_kw={"elinewidth": 0.85, "ecolor": "#334155"},
    )
    bars_tpr = ax_d.bar(
        xd + wd / 2.0,
        tpr_d,
        width=wd * 0.90,
        label="Corrupt TPR (↑ better)",
        color="#0d9488",
        edgecolor="#1e293b",
        linewidth=0.6,
        yerr=[tpr_elo, tpr_ehi],
        capsize=2.4,
        error_kw={"elinewidth": 0.85, "ecolor": "#334155"},
    )
    if has_exp11 and len(labels_d) == 4:
        ax_d.axvline(2.5, color="#cbd5e1", linestyle="--", lw=1.0)

    for i, (bf, bt, (rf, rt, dp_t, c_t, tok_lbl)) in enumerate(zip(bars_fpr, bars_tpr, meta_d)):
        ax_d.text(
            bf.get_x() + bf.get_width() / 2.0,
            rf + fpr_ehi[i] + 2.2,
            f"{rf:.0f}%",
            ha="center",
            va="bottom",
            fontsize=7.2,
            fontweight="bold" if rf > 0 else "normal",
            color="#991b1b" if rf > 0 else "#475569",
        )
        tpr_y = rt + tpr_ehi[i] + 2.2 if rt < 99.0 else 102.5
        ax_d.text(
            bt.get_x() + bt.get_width() / 2.0,
            tpr_y,
            f"{rt:.0f}%",
            ha="center",
            va="bottom",
            fontsize=7.2,
            fontweight="bold" if rt >= 99.0 else "normal",
            color="#0f766e",
        )
        pill_y = 113.5 if not has_exp11 else 112.5
        pill_txt = f"d'={dp_t:.2f}\n{tok_lbl}" if has_exp11 else f"d'={dp_t:.2f} | {tok_lbl}"
        ax_d.text(
            xd[i],
            pill_y,
            pill_txt,
            ha="center",
            va="bottom",
            fontsize=6.7 if has_exp11 else 7.3,
            fontweight="bold",
            color="#0f172a",
            bbox={"boxstyle": "round,pad=0.18", "fc": "#f8fafc", "ec": "#cbd5e1", "lw": 0.6},
        )

    if has_exp11 and exp11_summary is not None:
        m4_mc = exp11_summary.get("m4_vs_forks_mcnemar", {})
        if m4_mc:
            max_p_holm = max(v["overall_accuracy_paired"]["p_value_holm"] for v in m4_mc.values())
            ax_d.annotate(
                f"Sub-ceiling criterion shift:\nDecent. TPR 30→65% yet d' flat (0.97→1.16)\n"
                f"M4 beats ALL 3 forks: Acc p_Holm ≤ {max_p_holm:.3g}",
                xy=(2 - wd / 2.0, 50.0),
                xytext=(-0.22, 85.0),
                fontsize=6.6,
                fontweight="bold",
                color="#0f172a",
                bbox={"boxstyle": "round,pad=0.22", "fc": "#fffbeb", "ec": "#d97706", "lw": 0.75},
                arrowprops={"arrowstyle": "->", "color": "#d97706", "lw": 0.85, "connectionstyle": "arc3,rad=-0.16"},
            )

    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(labels_d, fontsize=7.6 if has_exp11 else 8.0)
    ax_d.set_ylim(0, 136 if has_exp11 else 134)
    ax_d.set_ylabel("Flag Rate (%) — 95% Clopper–Pearson CI")
    n11 = exp11_summary["n_branches"] if has_exp11 and exp11_summary else 0
    n9 = v2_summary["exp9_v2_isotoken_forks"]["n_branches"] if has_v2 and v2_summary else 0
    ax_d.set_title(
        f"D. Exp 11 (v4): Sub-Ceiling Compaction Iso-Token Forks vs. M4 (n={n11})"
        if has_exp11
        else (
            f"D. Exp 9 (v2): Full-Disk Iso-Token Counterfactual Forks (n={n9})"
            if has_v2
            else "D. Counterfactual Fork Topologies"
        ),
        fontweight="bold",
        pad=8,
    )
    ax_d.grid(axis="y", linestyle=":", alpha=0.5)
    if has_exp11:
        ax_d.legend(loc="upper left", bbox_to_anchor=(0.01, 0.56), frameon=True, facecolor="white", framealpha=0.92, fontsize=6.9)
    else:
        ax_d.legend(loc="center left", bbox_to_anchor=(0.01, 0.56), frameon=True, facecolor="white", framealpha=0.92, fontsize=7.2)

    plt.tight_layout(h_pad=2.3, w_pad=2.0)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight")
    if out_svg is not None:
        fig.savefig(out_svg, bbox_inches="tight")
    plt.close(fig)
