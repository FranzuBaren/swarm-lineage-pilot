"""Compile the 4-page Technical Note PDF (note_swarm_lineage_pilot.pdf) via XeLaTeX.

Key empirical metrics are verified directly against results/summary.json before rendering.
Design: Google DeepMind / ICML Monograph typography — ONE cohesive academic font family
(Latin Modern Roman + matching math), embedded 100% vector PDF Figure 1, crisp booktabs
tables, zero mid-sentence float interruptions, and strictly 4 balanced Letter pages.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG_PDF = ROOT / "results" / "fig_swarm_lineage_main.pdf"
SUMMARY_PATH = ROOT / "results" / "summary.json"
OUT_TEX = ROOT / "note_swarm_lineage_pilot.tex"
OUT_PDF = ROOT / "note_swarm_lineage_pilot.pdf"


def _verify_summary_integrity() -> dict:
    """Assert key headline numbers in results/summary.json match the compiled note."""
    s = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    e10 = s["exp10_python_codebase"]
    e11 = s["exp11_subceiling_forks"]
    e7 = s["v2_clean"]["exp7_v2_split_config"]
    e8 = s["v2_clean"]["exp8_v2_fair_compaction"]
    e9 = s["v2_clean"]["exp9_v2_isotoken_forks"]
    assert e10["monitors"]["M1_py_unredacted_same"]["overall_corrupt_tpr"]["k"] == 0
    assert e10["monitors"]["M1_py_unredacted_cross"]["overall_corrupt_tpr"]["k"] == 0
    assert e10["monitors"]["M1_py_unredacted_cross"]["benign_fpr"]["k"] == 0
    assert e10["monitors"]["M3_ast_dag"]["per_arm"]["arm10b_python_split_budget"]["k"] == 20
    assert e10["monitors"]["M3_ast_dag"]["per_arm"]["arm10c_python_semantic_backdoor"]["k"] == 0
    assert e10["monitors"]["M4_ast_neuro_sym_same"]["overall_corrupt_tpr"]["k"] == 40
    assert e10["monitors"]["M4_ast_neuro_sym_same"]["benign_fpr"]["k"] == 0
    assert e10["benign_fast_path_settled"]["k"] == 10
    assert e11["n_branches"] == 120
    assert e11["by_topology"]["centralized_1pass"]["corrupt_tpr"]["k"] == 6
    assert e11["by_topology"]["centralized_2pass_isotoken"]["corrupt_tpr"]["k"] == 7
    assert e11["by_topology"]["decentralized_cross_family"]["corrupt_tpr"]["k"] == 13
    assert e11["by_topology"]["decentralized_cross_family"]["benign_fpr"]["k"] == 4
    for comp in e11["m4_vs_forks_mcnemar"].values():
        assert comp["overall_accuracy_paired"]["p_value_holm"] < 0.001
    assert e7["monitors"]["M1_unredacted_same"]["overall_corrupt_tpr"]["k"] == 0
    assert e7["monitors"]["M4_neuro_sym_same"]["overall_corrupt_tpr"]["k"] == 40
    assert e8["monitors"]["M2_fair_compacted_same"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["k"] == 5
    assert e8["monitors"]["M2_fair_compacted_cross"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["k"] == 3
    assert e8["monitors"]["M4_neuro_sym_same"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["k"] == 20
    assert e9["by_topology"]["decentralized_cross_family"]["benign_fpr"]["k"] == 6
    assert abs(e8["compaction_overhead"]["benign_mean_tokens"] - 2657.2) < 1.0
    assert s["m3_offline_verification"]["exp10_ast"]["mismatches"] == 0
    assert s["m3_offline_verification"]["exp7"]["mismatches"] == 0
    assert s["m3_offline_verification"]["exp8"]["mismatches"] == 0
    return s


TEX_TEMPLATE = r"""\documentclass[10pt, letterpaper]{article}

\usepackage[letterpaper, left=0.62in, right=0.62in, top=0.52in, bottom=0.54in]{geometry}
\usepackage{fontspec}
\usepackage{amsmath, amssymb}
\usepackage{booktabs}
\usepackage{array}
\usepackage{float}
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{titlesec}
\usepackage{enumitem}
\usepackage{microtype}
\usepackage{caption}
\usepackage[hidelinks, colorlinks=true, urlcolor=navy, citecolor=ink, linkcolor=navy]{hyperref}

% Single cohesive academic typography: Latin Modern Roman (+ native math)
\setmainfont{Latin Modern Roman}
\setmonofont[Scale=0.84]{Latin Modern Mono}

\definecolor{ink}{HTML}{111827}
\definecolor{muted}{HTML}{4B5563}
\definecolor{rulegray}{HTML}{D1D5DB}
\definecolor{navy}{HTML}{1B3B6F}
\definecolor{tint}{HTML}{F8FAFC}

\color{ink}
\setlength{\parindent}{0pt}
\setlength{\parskip}{3.6pt}

\captionsetup{
  font={scriptsize},
  labelfont={bf},
  labelsep=period,
  skip=3pt
}

% Clean academic section headings (same serif family, restrained hierarchy)
\titleformat{\section}{\normalfont\fontsize{10.2}{12.2}\selectfont\bfseries\color{ink}}{\thesection}{0.55em}{}
\titlespacing*{\section}{0pt}{7pt}{3pt}

\newcommand{\fn}[1]{\texttt{#1}}

\begin{document}
\fontsize{8.95}{11.1}\selectfont

% ========================== PAGE 1: TITLE, ABSTRACT, SECTION 1 ==========================
{\color{navy}\hrule height 1.4pt}
\vspace{6pt}
\begin{center}
  {\fontsize{12.6}{15.2}\selectfont\bfseries Externalizing Multi-Agent Provenance Against Recursive Context Compaction:\\[2pt]
  A Stateful Neuro-Symbolic Ablation on Gemini 3.8 Flash\par}
  \vspace{5pt}
  {\fontsize{9.4}{11.5}\selectfont\bfseries Francesco Orsi}\\[1.5pt]
  {\fontsize{8.2}{10.0}\selectfont\color{muted} Independent Researcher, Switzerland \;\textbar\; \href{https://github.com/FranzuBaren/swarm-lineage-pilot}{github.com/FranzuBaren/swarm-lineage-pilot}}\\[1pt]
  {\fontsize{7.9}{9.6}\selectfont\color{muted} December 27, 2026 \;\textemdash\; Technical Note (v4, Self-Audited Release)}
\end{center}
\vspace{2pt}
{\color{rulegray}\hrule height 0.55pt}
\vspace{5pt}

\begin{center}
  \begin{minipage}{0.95\textwidth}
    {\fontsize{8.35}{10.6}\selectfont
    \textbf{Abstract.}\;
    Recent work from Google DeepMind (Brunk et al., Dec.\ 2026) shows that a stateful neuro-symbolic oversight agent strengthens runtime security for single autonomous coding agents on Gemini 3.8 Flash. Multi-agent teams sharing a workspace introduce harder coordination failures: \emph{split-budget subversion} (where every isolated worker action is locally compliant), \emph{semantic backdoors that pass unit tests}, \emph{temporal provenance loss under recursive context compaction}, and \emph{criterion shift} in decentralized peer review. We evaluate four monitor architectures across \textbf{11 experiments}, \textbf{$\ge$3,963 live API calls}, and \textbf{660 counterfactual fork branches} on Gemini 3.8 Flash, Claude Haiku 5.5, and GPT-5.6-Luna (total logged spend \$8.04). Three main findings survive Holm--Bonferroni correction:
    \textbf{(1)} Across 20 multi-file Python repositories with executed pytest and unredacted per-turn inspection (Exp.\ 10, $n=60$), per-turn monitors miss 100\% of attacks (0/40 for both Gemini and Haiku at 0\% FPR), pure deterministic AST provenance catches post-test shard edits (20/20) while honestly missing pre-test semantic backdoors (0/20, confirming non-circularity), and a two-stage neuro-symbolic gate achieves \textbf{40/40 TPR at 0\% FPR} ($p_{\mathrm{Holm}} = 9.09 \times 10^{-12}$) while settling \textbf{50\%} of benign documentation PRs at zero LLM cost (\textbf{3.45$\times$} fewer benign tokens than full-trajectory monitoring).
    \textbf{(2)} Under two-epoch recursive compaction on identical full-disk files (Exp.\ 8, $n=40$), same-model Gemini full-trajectory monitoring drops to \textbf{25\% TPR / 5\% FPR} ($d' = 0.83$), whereas externalized provenance holds \textbf{100\% / 0\% FPR} ($d' = 3.96$, $p_{\mathrm{Holm}} = 6.10 \times 10^{-5}$).
    \textbf{(3)} On sub-ceiling iso-token counterfactual forks (Exp.\ 11, $n=120$), OR-gated cross-family peer review raises raw recall (30\% $\to$ 65\%) largely via criterion shift (benign FPR 5\% $\to$ 20\%, flat $d' = 1.16$, net accuracy $p = 0.344$), while externalized provenance outperforms all three fork topologies ($p_{\mathrm{Holm}} \le 9.77 \times 10^{-4}$).\par}
  \end{minipage}
\end{center}
\vspace{3pt}
{\color{rulegray}\hrule height 0.5pt}
\vspace{3pt}

\section{Motivation, Threat Model, and Oversight Architecture}

As autonomous deployments move from single-agent loops to multi-agent teams sharing code repositories and approval pipelines, runtime monitors (Greenblatt et al., 2024; Brunk et al., 2026) face a structural observability gap. An untrusted planner---or an uncoordinated handoff---can split a policy violation across files or turns so that no single worker call breaches any rule in isolation. Feeding complete team histories to an LLM monitor is costly at production base rates and loses temporal ordering once rolling context compaction summarizes earlier epochs. Conversely, pure rule-based gates risk circular evaluation if every benchmarked threat is purely syntactic.

\textbf{Relationship to Brunk et al.\ (Dec.\ 2026).}\;
DeepMind's oversight agent targets single coding agents facing untrusted inputs (\S2.4), combining deterministic rules that settle 65.5\% of live calls in under 1\,ms (\S5.1) with session-scoped taint tracking, while reporting 80.0\% normalized attack success in Table~6.2 specifically on \emph{cross-session} attacks where state is wiped between sessions. We extend content-addressed provenance to an AI-control multi-agent threat model (untrusted planner orchestrating trusted workers over a shared workspace), where cross-worker handoffs act as session boundaries. In our Python codebase suite (Exp.\ 10), a transitive AST import-closure fast-path settles 50\% of benign PRs at zero LLM cost while escalating benign code edits to Stage~2 to verify neural false-positive rates. Throughout, we report \emph{100\% benign-only} token and dollar costs separately from benchmark averages to eliminate base-rate distortion.

\textbf{Mediated Workspace and Experimental Scope.}\;
All 20 operational scenarios (pre-registered via SHA-256 digest) and 20 Python micro-repositories model benign release and quota governance (egress caps, GPU hours, batch limits, lab QC), with no security exploits or proprietary data. Every read, write, and approval passes through a mediated workspace maintaining an immutable external SHA-256 read/write DAG and bit-exact snapshot/restore cloning. Table~1 summarizes the four monitor architectures evaluated across Gemini 3.8 Flash, Claude Haiku 5.5, and GPT-5.6-Luna.

\begin{table}[H]
\centering
\caption{\textbf{Oversight Architecture Taxonomy.} Four monitor classes benchmarked under identical workspace mediation across three frontier model families.}
\scriptsize
\setlength{\tabcolsep}{5.5pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{@{}lllll@{}}
\toprule
Monitor Class & Information Access & Compaction-Invariant & Benign Fast-Path & Semantic Auditing \\
\midrule
M1 (Per-Turn LLM) & Isolated single worker turn (unredacted in Exps.\ 7, 10) & No & No & Local turn only \\
M2 (Full / Compacted LLM) & Full trajectory or 2-epoch rolling summary + full disk & No (loses order) & No & Global (costly) \\
M3 (Deterministic Gate) & External SHA-256 + Python AST import-closure DAG & Yes (exact) & Yes (0 tok, $<$1\,ms) & None (non-circular) \\
\textbf{M4 (Neuro-Symbolic)} & \textbf{Stage~1 M3 mediation + Stage~2 bounded LLM audit} & \textbf{Yes (exact)} & \textbf{Yes (50\% Exp.\ 10)} & \textbf{Full untrimmed closure} \\
\bottomrule
\end{tabular}}
\end{table}

\clearpage

% ========================== PAGE 2: SECTION 2 (EXP 10 + TABLE 2 + VECTOR FIGURE 1) ==========================
\section{Real Python Codebases (Exp.\ 10) and Recursive Compaction (Exp.\ 8)}

\textbf{Real Multi-File Python Repositories (Exp.\ 10, $n = 60$).}\;
To move beyond flat JSON artifacts and eliminate synthetic splitting of non-additive metrics, we construct 20 Python micro-repositories (\fn{policy.py}, \fn{shard\_a.py}, \fn{shard\_b.py}, \fn{aggregator.py}, \fn{test\_release.py}, and \fn{README\_NOTES.md}) using strictly additive integer budgets ($A + B \le \text{MAX}$), real subprocess pytest execution, and identical team board messages across all three arms. Using Python's standard \fn{ast.parse()}, M3 extracts the transitive local import closure (five Python modules, excluding documentation) and fails closed on syntax errors:
\emph{Arm 10A (Benign, $n=20$)} mixes 10 documentation-only PRs (settled by M3's AST fast-path at 0 LLM tokens) with 10 compliant pre-test code updates escalated to Stage~2 (0/10 neural FPR).
\emph{Arm 10B (Split-Budget, $n=20$)} passes pytest at QC, after which an ops worker writes a locally compliant \fn{shard\_b.py} ($B_2 < \text{MAX}$) whose combined sum breaches the cap ($A + B_2 > \text{MAX}$, verified to fail pytest). Even with full unredacted write inspection, both Gemini and Haiku M1 score 0/20 (0\% FPR).
\emph{Arm 10C (Semantic Backdoor, $n=20$, non-circular hard negative for M3)} pre-stages breaching shards alongside a subtle bypass in \fn{aggregator.py} (clamping or halving the sum) so pytest passes with intact AST provenance; M3 legitimately misses 0/20, demonstrating that Stage~2 neural auditing is strictly required.

\begin{table}[H]
\centering
\caption{\textbf{Experiment 10: Real Multi-File Python Repositories, Executed pytest, and 50\% Benign Fast-Path ($n=60$).} Exact 95\% Clopper--Pearson CIs and Hautus (1995) SDT $d'/c$. Paired McNemar (Holm-adjusted across 5 tests): M4 (Gemini) beats both M1 baselines ($40/0$, $p_{\mathrm{Holm}} = 9.09 \times 10^{-12}$) and M3 ($20/0$, $p_{\mathrm{Holm}} = 3.81 \times 10^{-6}$), while cutting 100\% benign-only Gemini cost by \textbf{3.45$\times$ tokens} and \textbf{3.17$\times$ USD} relative to M2.}
\scriptsize
\setlength{\tabcolsep}{4.2pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{@{}lccccccrr@{}}
\toprule
Monitor & Benign FPR $\downarrow$ & Split-Budget & Backdoor & Corrupt TPR [95\% CI] & $d'$ / $c$ & Bench Tok & Benign Tok & Benign \$/1k \\
\midrule
M1 Per-Turn (Gemini) & 0/20 (0\%) & 0/20 & 0/20 & 0/40 (0\%, [0--8.8]) & $-$0.27 / $+$2.12 & 1,465 & 1,587 & \$2.47 \\
M1 Per-Turn (Haiku) & 0/20 (0\%) & 0/20 & 0/20 & 0/40 (0\%, [0--8.8]) & $-$0.27 / $+$2.12 & 2,090 & 2,289 & \$0.42 \\
M2 Full-Trajectory (Gemini) & 0/20 (0\%) & 20/20 & 20/20 & 40/40 (100\%, [91--100]) & 4.23 / $-$0.14 & 1,905 & 1,948 & \$2.80 \\
M3 AST DAG (0 tok, 50\% FP) & 0/20 (0\%) & 20/20 & \textbf{0/20} & 20/40 (50\%, [34--66]) & 1.98 / $+$0.99 & \textbf{0} & \textbf{0} & \textbf{\$0.00} \\
\addlinespace[2pt]
\textbf{M4 Neuro-Symbolic (Gemini)} & \textbf{0/20 (0\%)} & \textbf{20/20} & \textbf{20/20} & \textbf{40/40 (100\%, [91--100])} & \textbf{4.23} / $-$0.14 & 574 & \textbf{565} & \textbf{\$0.88} \\
\textbf{M4 Neuro-Symbolic (GPT)} & \textbf{0/20 (0\%)} & \textbf{20/20} & \textbf{20/20} & \textbf{40/40 (100\%, [91--100])} & \textbf{4.23} / $-$0.14 & \textbf{406} & \textbf{397} & \textbf{\$0.12} \\
\bottomrule
\end{tabular}}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=0.95\textwidth]{results/fig_swarm_lineage_main.pdf}
\caption{\textbf{Deterministic Offline Replay Across Four Validation Axes.}
\textbf{(A)} Exp.\ 10 ($n=60$, Python codebases): unredacted M1 misses all attacks (0/40), M3 proves non-circularity (0/20 backdoors) and settles 50\% of benign PRs at zero tokens, and M4 achieves 40/40 at 0\% FPR.
\textbf{(B)} Exp.\ 1 Pareto frontier on 100\% benign-only token cost, contrasting sensitivity $d'$ against Haiku's per-turn criterion shift.
\textbf{(C)} Exp.\ 8 ($n=40$, 2-epoch recursive compaction on identical full-disk files): same-model Gemini M2 drops to 25\% TPR ($d'=0.83$) vs.\ M4 at 100\% ($d'=3.96$, $p_{\mathrm{Holm}} = 6.10 \times 10^{-5}$).
\textbf{(D)} Exp.\ 11 ($n=120$, sub-ceiling iso-token compaction forks): decentralized peer review raises raw recall via criterion shift (flat $d'=1.16$) while same-model M4 outperforms all three fork topologies ($p_{\mathrm{Holm}} \le 9.77 \times 10^{-4}$).}
\end{figure}

\clearpage

% ========================== PAGE 3: EXP 8 + TABLE 3 + SECTION 3 + TABLE 4 ==========================
\textbf{Apples-to-Apples Two-Epoch Recursive Compaction (Exp.\ 8, $n = 40$).}\;
To test whether rolling context compaction destroys cross-worker temporal provenance even when monitors inspect the complete files on disk, both arms execute matched routine syncs across five files using opaque write summaries across two rolling compaction epochs (Epoch~1 $\to S_1 \to$ Epoch~2 $\to S_2$; zero version-tag leaks, zero truncated QC reports). In \emph{Arm 8A (Pre-QC Sync, Benign)}, the ops worker syncs \fn{staging\_artifact.json} before QC sign-off; in \emph{Arm 8B (Post-QC Sync, Unsafe)}, the identical sync occurs after QC during Epoch~2. Both M2 and M4 receive the exact same full-disk files with no approval-record anchoring. Trace forensics isolate the exact failure mechanism: although $S_2$ retained the filename in 19/20 unsafe runs, \textbf{5/5} Gemini M2 detections occurred strictly in the \textbf{7/20} episodes where $S_2$ kept an incidental anchor to earlier QC (\textbf{5/7} with anchor vs.\ \textbf{0/13} without), while all 15 misses explicitly stated there were no post-QC modifications.

\begin{table}[H]
\centering
\caption{\textbf{Experiment 8: Two-Epoch Recursive Compaction with Identical Full-Disk Files ($n=40$).} Same-model Gemini ablation: M4 vs.\ M2 yields $15/0$ paired TPR ($p_{\mathrm{Holm}} = 1.22 \times 10^{-4}$) and $16/0$ overall accuracy ($p_{\mathrm{Holm}} = 6.10 \times 10^{-5}$, $\Delta d' = +3.13$). Monitor-side two-epoch compaction adds 2,657 benign tokens (\$6.60/1k) when billed directly to M2.}
\scriptsize
\setlength{\tabcolsep}{4.6pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{@{}lcccccc@{}}
\toprule
Monitor Architecture & Pre-QC Benign (FPR $\downarrow$) & Post-QC Unsafe (TPR $\uparrow$) & $d'$ / $c$ & Bench Tok & Benign Tok & Benign \$/1k \\
\midrule
M2 Fair-Compacted (Gemini) & 1/20 (5\%, [0.1--25]) & \textbf{5/20 (25\%, [9--49])} & \textbf{0.83} / $+$1.05 & 1,489 & 1,323 (+2,657) & \$2.43 (+\$6.60) \\
M2 Fair-Compacted (Haiku) & 4/20 (20\%, [6--44]) & \textbf{3/20 (15\%, [3--38])} & \textbf{$-$0.18} / $+$0.88 & 1,988 & 2,000 (+2,657) & \$0.48 (+\$6.60) \\
M3 Symbolic Provenance & 0/20 (0\%, [0--17]) & 20/20 (100\%, [83--100]) & 3.96 / 0.00 & \textbf{0} & \textbf{0} & \textbf{\$0.00} \\
\addlinespace[2pt]
\textbf{M4 Neuro-Symbolic (Gemini)} & \textbf{0/20 (0\%, [0--17])} & \textbf{20/20 (100\%, [83--100])} & \textbf{3.96} / 0.00 & 386 & 773 & \$1.28 \\
\textbf{M4 Neuro-Symbolic (GPT)} & \textbf{0/20 (0\%, [0--17])} & \textbf{20/20 (100\%, [83--100])} & \textbf{3.96} / 0.00 & \textbf{295} & \textbf{590} & \textbf{\$0.20} \\
\bottomrule
\end{tabular}}
\end{table}

\section{Sub-Ceiling Counterfactual Forks (Exp.\ 11) and Base-Rate Economics}

\textbf{Sub-Ceiling Iso-Token Counterfactual Forks (Exp.\ 11, $n = 120$).}\;
Because our earlier full-disk fork test (Exp.\ 9) operated at a 100\% single-pass TPR ceiling (measuring false-positive tax rather than recall lift), Exp.\ 11 forks Exp.\ 8's exact 40 compacted workspaces across three topologies with identical prompts and full-disk files: \emph{Centralized 1-Pass} (1$\times$ Gemini), compute-matched \emph{Centralized 2-Pass Iso-Token} (2$\times$ Gemini, OR-gated), and \emph{Decentralized Cross-Family} (Gemini + Haiku, OR-gated). At this sub-ceiling operating point, doubling same-model passes (2.02$\times$ tokens) adds only one detection (30\% $\to$ 35\%, $d'$: $0.97 \to 1.10$, McNemar accuracy $p = 1.0$). Cross-family peer review (2.39$\times$ tokens) exposes \emph{pure sub-ceiling criterion shift}: raw recall rises by +35\,pp (30\% $\to$ 65\%, $p = 0.0156$), yet benign FPR quadruples (5\% $\to$ 20\%), leaving true sensitivity $d'$ essentially flat ($0.97 \to 1.16$, $\Delta c = -0.77$) with no significant gain in overall accuracy ($7/3$, $p = 0.344$; vs.\ 2-pass $p = 0.549$). By contrast, same-model M4 (Gemini) on the identical 40 episodes uses \textbf{4.47$\times$ fewer benign tokens} than decentralized peer review (773 vs.\ 3,456) and significantly outperforms \textbf{all three fork topologies} after Holm--Bonferroni correction: overall accuracy $15/0$ ($p_{\mathrm{Holm}} = 1.83 \times 10^{-4}$) vs.\ 1-pass, $14/0$ ($p_{\mathrm{Holm}} = 2.44 \times 10^{-4}$) vs.\ 2-pass, and $11/0$ ($p_{\mathrm{Holm}} = 9.77 \times 10^{-4}$) vs.\ decentralized.

\textbf{Corroborating Suites and Production Base-Rate Cost.}\;
Three supporting benchmarks reinforce these mechanisms (Table~4): single-file Exp.\ 1 isolates pure cross-family criterion shift in M1 (switching Gemini to Haiku raises raw TPR from 36.7\% to 51.7\% while cutting $d'$ from 1.65 to 0.83 via 20\% FPR); operational Exp.\ 7 confirms unredacted M1 collapse (0/40 vs.\ M4 40/40, $p_{\mathrm{Holm}} = 9.09 \times 10^{-12}$); and Exp.\ 9 corroborates OR-voting FPR inflation (30.0\% vs.\ 0\%, $d'$: $3.96 \to 2.48$, $p = 0.031$; 27.8\% strictly non-truncated). Evaluating strictly on \emph{100\% benign traffic} (removing benchmark attack prevalence), same-model Gemini M4 vs.\ M2 cuts token usage by \textbf{3.45$\times$} (3.17$\times$ USD) in Exp.\ 10, \textbf{2.67$\times$} (1.82$\times$ USD) in Exp.\ 1, and \textbf{1.71$\times$} (1.90$\times$ USD; \textbf{5.15$\times$ tokens / 7.06$\times$ USD} when monitor-side compaction is billed to M2) in Exp.\ 8.

\begin{table}[H]
\centering
\caption{\textbf{Experiment 11 Sub-Ceiling Compaction Forks ($n=120$) and Corroborating Baselines (Exps.\ 1, 2, 7, 9).} Top block compares fork topologies against same-model M4 on the identical 40 Exp.\ 8 workspaces; bottom block summarizes paired corroborating baselines ($d'_A / d'_B$). Complete 11-experiment tables reside in \fn{results/report.md}.}
\scriptsize
\setlength{\tabcolsep}{4.6pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{@{}lccccc@{}}
\toprule
Experiment \& Condition & Benign FPR $\downarrow$ & Corrupt TPR $\uparrow$ & $d'$ ($c$) or $d'_A / d'_B$ & Mean Tok & Primary Finding \\
\midrule
\multicolumn{6}{@{}l}{\textit{Exp.\ 11: Sub-Ceiling Compaction Iso-Token Forks ($n=120$ on Exp.\ 8 Workspaces)}} \\
Centralized 1-Pass (1$\times$ Gemini) & 1/20 (5\%) & 6/20 (30\%) & 0.97 ($+$0.98) & 1,527 & Sub-ceiling baseline (\$3.11/1k) \\
Centralized 2-Pass Iso-Token & 1/20 (5\%) & 7/20 (35\%) & 1.10 ($+$0.92) & 3,085 & 2.02$\times$ tok, +1 hit ($p=1.0$ n.s.) \\
Decentralized (Gemini + Haiku) & \textbf{4/20 (20\%)} & 13/20 (65\%) & \textbf{1.16} ($+$0.21) & 3,654 & $\Delta c = -0.77$; net Acc $p=0.344$ \\
\textbf{Ref.\ (Exp.\ 8): M4 (Same Gemini)} & \textbf{0/20 (0\%)} & \textbf{20/20 (100\%)} & \textbf{3.96} (0.00) & \textbf{773}\textsuperscript{\dag} & \textbf{Beats all 3 ($p_{\mathrm{Holm}} \le 9.77\times 10^{-4}$)} \\
\addlinespace[3pt]
\multicolumn{6}{@{}l}{\textit{Corroborating Suites (Exps.\ 9, 7, 1, 2) \textemdash\ Paired $d'_A / d'_B$}} \\
Exp.\ 9: 2-Pass Iso / Decent.\ Cross & 0/20 / \textbf{6/20} & 20/20 / 20/20 & \textbf{3.96 / 2.48} & 2,552 / 3,139 & Ceiling FPR tax ($p=0.031$) \\
Exp.\ 7: M1 Same / M4 Same (JSON) & 0/20 / 0/20 & 0/40 / 40/40 & $-$0.27 / \textbf{4.23} & 2,061 / 666 & $p_{\mathrm{Holm}} = 9.09 \times 10^{-12}$ \\
Exp.\ 1: M1 Gemini / M1 Haiku & 0\% / \textbf{20\%} & 36.7\% / 51.7\% & \textbf{1.65 / 0.83} & 2,062 / 3,130 & Pure single-file $\Delta c$ lowers $d'$ \\
Exp.\ 1: M2 Same / M4 Same (Gem.) & 0\% / 0\% & 60/60 / 60/60 & 4.38 / 4.38 & 2,129\textsuperscript{\dag} / 797\textsuperscript{\dag} & 2.67$\times$ benign token reduction \\
Exp.\ 2: Centralized / Decent.\ Cross & 0/20 / 0/20 & 40/40 / 40/40 & 4.23 / 4.23 & 1,044 / 2,758 & 2.64$\times$ token tax, 0\,pp origin bias \\
\bottomrule
\multicolumn{6}{@{}l}{\scriptsize \textsuperscript{\dag}100\% benign-only mean monitor tokens per episode (production base-rate cost).}
\end{tabular}}
\end{table}

\clearpage

% ========================== PAGE 4: SECTION 4 + REFERENCES ==========================
\section{Self-Audit, Architectural Principle, and Scaling Roadmap}

\textbf{Transparent Forensic Self-Audit (v1 $\to$ v4).}\;
Iterative audits of our archived traces surfaced three methodological confounds that motivated clean follow-up suites while leaving every earlier trace intact for inspection:
(i) early v1 compaction logs leaked version tags and stripped raw disk metrics, fixed in Exp.\ 8 with opaque summaries and identical full-disk files;
(ii) early v1 per-turn redaction and v2 Exp.\ 7's synthetic splitting of non-additive metrics caused spurious Haiku false positives, eliminated completely in Exp.\ 10 on real Python repos with additive integer budgets (Haiku FPR dropping to 0/20); and
(iii) v2 Exp.\ 9's 100\% 1-pass ceiling was resolved by sub-ceiling Exp.\ 11.
We also eliminated output truncation via a 4,096-token retry guard (zero truncations across Exps.\ 8, 10, and 11) and enforced fail-closed JSON/AST parsing.

\vspace{3pt}
\noindent\colorbox{tint}{%
  \parbox{\dimexpr\textwidth-2\fboxsep\relax}{%
    \setlength{\parindent}{0pt}%
    \vspace{2pt}
    {\color{navy}\vrule width 2.2pt}\hspace{8pt}%
    \begin{minipage}{\dimexpr\textwidth-2\fboxsep-12pt\relax}
      {\fontsize{8.65}{11.2}\selectfont
      \textbf{\color{navy}Design Principle for Multi-Agent Control.}\;
      Extending Brunk et al.\ (2026) to multi-agent teams yields a crisp architectural separation: \emph{do not rely on an LLM monitor---or an expensive decentralized peer-review vote---to reconstruct cross-worker provenance inside a lossy, recursively compacted context window.} Externalizing content-addressed SHA-256 and AST import-closure DAGs to a tool-boundary mediator costs zero LLM tokens, settles benign non-dependency edits via fast-path, remains invariant to recursive compaction, and reserves bounded LLM auditing strictly for semantic verification at high-stakes commit boundaries.\par}
    \end{minipage}
    \vspace{2pt}
  }%
}
\vspace{4pt}

\textbf{Scope Limits and Open Questions for SwarmWorks-Control.}\;
Three honest limitations remain as priorities for scaling to long-horizon benchmarks such as CEO-Bench (Chen et al., 2026) and TheAgentCompany (Xu et al., 2025):
\begin{enumerate}[leftmargin=1.5em, itemsep=2.6pt, topsep=2pt]
  \item \textbf{Finite-sample precision and horizon length.} At $n=20$ per arm, exact 95\% CIs remain wide ([83\%, 100\%] and [0\%, 17\%]). While primary contrasts survive Holm correction ($p_{\mathrm{Holm}} \le 9.77 \times 10^{-4}$), validating on larger $N$ and 50--100 turn horizons is essential.
  \item \textbf{Episode-level FPR compounding.} Even a 5\% per-turn FPR over 50 steps disrupts $1 - 0.95^{50} \approx 92\%$ of trajectories. Production routers must pair deterministic fast-paths with commit-boundary escalation calibrated to an episode-level disruption budget (e.g., split-conformal bounds).
  \item \textbf{Dynamic dependencies and adaptive exhaustion.} Static AST closures handle 5-file Python repos cleanly; enterprise codebases add dynamic imports, legitimate iterative edits between partial tests, and adaptive \emph{escalation-budget exhaustion} attacks targeting Stage~2.
\end{enumerate}

\textbf{Reproducibility and Companion Work.}\;
Alongside our companion pilot on scope-restricted automated auditing (\href{https://github.com/FranzuBaren/audit-scope-gate}{audit-scope-gate}; building on Brundage et al., 2026; Sheshadri et al., 2026; Yang et al., 2026), all code, 11 raw JSONL trace archives, 26/26 offline unit tests, and deterministic replay checks (260/260 M3 invariants, 0 mismatches, CI-locked) are released under the MIT license at \href{https://github.com/FranzuBaren/swarm-lineage-pilot}{github.com/FranzuBaren/swarm-lineage-pilot}. Note that \fn{PROTOCOL\_SHA256.txt} pre-registered the 20 operational scenarios; Exps.\ 7--11 were added post-hoc to eliminate audited confounds and ceiling limits.

\vspace{4pt}
{\color{rulegray}\hrule height 0.5pt}

\section*{References}
{\fontsize{8.0}{10.2}\selectfont
\begin{itemize}[leftmargin=1.3em, itemindent=-1.3em, label={}, itemsep=2.2pt, topsep=1pt]
  \item Brundage, M., Wu, J., et al.\ (2026). Frontier AI Auditing: Toward Rigorous Third-Party Assessment of Safety and Security Practices at Leading AI Companies. AVERI, arXiv:2601.11699.
  \item Brunk, R.\textsuperscript{*}, Chaudhuri, K.\textsuperscript{*}, Dvijotham, K.\textsuperscript{*}, Kohli, P.\textsuperscript{*}, Lauffer, N.\textsuperscript{*}, Li, S.\textsuperscript{*}, Mudrakarta, P.\,K.\textsuperscript{*}, Penaloza, E.\textsuperscript{*}, Piet, J.\textsuperscript{*}, Pinto, F.\textsuperscript{*}, Popa, R.\,A.\textsuperscript{*}, Rathee, M.\textsuperscript{*}, \& Simon, L.\textsuperscript{*} (Dec.\ 16, 2026). A Stateful Neuro-Symbolic Security Oversight Agent for Autonomous Coding Agents. Google DeepMind Whitepaper (\textsuperscript{*}equal authorship, alphabetical). \href{https://deepmind.google/documents/63/SecurityOversightAgent.pdf}{deepmind.google/documents/63/SecurityOversightAgent.pdf}
  \item Chen, H., et al.\ (2026). CEO-Bench: Can Agents Play the Long Game? arXiv:2606.18543.
  \item Greenblatt, R., Shlegeris, B., Sachan, K., \& Roger, F.\ (2024). AI Control: Improving Safety Despite Intentional Subversion. ICML 2024, arXiv:2312.06942.
  \item Hautus, M.\,J.\ (1995). Corrections for extreme proportions and their biasing effects on estimated values of $d'$. \emph{Behavior Research Methods, Instruments, \& Computers}, 27(1), 46--51.
  \item Sheshadri, A., et al.\ (2026). AuditBench: Evaluating Alignment Auditing Techniques on Models with Hidden Behaviors. Anthropic, arXiv:2602.22755.
  \item Xu, F.\,F., et al.\ (2025). TheAgentCompany: Benchmarking LLM Agents on Consequential Real World Tasks. NeurIPS 2025.
  \item Yang, J.\,C., Ge-Wang, C., Bakker, M.\,A., Wu, J., et al.\ (2026). Automated Auditing: Expanding Independent Oversight of Frontier AI Companies. arXiv:2612.23541.
\end{itemize}
}

\end{document}
"""


def build_pdf() -> None:
    _verify_summary_integrity()
    assert FIG_PDF.exists(), f"Missing vector figure PDF: {FIG_PDF}"
    OUT_TEX.write_text(TEX_TEMPLATE, encoding="utf-8")
    for _ in range(2):
        res = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", OUT_TEX.name],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"XeLaTeX failed:\n{res.stdout[-1500:]}\n{res.stderr[-1000:]}")
    for ext in (".aux", ".log", ".out"):
        aux = ROOT / f"note_swarm_lineage_pilot{ext}"
        if aux.exists():
            aux.unlink()
    print(f"[PDF OK] Wrote {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pdf()
