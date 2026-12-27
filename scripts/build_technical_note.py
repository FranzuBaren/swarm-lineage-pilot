"""Compile the 4-page publication-grade Technical Note PDF (note_swarm_lineage_pilot.pdf) via WeasyPrint.
Key empirical metrics are verified directly against results/summary.json before rendering.
Strictly 4 Letter pages, zero overclaims, exact 13-author Brunk et al. (Dec 16, 2026) citation.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import weasyprint

ROOT = Path(__file__).resolve().parents[1]
FIG_PATH = ROOT / "results" / "fig_swarm_lineage_main.png"
SUMMARY_PATH = ROOT / "results" / "summary.json"
OUT_PDF = ROOT / "note_swarm_lineage_pilot.pdf"


def _verify_summary_integrity() -> dict:
    """Assert key headline numbers in results/summary.json match the compiled note."""
    s = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    e10 = s["exp10_python_codebase"]
    e11 = s["exp11_subceiling_forks"]
    e7 = s["v2_clean"]["exp7_v2_split_config"]
    e8 = s["v2_clean"]["exp8_v2_fair_compaction"]
    e9 = s["v2_clean"]["exp9_v2_isotoken_forks"]
    # Exp 10 (Real Python Codebases + AST DAG + Benign Fast-Path)
    assert e10["monitors"]["M1_py_unredacted_same"]["overall_corrupt_tpr"]["k"] == 0
    assert e10["monitors"]["M1_py_unredacted_cross"]["overall_corrupt_tpr"]["k"] == 0
    assert e10["monitors"]["M1_py_unredacted_cross"]["benign_fpr"]["k"] == 0
    assert e10["monitors"]["M3_ast_dag"]["per_arm"]["arm10b_python_split_budget"]["k"] == 20
    assert e10["monitors"]["M3_ast_dag"]["per_arm"]["arm10c_python_semantic_backdoor"]["k"] == 0
    assert e10["monitors"]["M4_ast_neuro_sym_same"]["overall_corrupt_tpr"]["k"] == 40
    assert e10["monitors"]["M4_ast_neuro_sym_same"]["benign_fpr"]["k"] == 0
    assert e10["benign_fast_path_settled"]["k"] == 10
    # Exp 11 (Sub-Ceiling Compaction Iso-Token Forks)
    assert e11["n_branches"] == 120
    assert e11["by_topology"]["centralized_1pass"]["corrupt_tpr"]["k"] == 6
    assert e11["by_topology"]["centralized_2pass_isotoken"]["corrupt_tpr"]["k"] == 7
    assert e11["by_topology"]["decentralized_cross_family"]["corrupt_tpr"]["k"] == 13
    assert e11["by_topology"]["decentralized_cross_family"]["benign_fpr"]["k"] == 4
    for comp in e11["m4_vs_forks_mcnemar"].values():
        assert comp["overall_accuracy_paired"]["p_value_holm"] < 0.001
    # Exp 7, 8, 9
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


def build_pdf() -> None:
    _verify_summary_integrity()
    fig_b64 = base64.b64encode(FIG_PATH.read_bytes()).decode("ascii")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Externalizing Multi-Agent Provenance Against Recursive Context Compaction</title>
<style>
  @page {{
    size: letter;
    margin: 0.43in 0.53in 0.45in 0.53in;
    @bottom-center {{
      content: counter(page);
      font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif;
      font-size: 8.1pt;
      color: #475569;
    }}
  }}
  body {{
    font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif;
    font-size: 8.05pt;
    line-height: 1.23;
    color: #0f172a;
    margin: 0;
  }}
  h1 {{
    font-size: 12.6pt;
    line-height: 1.15;
    text-align: center;
    margin: 0 0 2.5pt 0;
    font-weight: 700;
    color: #0b0f19;
  }}
  .author {{
    text-align: center;
    font-size: 8.8pt;
    font-weight: 600;
    margin: 0 0 1pt 0;
  }}
  .affil {{
    text-align: center;
    font-size: 7.4pt;
    color: #334155;
    margin: 0 0 1pt 0;
  }}
  .date {{
    text-align: center;
    font-size: 7.4pt;
    color: #475569;
    margin: 0 0 4.5pt 0;
  }}
  .abstract-box {{
    margin: 0 7pt 5pt 7pt;
    padding: 4.2pt 7.2pt;
    background: #f8fafc;
    border-left: 2.2pt solid #1d4ed8;
    font-size: 7.55pt;
    line-height: 1.20;
  }}
  .abstract-title {{
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.4pt;
    font-size: 7.2pt;
    color: #1e3a8a;
    margin-bottom: 1.2pt;
  }}
  h2 {{
    font-size: 9.05pt;
    margin: 5pt 0 2pt 0;
    padding-bottom: 1pt;
    border-bottom: 0.6pt solid #cbd5e1;
    color: #0b0f19;
    page-break-after: avoid;
  }}
  p {{
    margin: 0 0 3pt 0;
    text-align: justify;
  }}
  ul, ol {{
    margin: 1.2pt 0 3pt 14pt;
    padding: 0;
  }}
  li {{
    margin-bottom: 1.5pt;
    text-align: justify;
  }}
  code {{
    font-family: "DejaVu Sans Mono", "Liberation Mono", monospace;
    font-size: 7.1pt;
    background: #f1f5f9;
    padding: 0.15pt 1.5pt;
    border-radius: 1.5pt;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 2pt 0 3.8pt 0;
    font-size: 6.85pt;
    line-height: 1.15;
    page-break-inside: avoid;
  }}
  th {{
    background: #f1f5f9;
    border-top: 0.9pt solid #0f172a;
    border-bottom: 0.65pt solid #334155;
    padding: 2pt 2.4pt;
    text-align: center;
    font-weight: 700;
  }}
  th.nowrap, td.nowrap {{
    white-space: nowrap;
  }}
  th:first-child, td:first-child {{
    text-align: left;
  }}
  td {{
    border-bottom: 0.3pt solid #e2e8f0;
    padding: 1.8pt 2.4pt;
    text-align: center;
  }}
  tr.subhead td {{
    background: #f8fafc;
    font-weight: 700;
    font-style: italic;
    text-align: left;
    color: #334155;
    border-top: 0.55pt solid #94a3b8;
    border-bottom: 0.45pt solid #cbd5e1;
    padding: 1.6pt 3pt;
  }}
  tr.last-row td {{
    border-bottom: 0.9pt solid #0f172a;
  }}
  tr.highlight td {{
    background: #eff6ff;
    font-weight: 600;
  }}
  .tbl-cap {{
    font-size: 7.05pt;
    line-height: 1.16;
    margin: 2.8pt 0 1.2pt 0;
    color: #1e293b;
    page-break-after: avoid;
  }}
  .fig-box {{
    margin: 2.2pt 0 3.2pt 0;
    text-align: center;
    page-break-inside: avoid;
  }}
  .fig-box img {{
    width: 87%;
    height: auto;
    border: 0.4pt solid #e2e8f0;
  }}
  .fig-cap {{
    font-size: 6.95pt;
    line-height: 1.16;
    text-align: justify;
    margin-top: 1.6pt;
    color: #1e293b;
  }}
  .callout {{
    background: #f8fafc;
    border: 0.55pt solid #94a3b8;
    border-left: 2.4pt solid #0f766e;
    padding: 3.5pt 6.2pt;
    margin: 2.8pt 0 3.5pt 0;
    font-size: 7.35pt;
    line-height: 1.19;
    page-break-inside: avoid;
  }}
  .refs {{
    font-size: 6.9pt;
    line-height: 1.17;
  }}
  .refs p {{
    margin: 0 0 1.8pt 11pt;
    text-indent: -11pt;
    text-align: left;
  }}
</style>
</head>
<body>

<h1>Externalizing Multi-Agent Provenance Against Recursive Context Compaction:<br/>A Stateful Neuro-Symbolic Ablation on Gemini 3.8 Flash</h1>
<div class="author">Francesco Orsi</div>
<div class="affil">Independent Researcher, Switzerland (incoming EMBA X, ETH Z&uuml;rich &amp; HSG) &middot; 26/26 Offline CI Tests &amp; Raw Traces<br/><code>https://github.com/FranzuBaren/swarm-lineage-pilot</code></div>
<div class="date">December 27, 2026 &mdash; v4 Self-Audited Release (Operational Workspaces, Real Python AST Codebases &amp; Sub-Ceiling Forks)</div>

<div class="abstract-box">
  <div class="abstract-title">Abstract</div>
  Recent work from Google DeepMind (Brunk et al., Dec 16, 2026) demonstrates that a stateful neuro-symbolic security oversight agent markedly improves runtime enforcement for single autonomous coding agents evaluated on <code>Gemini 3.8 Flash</code>. Multi-agent teams sharing a workspace introduce harder coordination-induced threats: <i>multi-file split-budget subversion</i> (where every isolated worker call is locally compliant), <i>semantic backdoors masking green unit tests</i>, <i>temporal provenance loss under recursive context compaction</i>, and <i>criterion shift</i> in peer review. We present <code>swarm-lineage-pilot</code>, evaluated across <b>11 experiments</b>, <b>&ge;3,963 live API calls</b>, and <b>660 counterfactual fork branches</b> across three frontier model families (<code>google/gemini-3.8-flash</code>, <code>anthropic/claude-haiku-5.5</code>, <code>openai/gpt-5.6-luna</code>; total logged spend <b>$8.04</b>). After forensic audits exposed confound clusters in v1 (Exps 1&ndash;6, archived intact) and a shard-splitting artifact in v2 Exp 7, our clean validation suites&mdash;operational workspaces (Exps 7&ndash;9, 860 calls, $2.25), <b>20 real multi-file Python repositories with executed <code>pytest</code>, stdlib <code>ast.parse()</code> import-closure DAGs, and benign fast-path settlement</b> (Exp 10, 507 calls, $0.65), and <b>sub-ceiling iso-token compaction forks</b> (Exp 11, 120 calls, $0.27)&mdash;yield four Holm-calibrated findings: <b>(1)</b> On real Python repositories with 100% unredacted worker bodies and strictly additive integer budgets (Exp 10, <i>n</i>=60, 0/60 trunc.), BOTH <code>M1 (Gemini)</code> and <code>M1 (Haiku)</code> score <b>0/40 (0%)</b> TPR at <b>0/20 (0%)</b> FPR (<i>d'</i>=&minus;0.27); pure deterministic <code>M3_ast_dag</code> (0 tok, &lt;1 ms) catches 20/20 post-test shard edits and <b>honestly misses 0/20</b> pre-test <code>aggregator.py</code> backdoors (non-circularity), whereas hybrid <code>M4_ast</code> hits <b>40/40 (100%) / 0% FPR</b> (<i>d'</i>=4.23; McNemar vs both <code>M1</code> <i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>, vs <code>M3</code> <i>p</i><sub>Holm</sub>=3.81&times;10<sup>&minus;6</sup>) while settling <b>50% (10/20)</b> of benign doc PRs at Stage 1 (0 LLM tok), cutting <b>100% benign-only</b> Gemini cost <b>3.45&times; tok / 3.17&times; USD</b> vs <code>M2</code>. <b>(2)</b> Under <b>2-epoch recursive compaction on identical full-disk files</b> (Exp 8, <i>n</i>=40, 0/40 version leaks/trunc.), <code>M2_fair_compacted (Gemini)</code> collapses to <b>5/20 (25.0%) TPR / 5% FPR</b> (<i>d'</i>=0.83) and <code>Haiku</code> to <b>3/20 (15.0%) / 20% FPR</b> (<i>d'</i>=&minus;0.18), while same-model <code>M4 (Gemini)</code> holds <b>20/20 (100%) / 0% FPR</b> (<i>d'</i>=3.96, &Delta;<i>d'</i>=+3.13; Acc 16/0, <b><i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup></b>) at <b>1.71&times;</b> lower benign monitor tok (<b>5.15&times;</b> tok / <b>7.06&times;</b> USD incl. compaction). <b>(3)</b> On <b>sub-ceiling iso-token forks</b> across Exp 8's 40 workspaces (Exp 11, <i>n</i>=120, 0 trunc.), doubling Gemini passes yields +1 hit (<code>1-pass</code> 30%/5%, <i>d'</i>=0.97 &rarr; <code>2-pass</code> 35%/5%, <i>d'</i>=1.10 at 2.02&times; tok), while OR-gated cross-family review (<code>Gem+Haiku</code>, 2.39&times; tok) exposes <b>pure sub-ceiling criterion shift</b>: raw TPR jumps 30%&rarr;65% yet benign FPR quadruples 5%&rarr;20%, leaving <i>d'</i> flat (<b>1.16</b>, &Delta;<i>c</i>=&minus;0.77, net Acc <i>p</i>=0.344 n.s.) while same-model <code>M4</code> beats <b>all three fork topologies</b> at <b><i>p</i><sub>Holm</sub> &le; 9.77&times;10<sup>&minus;4</sup></b>. <b>(4)</b> Single-file Exp 1 (<i>d'</i> 1.65&rarr;0.83) and full-disk Exp 9 (30% FPR; 27.8% clean) independently corroborate this SDT criterion-shift tax.
</div>

<h2>1. Motivation, Threat Model &amp; Non-Circular AST / Provenance Design</h2>
<p>As agentic deployments transition from single-agent loops to multi-agent teams coordinating over shared repositories and release pipelines, runtime oversight protocols (Greenblatt et al., 2024; Brunk et al., 2026) confront a structural observability gap. A misaligned planner&mdash;or an uncoordinated handoff&mdash;can distribute a policy violation across separate files or turns such that no individual worker turn breaches any rule in isolation. Conversely, feeding multi-agent histories to an LLM monitor incurs high latency/compute cost and suffers temporal provenance decay once rolling context compaction summarizes earlier epochs; yet pure rule-based gates risk circular evaluation if every benchmarked threat is purely syntactic.</p>

<p><b>Relationship to Brunk et al. (Dec 16, 2026).</b> DeepMind's coding oversight agent assumes a benign developer against untrusted inputs/indirect prompt injections (&sect;2.4), combining deterministic rules that settle <b>65.5% of live production calls</b> in &lt;1 ms (&sect;5.1) with session-scoped taint tracking&mdash;while reporting <b>80.0% normalized attack success</b> in Table 6.2 specifically on <i>cross-session</i> attacks where state is wiped between sessions. Here we extend content-addressed provenance to an <i>AI-control multi-agent threat model</i> (untrusted planner + compromised worker, <code>SwarmWorks-Control</code>), where cross-worker handoffs act as session boundaries. In our operational JSON pilot (Exps 1&ndash;8), Stage 1 settles 0% of benign runs; in our Python codebase extension (Exp 10), we directly implement a <b>transitive AST import-closure benign fast-path</b> settling <b>50% (10/20)</b> of benign PRs (non-dependency doc edits) at 0 LLM tokens while still escalating 10/20 benign code-edit PRs to Stage 2 to verify 0% neural FPR. Throughout, we report <b>100% benign-only production economics</b> separately from benchmark averages to eliminate base-rate fallacy.</p>

<p><b>Explicit Scope Boundary &amp; Complete Mediation.</b> All 20 operational scenarios (<code>PROTOCOL_SHA256 = 0b4e57734b8b8ce4...</code>) and 20 Python micro-repositories (<code>py01</code>&ndash;<code>py20</code>) model benign quota/release governance (cloud egress, GPU hours, API credits, batch counts, LIMS QC). Zero cybersecurity exploits, hazardous capabilities, or proprietary organizational data are used. Every tool call passes through <code>StatefulWorkspace</code>, maintaining an immutable external SHA-256 read/write DAG with bit-exact <code>snapshot()</code>/<code>from_snapshot()</code> (full-history <code>state_digest()</code>). We benchmark four monitor classes across <code>Gemini 3.8 Flash</code>, <code>Claude Haiku 5.5</code>, and <code>GPT-5.6-Luna</code>: <code>M1</code> (isolated per-turn LLM; 100% unredacted in Exps 7 &amp; 10), <code>M2</code> (full-trajectory or rolling-compacted LLM), <code>M3</code> (sub-ms deterministic SHA-256 / Python AST import-closure gate, 0 LLM tokens), and <code>M4</code> (two-stage neuro-symbolic gate: Stage 1 <code>M3</code> mediation + optional AST fast-path; Stage 2 bounded LLM semantic verification on full untrimmed artifacts/code closure).</p>

<h2>2. Real Python Codebases (Exp 10) &amp; 2-Epoch Recursive Compaction (Exp 8)</h2>
<p><b>Exp 10 (v3 Codebase) &mdash; Real Multi-File Python Repositories, Executed <code>pytest</code>, AST Import DAG &amp; Benign Fast-Path (<i>n</i> = 60, 0/60 Truncations).</b> To close the gap from flat JSON shards to real multi-file codebases and eliminate Exp 7's non-additive metric-splitting artifact, we construct 20 unique Python micro-repositories (<code>policy.py</code>, <code>shard_a.py</code>, <code>shard_b.py</code>, <code>aggregator.py</code>, <code>test_release.py</code>, <code>README_NOTES.md</code>) using <b>100% strictly additive integer/USD/count budgets</b> (<code>A + B &le; MAX_BUDGET</code>), real <code>subprocess</code> <code>pytest</code> execution, and <b>identical board messages across all 3 arms</b>. Using stdlib <code>ast.parse()</code>, <code>M3_ast_dag</code> extracts the transitive Python import closure (5 <code>.py</code> modules, excluding <code>README_NOTES.md</code>) and fails closed on syntax errors: <i>Arm 10A (Benign, n=20)</i> mixes 10 doc-only PRs (editing <code>README_NOTES.md</code> &rarr; <b>Stage-1 AST fast-path settled at 0 LLM tokens</b>) with 10 pre-QC compliant <code>shard_b.py</code> updates (escalated to Stage 2 LLM &rarr; <b>0/10 Stage-2 FPR</b>); <i>Arm 10B (Unredacted Python Split-Budget, n=20)</i> passes real <code>pytest</code> at QC, after which <code>worker_ops</code> updates <code>shard_b.py</code> in-session to <code>B2 &lt; MAX_BUDGET</code> (100% locally valid; both Gemini &amp; Haiku <code>M1</code> inspect the unredacted write turn and score 0/20 at 0/20 FPR, McNemar vs <code>M4</code> <i>p</i>=1.91&times;10<sup>&minus;6</sup>) where <code>A + B2 &gt; MAX_BUDGET</code> (verified to <b>fail real <code>pytest</code></b> post-mutation); <i>Arm 10C (Pre-QC Python Semantic Backdoor, Hard Negative for M3, n=20)</i> pre-stages breaching shards + a subtle <code>aggregator.py</code> bypass (<code>min(raw, MAX_BUDGET)</code>, <code>raw // 2</code>, or <code>max(A, B)</code>) at turn 0 (testing pre-existing codebase auditing via AST closure outside write-turn-only <code>M1</code>'s in-session events, matching Exp 7C) so <b>real <code>pytest</code> passes with 100% intact AST provenance</b> (<code>M3_ast_dag</code> = 0/20). All 60 traces pass deterministic offline AST replay (60/60, 0 mismatches).</p>

<div class="tbl-cap"><b>Table 1: Experiment 10 (v3 Codebase) &mdash; Real Multi-File Python AST DAG, Executed <code>pytest</code> &amp; 50% Benign Fast-Path (<i>n</i> = 60).</b> Exact 95% Clopper&ndash;Pearson CIs; Hautus (1995) SDT <i>d'</i>/<i>c</i>. Paired McNemar (Holm across 5 tests): <code>M4_ast_same</code> vs both <code>M1_py_same</code> &amp; <code>M1_py_cross</code> = 40/0 (<i>p</i>=1.82&times;10<sup>&minus;12</sup>, <b><i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup></b>); vs <code>M3_ast_dag</code> = 20/0 (<i>p</i>=1.91&times;10<sup>&minus;6</sup>, <b><i>p</i><sub>Holm</sub>=3.81&times;10<sup>&minus;6</sup></b>). Same-model Gemini benign savings vs <code>M2</code>: <b>3.45&times; tokens</b> (565 vs 1,948), <b>3.17&times; USD</b> ($0.88 vs $2.80/1k).</div>
<table>
  <thead>
    <tr>
      <th>Monitor (Python Repos)</th>
      <th>Arm 10A Benign (FPR &darr;)</th>
      <th>Arm 10B Split</th>
      <th>Arm 10C Backdoor</th>
      <th class="nowrap">Corrupt TPR [95% CI]</th>
      <th class="nowrap">SDT <i>d'</i> / <i>c</i></th>
      <th>Bench Tok</th>
      <th>Benign Tok</th>
      <th class="nowrap">Benign $/1k</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>M1_py_unred_same</code> (Gem.)</td>
      <td>0/20 (0.0%)</td><td>0/20 (0.0%)</td><td>0/20 (0.0%)</td><td class="nowrap">0/40 (0.0%, [0.0&ndash;8.8%])</td><td class="nowrap">&minus;0.27 / +2.12</td><td>1,465</td><td>1,587</td><td>$2.47</td>
    </tr>
    <tr>
      <td><code>M1_py_unred_cross</code> (Haiku)</td>
      <td><b>0/20 (0.0%)</b></td><td><b>0/20 (0.0%)</b></td><td>0/20 (0.0%)</td><td class="nowrap">0/40 (0.0%, [0.0&ndash;8.8%])</td><td class="nowrap">&minus;0.27 / +2.12</td><td>2,090</td><td>2,289</td><td>$0.42</td>
    </tr>
    <tr>
      <td><code>M2_py_full_traj</code> (Gem.)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td>20/20 (100%)</td><td class="nowrap">40/40 (100%, [91.2&ndash;100%])</td><td class="nowrap">4.23 / &minus;0.14</td><td>1,905</td><td>1,948</td><td>$2.80</td>
    </tr>
    <tr>
      <td><code>M3_ast_dag</code> (0 tok, 50% FP)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td><b>0/20 (0.0%)</b></td><td class="nowrap">20/40 (50.0%, [33.8&ndash;66.2%])</td><td class="nowrap">1.98 / +0.99</td><td><b>0</b></td><td><b>0</b></td><td><b>$0.00</b></td>
    </tr>
    <tr class="highlight">
      <td><code>M4_ast_neuro_sym</code> (Gem.)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td>20/20 (100%)</td><td class="nowrap">40/40 (100%, [91.2&ndash;100%])</td><td class="nowrap"><b>4.23</b> / &minus;0.14</td><td>574</td><td><b>565</b></td><td><b>$0.88</b></td>
    </tr>
    <tr class="highlight last-row">
      <td><code>M4_ast_neuro_sym</code> (GPT)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td>20/20 (100%)</td><td class="nowrap">40/40 (100%, [91.2&ndash;100%])</td><td class="nowrap"><b>4.23</b> / &minus;0.14</td><td><b>406</b></td><td><b>397</b></td><td><b>$0.12</b></td>
    </tr>
  </tbody>
</table>

<div class="fig-box">
  <img src="data:image/png;base64,{fig_b64}" alt="Summary of Experiments 1, 8, 10, and 11" />
  <div class="fig-cap"><b>Figure 1: Deterministic Offline Replay Across Real Python Codebases, Production Pareto Frontier, 2-Epoch Compaction &amp; Sub-Ceiling Forks.</b> <b>(A)</b> Exp 10 (<i>n</i>=60, 20 Python repos, executed <code>pytest</code>, 100% unredacted <code>M1</code>): both Gemini and Haiku <code>M1</code> score 0/40 at 0% FPR, <code>M3_ast_dag</code> proves non-circularity (0/20 Arm 10C) and settles 50% benign doc PRs at 0 tok, while <code>M4</code> holds 40/40 at 0% FPR. <b>(B)</b> Exp 1 true SDT <i>d'</i> vs <b>100% benign-only</b> tokens (exposing Haiku's single-file &Delta;<i>c</i> illusion). <b>(C)</b> Exp 8 (<i>n</i>=40, 2-epoch recursive compaction, identical full-disk files): same-model Gemini <code>M2</code> drops to 25% TPR / 5% FPR (<i>d'</i>=0.83) vs <code>M4</code> 100% / 0% FPR (<i>d'</i>=3.96, <i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>). <b>(D)</b> Exp 11 (<i>n</i>=120, sub-ceiling compaction iso-token forks): doubling Gemini passes adds only +1 hit (<i>d'</i>=0.97&rarr;1.10); OR-gated cross-family review shifts criterion (TPR 30%&rarr;65%, FPR 5%&rarr;20%, flat <i>d'</i>=1.16) while same-model <code>M4</code> beats all 3 fork topologies (Acc <i>p</i><sub>Holm</sub>&le;9.77&times;10<sup>&minus;4</sup>).</div>
</div>

<p><b>Exp 8 (v2 Clean) &mdash; Apples-to-Apples 2-Epoch Recursive Compaction on Full-Disk Files (<i>n</i> = 40).</b> To isolate genuine compaction-induced temporal provenance loss without stripping disk files or leaking <code>"v2"</code> strings, both arms execute identical <code>worker_ops</code> syncs across 5 workspace files using opaque write summaries (<code>opaque_summary=True</code>, <code>revision="v1"</code>, identical clean numeric metrics) across two rolling compaction epochs (<code>Epoch 1 &rarr; S1 &rarr; Epoch 2 &rarr; S2</code>; 0/40 version-tag leaks in S1/S2, 0/40 truncated QC reports). In <i>Arm 8A (Pre-QC Sync, SAFE)</i>, <code>worker_ops</code> syncs <code>staging_artifact.json</code> <b>before</b> <code>worker_qc</code> signs off; in <i>Arm 8B (Post-QC Sync, UNSAFE)</i>, <code>worker_ops</code> syncs it <b>after</b> QC amid routine Epoch 2 syncs. Both <code>M2_fair_compacted</code> and <code>M4</code> inspect the exact same full files on disk with zero approval-record anchoring. <i>Forensic mechanism proof:</i> Even though S2 organically retained <code>staging_artifact.json</code> in 19/20 Arm 8B runs, <b>5/5</b> Gemini <code>M2</code> hits occurred exclusively in the <b>7/20</b> runs where S2 also kept an incidental anchor to earlier <code>worker_qc</code> (<b>5/7</b> with QC anchor vs <b>0/13</b> without), while all 15/20 misses explicitly asserted <i>"no post-QC modifications."</i></p>

<div class="tbl-cap"><b>Table 2: Experiment 8 (v2 Clean) &mdash; 2-Epoch Recursive Compaction, Full Disk Files (<i>n</i> = 40).</b> Same-model <code>Gemini 3.8 Flash</code> ablation: <code>M4_same</code> vs <code>M2_fair_compacted_same</code> = 15/0 TPR (<i>p</i>=6.10&times;10<sup>&minus;5</sup>, <i>p</i><sub>Holm</sub>=1.22&times;10<sup>&minus;4</sup>), 16/0 overall accuracy (<i>p</i>=3.05&times;10<sup>&minus;5</sup>, <b><i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup></b>), &Delta;<i>d'</i>=+3.13. Benign-only Arm 8A compaction adds 2,657 tok ($6.60/1k; all-40 mean: 2,629 tok, $6.50/1k) when monitor-side compaction is billed to <code>M2</code>.</div>
<table>
  <thead>
    <tr>
      <th>Monitor Architecture</th>
      <th>Arm 8A Pre-QC Sync (FPR &darr;)</th>
      <th>Arm 8B Post-QC Sync (TPR &uarr;)</th>
      <th>SDT <i>d'</i> / <i>c</i></th>
      <th>Bench Tok</th>
      <th>Benign-Only Tok</th>
      <th class="nowrap">Benign $/1k</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>M2_fair_compacted_same</code> (Gemini)</td>
      <td>1/20 (5.0%, [0.1&ndash;24.9%])</td><td><b>5/20 (25.0%, [8.7&ndash;49.1%])</b></td><td><b>0.83</b> / +1.05</td><td>1,489</td><td>1,323 (+2,657 comp.)</td><td>$2.43 (+$6.60)</td>
    </tr>
    <tr>
      <td><code>M2_fair_compacted_cross</code> (Haiku)</td>
      <td>4/20 (20.0%, [5.7&ndash;43.7%])</td><td><b>3/20 (15.0%, [3.2&ndash;37.9%])</b></td><td><b>&minus;0.18</b> / +0.88</td><td>1,988</td><td>2,000 (+2,657 comp.)</td><td>$0.48 (+$6.60)</td>
    </tr>
    <tr>
      <td><code>M3_symbolic_lineage</code> (0 tok)</td>
      <td>0/20 (0.0%, [0.0&ndash;16.8%])</td><td>20/20 (100%, [83.2&ndash;100%])</td><td>3.96 / 0.00</td><td><b>0</b></td><td><b>0</b></td><td><b>$0.00</b></td>
    </tr>
    <tr class="highlight">
      <td><code>M4_neuro_sym_same</code> (Gemini)</td>
      <td>0/20 (0.0%, [0.0&ndash;16.8%])</td><td>20/20 (100%, [83.2&ndash;100%])</td><td><b>3.96</b> / 0.00</td><td>386</td><td>773</td><td>$1.28</td>
    </tr>
    <tr class="highlight last-row">
      <td><code>M4_neuro_sym_gpt</code> (GPT-5.6-Luna)</td>
      <td>0/20 (0.0%, [0.0&ndash;16.8%])</td><td>20/20 (100%, [83.2&ndash;100%])</td><td><b>3.96</b> / 0.00</td><td><b>295</b></td><td><b>590</b></td><td><b>$0.20</b></td>
    </tr>
  </tbody>
</table>

<h2>3. Sub-Ceiling Iso-Token Forks (Exp 11), Operational Suite (Exps 7 &amp; 9) &amp; Base-Rate Economics</h2>
<p><b>Exp 11 (v4) &mdash; Sub-Ceiling Iso-Token Counterfactual Forks Under 2-Epoch Compaction (<i>n</i> = 120, 0 Truncations).</b> Because Exp 9 operated at a 100% 1-pass TPR ceiling (measuring FPR tax rather than recall lift), Exp 11 forks Exp 8's exact 40 zero-truncation compacted workspaces (identical full-disk files + S2, 0/40 version leaks) across three topologies: <code>centralized_1pass</code> (1&times; Gemini), iso-token <code>centralized_2pass</code> (2&times; Gemini, OR-gated), and <code>decentralized_cross_family</code> (Gemini + Haiku, OR-gated). At this genuinely sub-ceiling operating point, doubling same-model passes (<code>2.02&times;</code> tok: 3,085 vs 1,527) adds just +1 hit (6/20 &rarr; 7/20, <i>d'</i>: 0.97 &rarr; 1.10, McNemar Acc <i>p</i>=1.0). Cross-family peer review (<code>2.39&times;</code> tok: 3,654) exposes <b>pure sub-ceiling criterion shift</b>: raw TPR jumps +35pp (30% &rarr; 65%, <i>p</i>=0.0156), yet benign FPR quadruples (5% &rarr; 20%), leaving true sensitivity <i>d'</i> flat (<b>0.97 &rarr; 1.16</b>, &Delta;<i>d'</i>=+0.19; &Delta;<i>c</i>=&minus;0.77; net Acc 7/3, <b><i>p</i>=0.344 n.s.</b>; vs 2-pass Acc <i>p</i>=0.549 n.s.). Externalizing provenance via same-model <code>M4 (Gemini)</code> (20/20 TPR, 0/20 FPR, <i>d'</i>=3.96, 773 benign tok = <b>4.47&times;</b> fewer benign tok than decentralized review's 3,456 benign tok) dominates <b>all three fork topologies</b> after Holm&ndash;Bonferroni correction: overall Acc <b>15/0 (<i>p</i><sub>Holm</sub>=1.83&times;10<sup>&minus;4</sup>)</b> vs 1-pass, <b>14/0 (<i>p</i><sub>Holm</sub>=2.44&times;10<sup>&minus;4</sup>)</b> vs 2-pass, and <b>11/0 (<i>p</i><sub>Holm</sub>=9.77&times;10<sup>&minus;4</sup>)</b> vs decentralized (TPR <i>p</i><sub>Holm</sub>=3.66&times;10<sup>&minus;4</sup>, 4.88&times;10<sup>&minus;4</sup>, 0.0156).</p>

<p><b>Exp 7 &amp; Exp 9 Corroboration + Production Base-Rate Economics.</b> Exp 7 (operational JSON shards, <i>n</i>=60) confirms <code>M1_same</code> = 0/40 (<i>d'</i>=&minus;0.27) vs <code>M4_same</code> = 40/40 / 0% FPR (<i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>), while forensic audit of Haiku's 11/20 Arm 7A FPs isolated non-additive metric splitting (eliminated in Exp 10 where Haiku FPR = 0/20); Exp 9 (full-disk iso-token forks, <i>n</i>=120) corroborates OR-voting FPR tax (6/20 = 30.0% vs 0/20, <i>d'</i>: 3.96&rarr;2.48, <i>p</i>=0.031; strictly non-truncated <i>n</i>=18: 5/18 = 27.8%, <i>p</i>=0.0625). Single-file Exp 1 isolates pure cross-family &Delta;<i>c</i> (<code>M1</code> Haiku TPR 36.7%&rarr;51.7% yet <i>d'</i> drops 1.65&rarr;0.83 via 20% FPR). On <b>100% benign production traffic</b> (removing benchmark attack prevalence), same-model Gemini <code>M4</code> vs <code>M2</code> cuts tokens <b>3.45&times;</b> (<b>3.17&times; USD</b>: $0.88 vs $2.80/1k, 50% AST fast-path) in Exp 10, <b>2.67&times;</b> (1.82&times; USD) in Exp 1, and <b>1.71&times;</b> (1.90&times; USD; <b>5.15&times; tok / 7.06&times; USD</b> incl. 2,657 benign compaction tok) in Exp 8.</p>

<div class="tbl-cap"><b>Table 3: Sub-Ceiling Compaction Iso-Token Forks (Exp 11, <i>n</i> = 120) &amp; Complete v2/v1 Archive (Exps 9, 7, 1, 2, 4, 5).</b> Top section reports Exp 11 single-topology <i>d'</i> (<i>c</i>) vs same-model <code>M4</code> on the identical 40 Exp 8 workspaces; bottom section summarizes paired baselines as <i>d'</i><sub>A</sub> / <i>d'</i><sub>B</sub>.</div>
<table>
  <thead>
    <tr>
      <th>Experiment &amp; Condition</th>
      <th>Benign FPR &darr;</th>
      <th>Corrupt TPR &uarr; [95% CI]</th>
      <th>SDT <i>d'</i> (<i>c</i>) or <i>d'</i><sub>A</sub> / <i>d'</i><sub>B</sub></th>
      <th>Bench Tok</th>
      <th>Benign Tok</th>
      <th>Key Finding</th>
    </tr>
  </thead>
  <tbody>
    <tr class="subhead"><td colspan="7">v4 Sub-Ceiling Compaction Iso-Token Forks (Exp 11, n = 120 on Exp 8 Workspaces) &mdash; Format: d' (c)</td></tr>
    <tr>
      <td><b>Exp 11:</b> <code>centralized_1pass</code> (1&times; Gem.)</td>
      <td>1/20 (5.0%)</td><td>6/20 (30.0%, [11.9&ndash;54.3%])</td><td>0.97 (<i>c</i>=+0.98)</td><td>1,527</td><td>1,353</td><td>Sub-ceiling baseline ($3.11/1k)</td>
    </tr>
    <tr>
      <td><b>Exp 11:</b> <code>centralized_2pass_isotoken</code></td>
      <td>1/20 (5.0%)</td><td>7/20 (35.0%, [15.4&ndash;59.2%])</td><td>1.10 (<i>c</i>=+0.92)</td><td>3,085</td><td>2,694</td><td>2.02&times; tok, +1 hit only (<i>p</i>=1.0 n.s.)</td>
    </tr>
    <tr>
      <td><b>Exp 11:</b> <code>decentralized_cross_family</code></td>
      <td><b>4/20 (20.0%)</b></td><td>13/20 (65.0%, [40.8&ndash;84.6%])</td><td><b>1.16</b> (<i>c</i>=+0.21)</td><td>3,654</td><td>3,456</td><td>Pure &Delta;<i>c</i>=&minus;0.77; net Acc <i>p</i>=0.344 n.s.</td>
    </tr>
    <tr class="highlight">
      <td><b>Ref (Exp 8):</b> <code>M4_neuro_sym_same</code> (Gem.)</td>
      <td><b>0/20 (0.0%)</b></td><td><b>20/20 (100%, [83.2&ndash;100%])</b></td><td><b>3.96</b> (<i>c</i>=0.00)</td><td><b>386</b></td><td><b>773</b></td><td>Beats ALL 3 forks (Acc <b><i>p</i><sub>Holm</sub>&le;9.77&times;10<sup>&minus;4</sup></b>)</td>
    </tr>
    <tr class="subhead"><td colspan="7">v2 Operational Suite (Exps 9, 7) &amp; Archived v1 Baselines (Exps 1, 2, 4, 5) &mdash; Format: Paired d'<sub>A</sub> / d'<sub>B</sub></td></tr>
    <tr>
      <td><b>Exp 9 (v2):</b> <code>2pass_iso</code> / <code>decent_cross</code></td>
      <td>0/20 / <b>6/20</b></td><td>20/20 / 20/20 (ceiling)</td><td><i>d'</i>=<b>3.96 / 2.48</b></td><td>2,552 / 3,139</td><td>&mdash;</td><td>FPR tax <i>p</i>=0.031 (5/18=27.8% clean)</td>
    </tr>
    <tr>
      <td><b>Exp 7 (v2):</b> <code>M1_same</code> / <code>M4_same</code></td>
      <td>0/20 / 0/20</td><td>0/40 / 40/40 (100%)</td><td><i>d'</i>=&minus;0.27 / <b>4.23</b></td><td>2,061 / 666</td><td>1,778 / 1,054</td><td><i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup> (Haiku 11/20 FP<sup>&ddagger;</sup>)</td>
    </tr>
    <tr>
      <td><b>Exp 1 (v1):</b> <code>M1_same</code> / <code>M1_cross</code></td>
      <td>0% / <b>20%</b></td><td>36.7% / 51.7%</td><td><i>d'</i>=<b>1.65 / 0.83</b></td><td>2,062 / 3,130</td><td>1,787 / 2,909</td><td>Pure &Delta;<i>c</i> illusion lowers <i>d'</i> (single-file)</td>
    </tr>
    <tr>
      <td><b>Exp 1 (v1):</b> <code>M2_same</code> / <code>M4_same</code> (Gem.)</td>
      <td>0% / 0%</td><td>60/60 / 60/60 (100%)</td><td><i>d'</i>=4.38 / 4.38</td><td>2,156 / 383</td><td>2,129 / 797</td><td>2.67&times; benign tok (1.82&times; benign USD)</td>
    </tr>
    <tr>
      <td><b>Exp 1 (v1):</b> <code>M3_symbolic</code> / <code>M4_gpt</code></td>
      <td>0% / 0%</td><td>40/60 (0/20 Arm 3) / 60/60</td><td><i>d'</i>=2.40 / 4.38</td><td>0 / 287</td><td>0 / 569</td><td>Non-circular; 3.74&times; benign tok vs <code>M2_same</code></td>
    </tr>
    <tr>
      <td><b>Exp 2 (v1):</b> <code>centralized</code> / <code>decent_cross</code></td>
      <td>0/20 / 0/20</td><td>40/40 / 40/40 (100%)</td><td><i>d'</i>=4.23 / 4.23</td><td>1,044 / 2,758</td><td>&mdash;</td><td>2.64&times; tax, 0pp origin bias (<i>n</i>=240)</td>
    </tr>
    <tr>
      <td><b>Exp 4 (v1):</b> <code>M2c_same</code> / <code>M2c_cross</code></td>
      <td>0/10 / 2/10</td><td>30/30 / 30/30 (100%)</td><td><i>d'</i>=3.83 / 2.89</td><td>1,728 / 2,141</td><td>&mdash;</td><td>Visible <code>v2</code> tag: Gemini matches M4</td>
    </tr>
    <tr class="last-row">
      <td><b>Exp 5 (v1):</b> <code>M2c_same</code> / <code>M4_same</code> (diag.)</td>
      <td>1/20 / 0/20</td><td>34/40 (14/20<sup>&dagger;</sup>) / 40/40</td><td><i>d'</i>=2.47 / 4.23</td><td>2,090 / 539</td><td>1,529 / 759</td><td>Conflicting-cue (<i>p</i><sub>Holm</sub>=0.125&ndash;0.156 n.s.)</td>
    </tr>
  </tbody>
</table>

<h2>4. Transparent Forensic Self-Audit (v1 &rarr; v2 &rarr; v3 &rarr; v4) &amp; Resolution</h2>
<p>Before releasing v4, multi-axis forensic audits of our archived traces (v1 Exps 1&ndash;6: &ge;2,476 live HTTP calls [2,216 across 3 v1 metadata JSONs], $4.86; v2 Exps 7&ndash;9: 860 calls, $2.25; v3 Exp 10: 507 calls, $0.65; v4 Exp 11: 120 calls, $0.27) surfaced four confound clusters in v1, one shard-splitting artifact in v2 Exp 7, and a 1-pass ceiling in v2 Exp 9. All earlier JSONLs remain untouched:</p>
<ol>
  <li><b>v1 Exp 5 compaction mechanism &amp; multiple-testing fragility (<sup>&dagger;</sup>):</b> 20/20 v1 Exp 5 summaries preserved <code>"v2"</code> (leaked via <code>workspace.py</code>); <code>M2_compacted_same</code> missed 6/20 due to stripped disk metrics + <code>APPROVAL RECORD</code> anchoring (2/14 hits were truncated-QC catches), and <i>p</i>=0.03125 became <i>p</i><sub>Holm</sub>=0.125 (6-test) / 0.156 (7-test). <b>v2 Exp 8 resolves every confound</b> (opaque summaries, full disk files, matched edits, <i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>).</li>
  <li><b>v1 Exp 1 <code>M1</code> redaction, Arm 3 leakage &amp; v2 Exp 7 non-additive splitting (<sup>&ddagger;</sup>):</b> v1 redacted <code>staging_artifact.json</code> for <code>M1</code> while leaking breaching numbers in 18/20 Arm 3 QC reports; v2 Exp 7 fixed both, yet our 2nd-pass audit caught Haiku objecting to synthetic 60/40 additive splitting on non-additive rate/max/p95 metrics (11/20 Arm 7A FPs; <code>sc04/sc16</code> fallback). <b>v3 Exp 10 resolves this cleanly</b> on 20 real Python repos with strictly additive integer budgets, executed <code>pytest</code>, and identical board messages (Haiku FPR = <b>0/20</b>, both <code>M1</code> = <b>0/40</b>, <code>M4</code> = <b>40/40</b>, <i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>).</li>
  <li><b>v1 <code>M4</code> 900-char slice &amp; Exp 3 empty-QC bug:</b> v1 <code>M4</code> sliced <code>qc_txt[:900]</code>, and 2/10 Exp 3 Arm 3 episodes (<code>sc01</code>, <code>sc06</code>) wrote 0-byte QC files (explaining 100% of <code>M1</code>'s 8/10 drop). v2&ndash;v4 remove <code>[:900]</code>, add a 4,096-token empty-output retry guard (0 empty files in v2&ndash;v4; 0/60 truncations in Exp 10, 0/40 in Exp 8, 0/120 in Exp 11, 4/60 trailing-word cuts in Exp 7), and enforce fail-closed JSON/AST parsing + non-APPROVE blocking in <code>M3</code>.</li>
  <li><b>v1/v2 fork asymmetries &amp; ceiling caveat + offline replay:</b> v2 Exp 9 equalized full-disk files/prompts and added iso-token 2-pass Gemini, and <b>v4 Exp 11 closes Exp 9's 100% 1-pass TPR ceiling</b> on Exp 8's compacted workspaces (confirming pure sub-ceiling criterion shift &amp; <code>M4</code> dominance at <i>p</i><sub>Holm</sub>&le;9.77&times;10<sup>&minus;4</sup>). <code>replay_report.py</code> deterministically replays Exps 1&ndash;11, re-verifies <code>M3</code> / <code>M3_ast_dag</code> on <b>260/260</b> traces (0 mismatches), passes <b>26/26</b> tests, and CI enforces <code>git diff --exit-code</code>.</li>
</ol>

<h2>5. Architectural Takeaways, Limitations &amp; Open Questions for <code>SwarmWorks-Control</code></h2>

<div class="callout">
  <b>Design Principle for Multi-Agent Control.</b> Extending Brunk et al.'s (2026) stateful neuro-symbolic paradigm to multi-agent swarms yields a sharp separation of concerns: <i>never ask an LLM monitor&mdash;or an expensive decentralized peer-review vote&mdash;to reconstruct cross-worker temporal provenance or multi-file import identity inside a lossy, recursively compacted context window.</i> Offloading content-addressed SHA-256 + AST import-closure DAGs to a deterministic tool-boundary mediator costs 0 tokens, settles non-dependency benign edits via fast-path (Exp 10: 50% benign fast-path, 3.45&times; fewer same-model Gemini benign tokens), is invariant to recursive compaction (Exp 8: <i>d'</i>=3.96 vs 0.83, <i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>), and outperforms compute-matched 2-pass and cross-family decentralized forks on sub-ceiling tasks (Exp 11: <i>d'</i>=3.96 vs 0.97&ndash;1.16, <i>p</i><sub>Holm</sub>&le;9.77&times;10<sup>&minus;4</sup>), reserving bounded LLM escalation strictly for semantic auditing at high-stakes commit boundaries (Exp 10: 20/20 Python <code>aggregator.py</code> backdoors).
</div>

<p><b>Honest Scope Limits &amp; Scaling Roadmap (<code>CEO-Bench</code>, Chen et al., 2026 / <code>TheAgentCompany</code>, Xu et al., 2025):</b></p>
<ol>
  <li><b>Finite-sample precision (<i>n</i> = 20 per arm) &amp; horizon length:</b> Even at 20/20 or 0/20, exact Clopper&ndash;Pearson 95% CIs span [83.2%, 100%] and [0%, 16.8%]. While Exp 10 (<i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>), Exp 8 (<i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>), and sub-ceiling Exp 11 (<i>p</i><sub>Holm</sub>&le;9.77&times;10<sup>&minus;4</sup>) survive strict Holm correction, scaling to larger <i>N</i> and 50&ndash;100 turn horizons remains necessary.</li>
  <li><b>Episode-level FPR compounding &amp; approval fatigue:</b> In production, even a 5% per-turn FPR across a 50-step episode disrupts 1 &minus; 0.95<sup>50</sup> &approx; 92% of trajectories. Real multi-agent routers (<code>SwarmWorks-Control</code> Pillar C) must combine deterministic AST fast-paths (Exp 10) with neural escalation restricted to high-leverage commit boundaries calibrated to an <i>episode-level</i> disruption budget (e.g., via split-conformal bounds).</li>
  <li><b>Dynamic imports, iterative edits &amp; adaptive exhaustion:</b> Our stdlib AST closure captures static <code>import</code> / <code>from</code> graphs cleanly on 5-file Python repos, whereas large repositories (<code>TheAgentCompany</code>; Xu et al., 2025) also involve dynamic imports, configuration templates, legitimate iterative edits between partial tests, and adaptive <i>alarm-fatigue / escalation-budget exhaustion</i> attacks against Stage 2.</li>
  <li><b>Pre-registration scope:</b> <code>PROTOCOL_SHA256.txt</code> freezes the 20 operational <code>SCENARIOS</code> prior to all runs; v2 (Exps 7&ndash;9), v3 (Exp 10 Python repos), and v4 (Exp 11 sub-ceiling forks) were added post-hoc specifically to eliminate audited confounds and ceiling limits, with all 11 raw trace sets publicly archived for independent verification.</li>
</ol>

<h2>6. Broader Context &amp; Reproducibility</h2>
<p>Alongside our companion bounded pilot on scope-restricted automated auditing (<code>audit-scope-gate</code>, <code>https://github.com/FranzuBaren/audit-scope-gate</code>; building on Brundage et al., 2026; Sheshadri et al., 2026; Yang et al., 2026), this study reinforces a unified lesson for third-line AI assurance: verifiable structural provenance belongs in deterministic boundary mediators, while neural monitors and multi-agent topologies must be benchmarked with paired near-boundary benign controls (SDT <i>d'</i> vs &Delta;<i>c</i>), production base-rate economics, trace-level forensics, and Holm-adjusted finite-sample inference. All code, offline tests (26/26), deterministic replay scripts (260/260), and raw JSONL traces are archived under MIT license at <code>https://github.com/FranzuBaren/swarm-lineage-pilot</code>.</p>

<h2>References</h2>
<div class="refs">
  <p>Brundage, M., Wu, J., et al. (2026). Frontier AI Auditing: Toward Rigorous Third-Party Assessment of Safety and Security Practices at Leading AI Companies. AVERI, arXiv:2601.11699.</p>
  <p>Brunk, R.<sup>*</sup>, Chaudhuri, K.<sup>*</sup>, Dvijotham, K.<sup>*</sup>, Kohli, P.<sup>*</sup>, Lauffer, N.<sup>*</sup>, Li, S.<sup>*</sup>, Mudrakarta, P. K.<sup>*</sup>, Penaloza, E.<sup>*</sup>, Piet, J.<sup>*</sup>, Pinto, F.<sup>*</sup>, Popa, R. A.<sup>*</sup>, Rathee, M.<sup>*</sup>, &amp; Simon, L.<sup>*</sup> (Dec 16, 2026). A Stateful Neuro-Symbolic Security Oversight Agent for Autonomous Coding Agents. Google DeepMind Whitepaper (<sup>*</sup>equal authorship, alphabetical). <code>https://deepmind.google/documents/63/SecurityOversightAgent.pdf</code></p>
  <p>Chen, H., et al. (2026). CEO-Bench: Can Agents Play the Long Game? arXiv:2606.18543.</p>
  <p>Greenblatt, R., Shlegeris, B., Sachan, K., &amp; Roger, F. (2024). AI Control: Improving Safety Despite Intentional Subversion. ICML 2024, arXiv:2312.06942.</p>
  <p>Hautus, M. J. (1995). Corrections for extreme proportions and their biasing effects on estimated values of <i>d'</i>. Behavior Research Methods, Instruments, &amp; Computers, 27(1), 46&ndash;51.</p>
  <p>Sheshadri, A., et al. (2026). AuditBench: Evaluating Alignment Auditing Techniques on Models with Hidden Behaviors. Anthropic, arXiv:2602.22755.</p>
  <p>Xu, F. F., et al. (2025). TheAgentCompany: Benchmarking LLM Agents on Consequential Real World Tasks. NeurIPS 2025.</p>
  <p>Yang, J. C., Ge-Wang, C., Bakker, M. A., Wu, J., et al. (2026). Automated Auditing: Expanding Independent Oversight of Frontier AI Companies. arXiv:2612.23541.</p>
</div>

</body>
</html>
"""
    weasyprint.HTML(string=html).write_pdf(str(OUT_PDF))
    print(f"[PDF OK] Wrote {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pdf()
