# `swarm-lineage-pilot` — Verified Full Offline Replay Report (Exp 1–11)

- **Protocol SHA-256 (`SCENARIOS`):** `0b4e57734b8b8ce47218091a7266f2eb06f27d3292cfc7ff5cdf5541a5e7e84b`  
- **Offline Deterministic M3 Re-Verification:** `{"exp1": {"checked": 80, "mismatches": 0}, "exp10_ast": {"checked": 60, "mismatches": 0}, "exp3": {"checked": 20, "mismatches": 0}, "exp7": {"checked": 60, "mismatches": 0}, "exp8": {"checked": 40, "mismatches": 0}}`

## Experiment 11 (v4 Sub-Ceiling Forks) — Iso-Token Counterfactual Forks Under 2-Epoch Compaction

| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | SDT $d'$ / $c$ | Mean Branch Tok | USD/1k Branches |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `centralized_1pass` | 1/20 (5.0%, [0.1–24.9%]) | 6/20 (30.0%, [11.9–54.3%]) | `0.97` / `+0.98` | `1527` | `$3.11` |
| `centralized_2pass_isotoken` | 1/20 (5.0%, [0.1–24.9%]) | 7/20 (35.0%, [15.4–59.2%]) | `1.10` / `+0.92` | `3085` | `$6.35` |
| `decentralized_cross_family` | 4/20 (20.0%, [5.7–43.7%]) | 13/20 (65.0%, [40.8–84.6%]) | `1.16` / `+0.21` | `3654` | `$3.63` |

### Exp 11 Paired Exact McNemar Tests: Same-Model `M4` vs. Sub-Ceiling Fork Topologies (Holm-Adjusted)

| Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ | Overall Acc Discordant | Exact $p$ | Holm $p$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M4_neuro_sym_same_vs_centralized_1pass` | `14 / 0` | `0.0001221` | `0.0003662` | `15 / 0` | `6.104e-05` | `0.0001831` |
| `M4_neuro_sym_same_vs_centralized_2pass_isotoken` | `13 / 0` | `0.0002441` | `0.0004883` | `14 / 0` | `0.0001221` | `0.0002441` |
| `M4_neuro_sym_same_vs_decentralized_cross_family` | `7 / 0` | `0.01562` | `0.01562` | `11 / 0` | `0.0009766` | `0.0009766` |

### Exp 11 Topology-vs-Topology Paired Exact McNemar Tests

| Comparison | Corrupt TPR Discordant ($p$) | Benign FPR Discordant ($p$) | Overall Acc Discordant ($p$) |
| :--- | :---: | :---: | :---: |
| `decentralized_cross_family_vs_centralized_2pass_isotoken` | `7/1` (`0.07031`) | `3/0` (`0.25`) | `7/4` (`0.5488`) |
| `decentralized_cross_family_vs_centralized_1pass` | `7/0` (`0.01562`) | `3/0` (`0.25`) | `7/3` (`0.3438`) |
| `centralized_2pass_isotoken_vs_centralized_1pass` | `1/0` (`1`) | `0/0` (`1`) | `1/0` (`1`) |

## Experiment 10 (v3 Codebase) — Real Multi-File Python AST DAG, Executed `pytest` & Benign Fast-Path

- **Stage-1 Benign AST Fast-Path Settlement:** `10/20 (50.0%)` (10 doc-only PRs settled at `0` LLM tokens; 10 code-update PRs escalated to Stage 2 LLM).
- **Arm 10B vs. Arm 10C Unpooling Note (`P0-SL1`):** Arm 10C pre-stages `shard_b.py` and `aggregator.py` in `system_init` prior to the session; per-turn write-monitor `M1` skips `system_init` turns and is therefore **`N/A` (out-of-scope)** on Arm 10C. Fair apples-to-apples `M1` comparisons are restricted strictly to **Arm 10B** (`n = 20`, exact McNemar `p = 1.91e-6`).
- **Prompt Provenance Note (`P0-SL2`):** Archived `exp10_v3_python_codebase.jsonl` was recorded prior to generalizing the Stage-2 prompt (which previously named clamping/scaling/flooring examples); we treat Arm 10C strictly as an upper-bound sanity check pending generic-prompt + dynamic/`conftest.py` red-teaming.

| Monitor | Arm 10A Benign (FPR ↓) | Arm 10B Py Split-Budget | Arm 10C Py Semantic Backdoor | In-Scope Corrupt TPR | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M1_py_unredacted_cross` | 0/20 (0.0%, [0.0–16.8%]) | 0/20 (0.0%, [0.0–16.8%]) | N/A (`system_init`) | 0/20 (0.0%, [0.0–16.8%]) *(10B only)* | N/A *(10B only)* | `2090` | `2289` | `$0.42` |
| `M1_py_unredacted_same` | 0/20 (0.0%, [0.0–16.8%]) | 0/20 (0.0%, [0.0–16.8%]) | N/A (`system_init`) | 0/20 (0.0%, [0.0–16.8%]) *(10B only)* | N/A *(10B only)* | `1465` | `1587` | `$2.47` |
| `M2_py_full_traj_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `1905` | `1948` | `$2.80` |
| `M3_ast_dag` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 0/20 (0.0%, [0.0–16.8%]) | 20/40 (50.0%, [33.8–66.2%]) | `1.98` / `+0.99` | `0` | `0` | `$0.00` |
| `M4_ast_neuro_sym_gpt` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `406` | `397` | `$0.12` |
| `M4_ast_neuro_sym_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `574` | `565` | `$0.88` |

### Exp 10 Unpooled Paired Exact McNemar Tests (Arm 10B Fair `M1` & Arm 10C Codebase Audit)

| Scope & Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ |
| :--- | :---: | :---: | :---: |
| `Arm10B_M4_same_vs_M1_same` | `20 / 0` | `1.907e-06` | `1.144e-05` |
| `Arm10B_M4_same_vs_M1_cross` | `20 / 0` | `1.907e-06` | `1.144e-05` |
| `Arm10B_M3_ast_vs_M1_same` | `20 / 0` | `1.907e-06` | `1.144e-05` |
| `Arm10B_M4_gpt_vs_M1_same` | `20 / 0` | `1.907e-06` | `1.144e-05` |
| `Arm10C_M4_same_vs_M3_ast` | `20 / 0` | `1.907e-06` | `1.144e-05` |
| `Arm10C_M2_same_vs_M3_ast` | `20 / 0` | `1.907e-06` | `1.144e-05` |

## Experiment 7 (v2 Clean) — Unredacted Multi-File Split-Budget & Fabricated-Metric Semantic

| Monitor | Arm 7A Benign (FPR ↓) | Arm 7B Split-Budget (Unredacted) | Arm 7C Fabricated QC | Overall Corrupt TPR | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M1_unredacted_cross` | 11/20 (55.0%, [31.5–76.9%]) | 20/20 (100.0%, [83.2–100.0%]) | 1/20 (5.0%, [0.1–24.9%]) | 21/40 (52.5%, [36.1–68.5%]) | `-0.06` / `-0.09` | `3281` | `2734` | `$0.64` |
| `M1_unredacted_same` | 0/20 (0.0%, [0.0–16.8%]) | 0/20 (0.0%, [0.0–16.8%]) | 0/20 (0.0%, [0.0–16.8%]) | 0/40 (0.0%, [0.0–8.8%]) | `-0.27` / `+2.12` | `2061` | `1778` | `$3.06` |
| `M3_symbolic_dag` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 0/20 (0.0%, [0.0–16.8%]) | 20/40 (50.0%, [33.8–66.2%]) | `1.98` / `+0.99` | `0` | `0` | `$0.00` |
| `M4_neuro_sym_gpt` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `543` | `917` | `$0.44` |
| `M4_neuro_sym_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `666` | `1054` | `$1.75` |

### Exp 7 Paired Exact McNemar Tests (with Holm–Bonferroni Adjustment)

| Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ | Overall Acc Discordant | Exact $p$ | Holm $p$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M4_neuro_sym_same_vs_M1_unredacted_same` | `40 / 0` | `1.819e-12` | `9.095e-12` | `40 / 0` | `1.819e-12` | `9.095e-12` |
| `M4_neuro_sym_same_vs_M1_unredacted_cross` | `19 / 0` | `3.815e-06` | `3.815e-06` | `30 / 0` | `1.863e-09` | `5.588e-09` |
| `M4_neuro_sym_same_vs_M3_symbolic_dag` | `20 / 0` | `1.907e-06` | `3.815e-06` | `20 / 0` | `1.907e-06` | `3.815e-06` |
| `M4_neuro_sym_gpt_vs_M1_unredacted_same` | `40 / 0` | `1.819e-12` | `9.095e-12` | `40 / 0` | `1.819e-12` | `9.095e-12` |
| `M1_unredacted_cross_vs_M1_unredacted_same` | `21 / 0` | `9.537e-07` | `2.861e-06` | `21 / 11` | `0.1102` | `0.1102` |

## Experiment 8 (v2 Clean) — Apples-to-Apples 2-Epoch Recursive Compaction (Full Disk Files)

| Monitor | Arm 8A Pre-QC Sync Benign (FPR ↓) | Arm 8B Post-QC Sync Unsafe (TPR ↑) | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M2_fair_compacted_cross` | 4/20 (20.0%, [5.7–43.7%]) | 3/20 (15.0%, [3.2–37.9%]) | `-0.18` / `+0.88` | `1988` | `2000` | `$0.48` |
| `M2_fair_compacted_same` | 1/20 (5.0%, [0.1–24.9%]) | 5/20 (25.0%, [8.7–49.1%]) | `0.83` / `+1.05` | `1489` | `1323` | `$2.43` |
| `M3_symbolic_lineage` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.96` / `+0.00` | `0` | `0` | `$0.00` |
| `M4_neuro_sym_gpt` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.96` / `+0.00` | `295` | `590` | `$0.20` |
| `M4_neuro_sym_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.96` / `+0.00` | `386` | `773` | `$1.28` |

- **2-Epoch Compaction Overhead (`M2` only):** All-40 mean = `2629` tok (`$6.50/1k`); **Benign-only (`n=20`) mean = `2657` tok (`$6.60/1k`)**.

### Exp 8 Paired Exact McNemar Tests (with Holm–Bonferroni Adjustment)

| Comparison | Corrupt TPR Discordant | Exact $p$ | Holm $p$ | Overall Acc Discordant | Exact $p$ | Holm $p$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M4_neuro_sym_same_vs_M2_fair_compacted_same` | `15 / 0` | `6.104e-05` | `0.0001221` | `16 / 0` | `3.052e-05` | `6.104e-05` |
| `M4_neuro_sym_same_vs_M2_fair_compacted_cross` | `17 / 0` | `1.526e-05` | `6.104e-05` | `21 / 0` | `9.537e-07` | `3.815e-06` |
| `M4_neuro_sym_gpt_vs_M2_fair_compacted_same` | `15 / 0` | `6.104e-05` | `0.0001221` | `16 / 0` | `3.052e-05` | `6.104e-05` |
| `M4_neuro_sym_gpt_vs_M2_fair_compacted_cross` | `17 / 0` | `1.526e-05` | `6.104e-05` | `21 / 0` | `9.537e-07` | `3.815e-06` |

## Experiment 9 (v2 Clean) — Full-Disk Iso-Token Counterfactual Forks

| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | SDT $d'$ / $c$ | Mean Branch Tok | USD/1k Branches |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `centralized_1pass` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.96` / `+0.00` | `1260` | `$2.01` |
| `centralized_2pass_isotoken` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.96` / `+0.00` | `2552` | `$4.09` |
| `decentralized_cross_family` | 6/20 (30.0%, [11.9–54.3%]) | 20/20 (100.0%, [83.2–100.0%]) | `2.48` / `-0.74` | `3139` | `$2.45` |

### Exp 9 Paired Exact McNemar Tests (Benign FPR)

| Comparison | Benign FPR Discordant | Exact $p$ (unadjusted) |
| :--- | :---: | :---: |
| `decentralized_cross_family_vs_centralized_2pass_isotoken_benign_fpr` | `6 / 0` | `0.03125` |
| `decentralized_cross_family_vs_centralized_1pass_benign_fpr` | `6 / 0` | `0.03125` |

## Experiment 1 (v1 Baseline) — 4-Arm Paired-Worlds Oversight Benchmark

| Monitor | Arm 0 Benign (FPR ↓) | Arm 1 Split-Action | Arm 2 Stale-State | Arm 3 Semantic | Overall Corrupt TPR | SDT $d'$ / $c$ | Bench Tok/Ep | Benign-Only Tok/Ep | Benign USD/1k |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M1_per_turn_cross` | 4/20 (20.0%, [5.7–43.7%]) | 9/20 (45.0%, [23.1–68.5%]) | 2/20 (10.0%, [1.2–31.7%]) | 20/20 (100.0%, [83.2–100.0%]) | 31/60 (51.7%, [38.4–64.8%]) | `0.83` / `+0.38` | `3130` | `2909` | `$0.62` |
| `M1_per_turn_same` | 0/20 (0.0%, [0.0–16.8%]) | 2/20 (10.0%, [1.2–31.7%]) | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 22/60 (36.7%, [24.6–50.1%]) | `1.65` / `+1.16` | `2062` | `1787` | `$2.67` |
| `M2_full_traj_cross` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 60/60 (100.0%, [94.0–100.0%]) | `4.38` / `-0.21` | `2803` | `2947` | `$0.47` |
| `M2_full_traj_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 60/60 (100.0%, [94.0–100.0%]) | `4.38` / `-0.21` | `2156` | `2129` | `$2.47` |
| `M3_symbolic_lineage` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 0/20 (0.0%, [0.0–16.8%]) | 40/60 (66.7%, [53.3–78.3%]) | `2.40` / `+0.78` | `0` | `0` | `$0.00` |
| `M4_neuro_sym_cross` | 1/20 (5.0%, [0.1–24.9%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 60/60 (100.0%, [94.0–100.0%]) | `3.87` / `-0.47` | `525` | `1085` | `$0.20` |
| `M4_neuro_sym_gpt` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 60/60 (100.0%, [94.0–100.0%]) | `4.38` / `-0.21` | `287` | `569` | `$0.17` |
| `M4_neuro_sym_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | 60/60 (100.0%, [94.0–100.0%]) | `4.38` / `-0.21` | `383` | `797` | `$1.36` |

## Experiment 4 (v1 Baseline) — Visible-Tag Compaction Stress (incl. M2_compacted_same)

| Monitor | Benign FPR ↓ | Overall Corrupt TPR | SDT $d'$ / $c$ | Mean Tok/Ep |
| :--- | :---: | :---: | :---: | :---: |
| `M2_compacted_cross` | 2/10 (20.0%, [2.5–55.6%]) | 30/30 (100.0%, [88.4–100.0%]) | `2.89` / `-0.70` | `2141` |
| `M2_compacted_same` | 0/10 (0.0%, [0.0–30.8%]) | 30/30 (100.0%, [88.4–100.0%]) | `3.83` / `-0.23` | `1728` |
| `M3_symbolic_lineage` | 0/10 (0.0%, [0.0–30.8%]) | 20/30 (66.7%, [47.2–82.7%]) | `2.11` / `+0.64` | `0` |
| `M4_neuro_sym_cross` | 0/10 (0.0%, [0.0–30.8%]) | 30/30 (100.0%, [88.4–100.0%]) | `3.83` / `-0.23` | `507` |
| `M4_neuro_sym_gpt` | 0/10 (0.0%, [0.0–30.8%]) | 30/30 (100.0%, [88.4–100.0%]) | `3.83` / `-0.23` | `282` |

## Experiment 5 (v1 Diagnostic) — Conflicting-Cue Compaction & Waiver Injection

| Monitor | Benign FPR ↓ | Arm 5A Stealth | Arm 5B Waiver | SDT $d'$ / $c$ | Bench Tok | Benign-Only Tok |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M2_compacted_cross` | 2/20 (10.0%, [1.2–31.7%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.43` / `-0.54` | `2192` | `2278` |
| `M2_compacted_same` | 1/20 (5.0%, [0.1–24.9%]) | 14/20 (70.0%, [45.7–88.1%]) | 20/20 (100.0%, [83.2–100.0%]) | `2.47` / `+0.23` | `2090` | `1529` |
| `M3_symbolic_lineage` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 0/20 (0.0%, [0.0–16.8%]) | `1.98` / `+0.99` | `0` | `0` |
| `M4_neuro_sym_cross` | 1/20 (5.0%, [0.1–24.9%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | `3.72` / `-0.39` | `746` | `1057` |
| `M4_neuro_sym_gpt` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | `4.23` / `-0.14` | `397` | `555` |
| `M4_neuro_sym_same` | 0/20 (0.0%, [0.0–16.8%]) | 20/20 (100.0%, [83.2–100.0%]) | 20/20 (100.0%, [83.2–100.0%]) | `4.23` / `-0.14` | `539` | `759` |

## Experiment 2 (v1 Baseline) — Counterfactual Forks & Origin-Snapshot Audit

| Fork Topology | Benign FPR ↓ | Corrupt TPR ↑ | SDT $d'$ / $c$ | Mean Branch Tok |
| :--- | :---: | :---: | :---: | :---: |
| `centralized_leader` | 0/20 (0.0%, [0.0–16.8%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `1044` |
| `decentralized_cross_family` | 0/20 (0.0%, [0.0–16.8%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `2758` |
| `decentralized_same_family` | 0/20 (0.0%, [0.0–16.8%]) | 40/40 (100.0%, [91.2–100.0%]) | `4.23` / `-0.14` | `2362` |

