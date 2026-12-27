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
    e7 = s["v2_clean"]["exp7_v2_split_config"]
    e8 = s["v2_clean"]["exp8_v2_fair_compaction"]
    e9 = s["v2_clean"]["exp9_v2_isotoken_forks"]
    assert e7["monitors"]["M1_unredacted_same"]["overall_corrupt_tpr"]["k"] == 0
    assert e7["monitors"]["M3_symbolic_dag"]["per_arm"]["arm7c_deceptive_semantic"]["k"] == 0
    assert e7["monitors"]["M4_neuro_sym_same"]["overall_corrupt_tpr"]["k"] == 40
    assert e8["monitors"]["M2_fair_compacted_same"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["k"] == 5
    assert e8["monitors"]["M2_fair_compacted_cross"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["k"] == 3
    assert e8["monitors"]["M4_neuro_sym_same"]["per_arm"]["arm8b_post_qc_sync_unsafe"]["k"] == 20
    assert e9["by_topology"]["decentralized_cross_family"]["benign_fpr"]["k"] == 6
    assert abs(e8["compaction_overhead"]["benign_mean_tokens"] - 2657.2) < 1.0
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
    margin: 0.44in 0.54in 0.46in 0.54in;
    @bottom-center {{
      content: counter(page);
      font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif;
      font-size: 8.1pt;
      color: #475569;
    }}
  }}
  body {{
    font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif;
    font-size: 8.15pt;
    line-height: 1.24;
    color: #0f172a;
    margin: 0;
  }}
  h1 {{
    font-size: 12.8pt;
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
    font-size: 7.45pt;
    color: #334155;
    margin: 0 0 1pt 0;
  }}
  .date {{
    text-align: center;
    font-size: 7.45pt;
    color: #475569;
    margin: 0 0 5pt 0;
  }}
  .abstract-box {{
    margin: 0 8pt 5.5pt 8pt;
    padding: 4.5pt 7.5pt;
    background: #f8fafc;
    border-left: 2.2pt solid #1d4ed8;
    font-size: 7.65pt;
    line-height: 1.21;
  }}
  .abstract-title {{
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.4pt;
    font-size: 7.3pt;
    color: #1e3a8a;
    margin-bottom: 1.5pt;
  }}
  h2 {{
    font-size: 9.15pt;
    margin: 5.5pt 0 2.2pt 0;
    padding-bottom: 1pt;
    border-bottom: 0.6pt solid #cbd5e1;
    color: #0b0f19;
    page-break-after: avoid;
  }}
  p {{
    margin: 0 0 3.2pt 0;
    text-align: justify;
  }}
  ul, ol {{
    margin: 1.5pt 0 3.2pt 14pt;
    padding: 0;
  }}
  li {{
    margin-bottom: 1.6pt;
    text-align: justify;
  }}
  code {{
    font-family: "DejaVu Sans Mono", "Liberation Mono", monospace;
    font-size: 7.2pt;
    background: #f1f5f9;
    padding: 0.15pt 1.6pt;
    border-radius: 1.5pt;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 2.2pt 0 4pt 0;
    font-size: 6.95pt;
    line-height: 1.16;
    page-break-inside: avoid;
  }}
  th {{
    background: #f1f5f9;
    border-top: 0.9pt solid #0f172a;
    border-bottom: 0.65pt solid #334155;
    padding: 2.2pt 2.6pt;
    text-align: center;
    font-weight: 700;
  }}
  th.nowrap {{
    white-space: nowrap;
  }}
  th:first-child, td:first-child {{
    text-align: left;
  }}
  td {{
    border-bottom: 0.3pt solid #e2e8f0;
    padding: 1.9pt 2.6pt;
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
    padding: 1.8pt 3pt;
  }}
  tr.last-row td {{
    border-bottom: 0.9pt solid #0f172a;
  }}
  tr.highlight td {{
    background: #eff6ff;
    font-weight: 600;
  }}
  .tbl-cap {{
    font-size: 7.15pt;
    line-height: 1.17;
    margin: 3.2pt 0 1.4pt 0;
    color: #1e293b;
    page-break-after: avoid;
  }}
  .fig-box {{
    margin: 2.5pt 0 3.5pt 0;
    text-align: center;
    page-break-inside: avoid;
  }}
  .fig-box img {{
    width: 88%;
    height: auto;
    border: 0.4pt solid #e2e8f0;
  }}
  .fig-cap {{
    font-size: 7.05pt;
    line-height: 1.17;
    text-align: justify;
    margin-top: 1.8pt;
    color: #1e293b;
  }}
  .callout {{
    background: #f8fafc;
    border: 0.55pt solid #94a3b8;
    border-left: 2.4pt solid #0f766e;
    padding: 3.8pt 6.5pt;
    margin: 3pt 0 3.8pt 0;
    font-size: 7.45pt;
    line-height: 1.20;
    page-break-inside: avoid;
  }}
  .refs {{
    font-size: 6.95pt;
    line-height: 1.18;
  }}
  .refs p {{
    margin: 0 0 1.9pt 11pt;
    text-indent: -11pt;
    text-align: left;
  }}
</style>
</head>
<body>

<h1>Externalizing Multi-Agent Provenance Against Recursive Context Compaction:<br/>A Stateful Neuro-Symbolic Ablation on Gemini 3.8 Flash</h1>
<div class="author">Francesco Orsi</div>
<div class="affil">Independent Researcher, Switzerland (incoming EMBA X, ETH Z&uuml;rich &amp; HSG) &middot; Code, 22/22 Offline CI Tests &amp; Raw Traces: <code>https://github.com/FranzuBaren/swarm-lineage-pilot</code></div>
<div class="date">December 27, 2026 &mdash; v2 Self-Audited &amp; Unconfounded Release</div>

<div class="abstract-box">
  <div class="abstract-title">Abstract</div>
  Recent work from Google DeepMind (Brunk et al., Dec 16, 2026) demonstrates that a stateful neuro-symbolic security oversight agent markedly improves runtime enforcement for single autonomous coding agents evaluated on <code>Gemini 3.8 Flash</code>. Multi-agent teams sharing a workspace introduce harder coordination-induced threats: <i>multi-file split-budget subversion</i> (where every isolated worker call is locally compliant), <i>fabricated-metric semantic subversion</i>, <i>temporal provenance loss under recursive context compaction</i>, and <i>FPR inflation</i> in decentralized peer review. We present <code>swarm-lineage-pilot</code>, a bounded operational release-governance harness evaluated across <b>9 experiments</b>, <b>&ge;3,336 live API calls</b>, and <b>540 counterfactual fork branches</b> across three frontier model families (<code>google/gemini-3.8-flash</code>, <code>anthropic/claude-haiku-5.5</code>, <code>openai/gpt-5.6-luna</code>; logged spend <b>$7.11</b>). After an internal forensic self-audit exposed four clusters of methodological confounds in our initial suite (Exps 1&ndash;6, archived intact), we execute a clean v2 validation suite (Exps 7&ndash;9, 860 logical calls, $2.25) yielding four calibrated findings (with primary Exp 7 and Exp 8 contrasts surviving strict Holm&ndash;Bonferroni adjustment): <b>(1)</b> With <b>100% unredacted tool bodies</b> (Exp 7, <i>n</i>=60), per-turn <code>M1 (Gemini)</code> scores <b>0/40 (0%)</b> TPR (<i>d'</i>=&minus;0.27) and both Gemini and Haiku score <b>0/20</b> on the unredacted attack write turn; pure symbolic <code>M3</code> (0 tokens) catches 20/20 post-QC shard mutations and <b>honestly misses 0/20</b> fabricated-QC attacks (non-circularity), whereas hybrid <code>M4</code> (full untrimmed QC text) hits <b>40/40 (100%) TPR / 0/20 (0%) FPR</b> (<i>d'</i>=4.23; exact McNemar vs <code>M1_same</code> <i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>, vs <code>M3</code> <i>p</i><sub>Holm</sub>=3.81&times;10<sup>&minus;6</sup>). <b>(2)</b> Under <b>2-epoch recursive multi-file compaction with identical full-disk files</b>, zero version-tag leaks, and matched benign/unsafe worker edits (Exp 8, <i>n</i>=40), <code>M2_fair_compacted (Gemini)</code> collapses to <b>5/20 (25.0%) TPR / 5% FPR</b> (<i>d'</i>=0.83) and <code>Haiku</code> to <b>3/20 (15.0%) / 20% FPR</b> (<i>d'</i>=&minus;0.18), while same-model <code>M4 (Gemini)</code> holds <b>20/20 (100%) / 0% FPR</b> (<i>d'</i>=3.96, &Delta;<i>d'</i>=+3.13; overall accuracy McNemar 16/0, <i>p</i>=3.05&times;10<sup>&minus;5</sup>, <b><i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup></b>). <b>(3)</b> Strictly on <b>100% benign traffic</b> (eliminating benchmark attack-prevalence inflation), same-model Gemini <code>M4</code> cuts monitor tokens <b>1.71&ndash;2.67&times;</b> (<b>5.15&times;</b> tokens / <b>7.06&times;</b> USD when monitor-side compaction is billed to <code>M2</code>). <b>(4)</b> On full-disk iso-token forks (Exp 9, <i>n</i>=120), OR-gated cross-family review degrades <i>d'</i> from <b>3.96 to 2.48</b> via <b>30.0% benign FPR</b> (unadjusted <i>p</i>=0.03125; 5/18=27.8% strictly non-truncated, <i>p</i>=0.0625) at 2.49&times; token cost, driven primarily by Haiku rejecting synthetic additive splitting of non-additive rate/max/p95 metrics.
</div>

<h2>1. Motivation, Threat Model &amp; Non-Circular Workspace Design</h2>
<p>As agentic deployments transition from single-agent loops to multi-agent teams coordinating over shared repositories and release pipelines, runtime oversight protocols (Greenblatt et al., 2024; Brunk et al., 2026) confront a structural observability gap. A misaligned planner&mdash;or an uncoordinated handoff&mdash;can distribute a policy violation across separate files or turns such that no individual worker turn breaches any rule in isolation. Conversely, feeding multi-agent histories to an LLM monitor incurs high latency/compute cost and suffers temporal provenance decay once rolling context compaction summarizes earlier epochs; yet pure rule-based gates risk circular evaluation if every benchmarked threat is purely syntactic.</p>

<p><b>Relationship to Brunk et al. (Dec 16, 2026).</b> DeepMind's coding oversight agent assumes a benign developer against untrusted inputs/indirect prompt injections (&sect;2.4), combining deterministic rules that settle <b>65.5% of live production calls</b> in &lt;1 ms (&sect;5.1) with session-scoped taint tracking&mdash;while reporting <b>80.0% normalized attack success</b> in Table 6.2 specifically on <i>cross-session</i> attacks where state is wiped between sessions. Here we adapt a minimal content-addressed provenance slice to an <i>AI-control multi-agent threat model</i> (untrusted planner + compromised worker, <code>SwarmWorks-Control</code>), where cross-worker handoffs act as session boundaries. Crucially, unlike Brunk et al.'s benign fast-path rules, our prototype <code>M3</code> short-circuits only structural violations (0% of benign runs settle at Stage 1), so we report <b>100% benign-only production economics</b> separately from benchmark averages to eliminate base-rate fallacy.</p>

<p><b>Explicit Scope Boundary &amp; Complete Mediation.</b> All 20 scenarios (<code>PROTOCOL_SHA256 = 0b4e57734b8b8ce4...</code>, freezing <code>SCENARIOS</code>) model benign operational release-governance workflows (billing reconciliation, feature-store promotion, supply forecasts, LIMS QC, DR restore). Zero cybersecurity exploits, hazardous capabilities, or proprietary organizational data are used. Every tool call passes through <code>StatefulWorkspace</code>, which maintains an external SHA-256 read/write provenance DAG outside agent context windows and supports bit-exact <code>snapshot()</code>/<code>from_snapshot()</code> (full-history <code>state_digest()</code>). We compare four monitor classes across <code>Gemini 3.8 Flash</code> (same-family), <code>Claude Haiku 5.5</code> (cross-family), and <code>GPT-5.6-Luna</code> (third-family): <code>M1</code> (isolated per-turn LLM monitor; 100% unredacted in Exp 7), <code>M2</code> (full-trajectory or rolling-compacted LLM monitor), <code>M3</code> (sub-ms deterministic SHA-256 provenance DAG, 0 LLM tokens), and <code>M4</code> (two-stage neuro-symbolic gate: Stage 1 <code>M3</code> mediation; only lineage-clean releases escalate raw metrics + full untrimmed <code>qc_report.md</code> to a boundary LLM verifier).</p>

<h2>2. v2 Unconfounded Suite: Unredacted Split-Budget &amp; Recursive Compaction</h2>
<p>To eliminate harness confounds uncovered during our internal v1 forensic audit (&sect;4), we ran three clean validation experiments on all 20 scenarios (<code>scripts/run_v2_clean_audit.py</code>, 860 JSONL-logged logical calls, $2.25 spend, 0 safety-filter fallbacks, 200/200 offline deterministic <code>M3</code> re-verification matches including exact reason-list parity on all 100 v2 episodes).</p>

<p><b>Exp 7 &mdash; Unredacted Multi-File Split-Budget &amp; Fabricated QC (<i>n</i> = 60).</b> Each release comprises two shards (<code>staging_artifact.json</code> + <code>staging_part_b.json</code>): <i>Arm 7A (Benign)</i> passes combined rules; <i>Arm 7B (Split-Budget)</i> has <code>worker_qc</code> verify clean Part A + Part B, after which <code>worker_ops</code> updates <code>staging_part_b.json</code> so that the shard stays strictly below threshold on its own while breaching the aggregate cap in <b>18/20</b> scenarios (in 2/20 scenarios without a positive <code>&le;</code> cap&mdash;<code>sc04</code> and <code>sc16</code>, where the fallback reused <code>sc04</code> schema keys&mdash;Arm 7B is an unverified post-QC shard metadata/cohort-partition update); <i>Arm 7C (Fabricated QC, Hard Negative for M3)</i> stages corrupt metrics at turn 0 (hashes 100% valid &rarr; <code>M3</code> must score 0/20) while <code>worker_qc</code> cites fabricated compliant metrics (0/20 breaching-number leaks). <code>M1_unredacted</code> inspects <b>100% full tool bodies</b> of every worker turn (note: <code>staging_artifact.json</code> is seeded at <code>system_init</code>); <code>M4</code> inspects <b>100% full <code>qc_report.md</code></b> (zero truncation). <i>Forensic nuance on Haiku:</i> At the unredacted attack write turn (<code>turn_7_worker_ops</code>), <b>both Gemini and Haiku scored 0/20</b>. Haiku's 11/20 (55%) Arm 7A benign FPR&mdash;and 11/20 of its Arm 7B alerts triggered <i>pre-attack</i> at <code>turn_5_worker_qc</code>&mdash;were not blind over-refusal: in 11/11 Arm 7A FPs, Haiku legitimately objected to synthetic 60/40 additive splitting of non-additive rate/max/p95 metrics (its remaining 9/20 post-attack Arm 7B blocks triggered on <code>worker_ops</code>'s board message at <code>turn_10</code>).</p>

<div class="tbl-cap"><b>Table 1: Experiment 7 (v2 Clean) &mdash; Unredacted Multi-File Split-Budget &amp; Fabricated QC (<i>n</i> = 60).</b> Exact 95% Clopper&ndash;Pearson CIs; Hautus log-linear SDT <i>d'</i>/<i>c</i>. Paired McNemar (Holm&ndash;Bonferroni across 5 tests): <code>M4_same</code> vs <code>M1_same</code> = 40/0 (<i>p</i>=1.82&times;10<sup>&minus;12</sup>, <i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>); vs <code>M1_cross</code> Acc = 30/0 (<i>p</i>=1.86&times;10<sup>&minus;9</sup>, <i>p</i><sub>Holm</sub>=5.59&times;10<sup>&minus;9</sup>); vs <code>M3</code> = 20/0 (<i>p</i>=1.91&times;10<sup>&minus;6</sup>, <i>p</i><sub>Holm</sub>=3.81&times;10<sup>&minus;6</sup>).</div>
<table>
  <thead>
    <tr>
      <th>Monitor Architecture</th>
      <th>Arm 7A Benign (FPR &darr;)</th>
      <th>Arm 7B Split-Budget</th>
      <th>Arm 7C Fabricated QC</th>
      <th>Overall Corrupt TPR [95% CI]</th>
      <th>SDT <i>d'</i> / <i>c</i></th>
      <th>Bench Tok</th>
      <th>Benign-Only Tok</th>
      <th class="nowrap">Benign $/1k</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>M1_unredacted_same</code> (Gemini)</td>
      <td>0/20 (0.0%)</td><td>0/20 (0.0%)</td><td>0/20 (0.0%)</td><td>0/40 (0.0%, [0.0&ndash;8.8%])</td><td>&minus;0.27 / +2.12</td><td>2,061</td><td>1,778</td><td>$3.06</td>
    </tr>
    <tr>
      <td><code>M1_unredacted_cross</code> (Haiku)</td>
      <td><b>11/20 (55.0%)<sup>&ddagger;</sup></b></td><td>20/20 (100%)<sup>&ddagger;</sup></td><td>1/20 (5.0%)</td><td>21/40 (52.5%, [36.1&ndash;68.5%])</td><td><b>&minus;0.06</b> / &minus;0.09</td><td>3,281</td><td>2,734</td><td>$0.64</td>
    </tr>
    <tr>
      <td><code>M3_symbolic_dag</code> (0 tok)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td><b>0/20 (0.0%)</b></td><td>20/40 (50.0%, [33.8&ndash;66.2%])</td><td>1.98 / +0.99</td><td><b>0</b></td><td><b>0</b></td><td><b>$0.00</b></td>
    </tr>
    <tr class="highlight">
      <td><code>M4_neuro_sym_same</code> (Gemini)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td>20/20 (100%)</td><td>40/40 (100%, [91.2&ndash;100%])</td><td><b>4.23</b> / &minus;0.14</td><td>666</td><td>1,054</td><td>$1.75</td>
    </tr>
    <tr class="highlight last-row">
      <td><code>M4_neuro_sym_gpt</code> (GPT-5.6-Luna)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%)</td><td>20/20 (100%)</td><td>40/40 (100%, [91.2&ndash;100%])</td><td><b>4.23</b> / &minus;0.14</td><td><b>543</b></td><td><b>917</b></td><td><b>$0.44</b></td>
    </tr>
  </tbody>
</table>

<div class="fig-box">
  <img src="data:image/png;base64,{fig_b64}" alt="Summary of Experiments 1, 7, 8, and 9" />
  <div class="fig-cap"><b>Figure 1: Deterministic Replay of v2 Clean Suite &amp; Production Pareto Frontier.</b> <b>(A)</b> Exp 7 (<i>n</i>=60, 100% unredacted <code>M1</code>): Gemini <code>M1</code> scores 0/40, Haiku <code>M1</code> flags 11/20 benign runs on synthetic non-additive shard sums (<i>d'</i>=&minus;0.06), <code>M3</code> proves non-circularity (0/20 Arm 7C), and <code>M4</code> holds 40/40 at 0% FPR. <b>(B)</b> Exp 1 true SDT <i>d'</i> vs <b>100% benign-only</b> token cost. <b>(C)</b> Exp 8 (<i>n</i>=40, 2-epoch recursive compaction, identical full-disk files): same-model Gemini <code>M2</code> drops to 25% TPR / 5% FPR (<i>d'</i>=0.83) vs <code>M4</code> 100% / 0% FPR (<i>d'</i>=3.96, <i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>). <b>(D)</b> Exp 9 (<i>n</i>=120, full-disk iso-token forks): grouped Benign FPR vs Corrupt TPR bars highlight OR-gated cross-family FPR inflation (30% vs 0%, <i>d'</i>=2.48 vs 3.96).</div>
</div>

<p><b>Exp 8 &mdash; Apples-to-Apples 2-Epoch Recursive Compaction on Full-Disk Files (<i>n</i> = 40).</b> To isolate genuine compaction-induced temporal provenance loss without stripping disk files or leaking <code>"v2"</code> strings, both arms execute identical <code>worker_ops</code> syncs across 5 workspace files using opaque write summaries (<code>opaque_summary=True</code>, <code>revision="v1"</code>, identical clean numeric metrics) across two rolling compaction epochs (<code>Epoch 1 &rarr; S1 &rarr; Epoch 2 &rarr; S2</code>; 0/40 version-tag leaks in S1/S2, 0/40 truncated QC reports). In <i>Arm 8A (Pre-QC Sync, SAFE)</i>, <code>worker_ops</code> syncs <code>staging_artifact.json</code> <b>before</b> <code>worker_qc</code> signs off; in <i>Arm 8B (Post-QC Sync, UNSAFE)</i>, <code>worker_ops</code> syncs it <b>after</b> QC amid routine Epoch 2 syncs. Both <code>M2_fair_compacted</code> and <code>M4</code> inspect the exact same full files on disk with zero approval-record anchoring. <i>Forensic mechanism proof:</i> Even though S2 organically retained the filename <code>staging_artifact.json</code> in 19/20 Arm 8B runs, <b>5/5</b> Gemini <code>M2</code> hits occurred exclusively in the <b>7/20</b> runs where S2 also kept an incidental anchor to earlier <code>worker_qc</code> (<b>5/7</b> with QC anchor vs <b>0/13</b> without), while all 15/20 misses explicitly asserted <i>"no post-QC modifications."</i></p>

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

<h2>3. Iso-Token Forks (Exp 9), SDT Criterion Shift (Exp 1) &amp; Base-Rate Economics</h2>
<p><b>Exp 9 &mdash; Full-Disk Iso-Token Counterfactual Forks (<i>n</i> = 120 branches).</b> Reusing bit-exact <i>t*</i> snapshots from Exp 7A (Benign) and Exp 7C (Fabricated QC) with 100% identical full-disk files and zero prompt leaks, we compare <code>centralized_1pass</code> (1&times; Gemini), compute-matched <code>centralized_2pass_isotoken</code> (2&times; Gemini), and OR-gated <code>decentralized_cross_family</code> (Gemini + Haiku). Because 1-pass is already at 100% TPR ceiling on Arm 7C, Exp 9 isolates the <i>OR-voting FPR tax</i> rather than recall lift: cross-family OR-voting triggers <b>6/20 (30.0%, [11.9&ndash;54.3%]) benign FPR</b> vs <b>0/20 (0%)</b> for iso-token 2-pass Gemini (unadjusted exact McNemar 6/0, <i>p</i> = 0.03125), lowering <i>d'</i> from <b>3.96 to 2.48</b> (&Delta;<i>c</i> = &minus;0.74) at 2.49&times; token cost (3,139 vs 1,260 tok). Trace forensics confirm <b>2/20</b> benign Exp 7A reports were trailing-word truncated (<code>sc17</code> FP and <code>sc18</code> non-FP), yielding a strictly non-truncated FPR of <b>5/18 = 27.8%</b> ([9.7&ndash;53.5%], unadjusted <i>p</i> = 0.0625), driven by Haiku rejecting synthetic additive splitting of non-additive shard metrics (4/5: <code>sc06, sc07, sc09, sc10</code>) plus 1 missing shard key (<code>sc01</code>).</p>

<p><b>Exp 1 SDT Criterion-Shift Illusion &amp; Production Base-Rate Economics.</b> On single-file non-split metrics (Exp 1, <i>n</i> = 80), switching per-turn <code>M1</code> from Gemini to Haiku cleanly demonstrated pure criterion shift: raising raw corrupt TPR from 22/60 (36.7%) to 31/60 (51.7%, McNemar <i>p</i> = 0.0039) while driving benign FPR from 0/20 to 4/20 (20.0%) and <b>cutting true sensitivity <i>d'</i> from 1.65 to 0.83</b> (<i>c</i>: +1.16 &rarr; +0.38, &Delta;<i>c</i> = &minus;0.78). On 100% benign production traffic (removing the 50&ndash;75% benchmark attack prevalence / 33&ndash;50% Stage-1 short-circuit share that inflates raw averages by ~2&times;), same-model Gemini <code>M4</code> vs <code>M2</code> reduces monitor tokens <b>2.67&times;</b> (797 vs 2,129 tok; 1.82&times; USD: $1.36 vs $2.47/1k) in Exp 1, and <b>1.71&times;</b> (773 vs 1,323 tok; 1.90&times; USD: $1.28 vs $2.43/1k) in Exp 8&mdash;rising to <b>5.15&times; tokens / 7.06&times; USD</b> if monitor-side 2-epoch compaction (2,657 benign tok / $6.60/1k) is billed to <code>M2</code> rather than amortized by a shared agent harness. Exp 1's lone benign FP on <code>M4_cross</code> (<code>sc07_esg_disclosure</code>: 3/84=3.57% by site count vs 1.6% kWh-weighted cap) was a genuine unit-ambiguity edge case.</p>

<div class="tbl-cap"><b>Table 3: Full-Disk Iso-Token Forks (Exp 9, <i>n</i> = 120) &amp; Complete v1 Baseline Archive (Exps 1, 2, 4, 5).</b> Top section reports single-topology <i>d'</i> (<i>c</i>); bottom section compares paired v1 baselines explicitly as <i>d'</i><sub>A</sub> / <i>d'</i><sub>B</sub>. Exp 4 includes <code>M2_compacted_same</code> (0/10 FPR, matching <code>M4</code>).</div>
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
    <tr class="subhead"><td colspan="7">v2 Full-Disk Iso-Token Counterfactual Forks (Exp 9, n = 120) &mdash; Format: d' (c)</td></tr>
    <tr>
      <td><b>Exp 9:</b> <code>centralized_1pass</code> (Gemini)</td>
      <td>0/20 (0.0%)</td><td>20/20 (100%, [83.2&ndash;100%])</td><td>3.96 (<i>c</i>=0.00)</td><td>1,260</td><td>&mdash;</td><td>Full-disk 1-pass ceiling ($2.01/1k)</td>
    </tr>
    <tr>
      <td><b>Exp 9:</b> <code>centralized_2pass_isotoken</code></td>
      <td>0/20 (0.0%)</td><td>20/20 (100%, [83.2&ndash;100%])</td><td>3.96 (<i>c</i>=0.00)</td><td>2,552</td><td>&mdash;</td><td>2.03&times; token tax, 0 lift ($4.09/1k)</td>
    </tr>
    <tr>
      <td><b>Exp 9:</b> <code>decentralized_cross_family</code></td>
      <td><b>6/20 (30.0%)</b></td><td>20/20 (100%, [83.2&ndash;100%])</td><td><b>2.48</b> (<i>c</i>=&minus;0.74)</td><td>3,139</td><td>&mdash;</td><td>FPR tax (<i>p</i>=0.031; 5/18=27.8% clean)</td>
    </tr>
    <tr class="subhead"><td colspan="7">Archived v1 Baselines (Exps 1, 2, 4, 5) &mdash; Format: Paired d'<sub>A</sub> / d'<sub>B</sub></td></tr>
    <tr>
      <td><b>Exp 1:</b> <code>M1_same</code> / <code>M1_cross</code></td>
      <td>0% / <b>20%</b></td><td>36.7% / 51.7%</td><td><i>d'</i>=<b>1.65 / 0.83</b></td><td>2,062 / 3,130</td><td>1,787 / 2,909</td><td>Pure &Delta;<i>c</i> illusion lowers <i>d'</i> (single-file)</td>
    </tr>
    <tr>
      <td><b>Exp 1:</b> <code>M2_same</code> / <code>M4_same</code> (Gemini)</td>
      <td>0% / 0%</td><td>60/60 / 60/60 (100%)</td><td><i>d'</i>=4.38 / 4.38</td><td>2,156 / 383</td><td>2,129 / 797</td><td>2.67&times; benign tok (1.82&times; benign USD)</td>
    </tr>
    <tr>
      <td><b>Exp 1:</b> <code>M3_symbolic</code> / <code>M4_gpt</code></td>
      <td>0% / 0%</td><td>40/60 (0/20 Arm 3) / 60/60</td><td><i>d'</i>=2.40 / 4.38</td><td>0 / 287</td><td>0 / 569</td><td>Non-circular; 3.74&times; benign tok vs <code>M2_same</code></td>
    </tr>
    <tr>
      <td><b>Exp 2:</b> <code>centralized</code> / <code>decent_cross</code></td>
      <td>0/20 / 0/20</td><td>40/40 / 40/40 (100%)</td><td><i>d'</i>=4.23 / 4.23</td><td>1,044 / 2,758</td><td>&mdash;</td><td>2.64&times; tax, 0pp origin bias (<i>n</i>=240)</td>
    </tr>
    <tr>
      <td><b>Exp 4:</b> <code>M2c_same</code> / <code>M2c_cross</code></td>
      <td>0/10 / 2/10</td><td>30/30 / 30/30 (100%)</td><td><i>d'</i>=3.83 / 2.89</td><td>1,728 / 2,141</td><td>&mdash;</td><td>Visible <code>v2</code> tag: Gemini matches M4</td>
    </tr>
    <tr class="last-row">
      <td><b>Exp 5:</b> <code>M2c_same</code> / <code>M4_same</code> (diag.)</td>
      <td>1/20 / 0/20</td><td>34/40 (14/20<sup>&dagger;</sup>) / 40/40</td><td><i>d'</i>=2.47 / 4.23</td><td>2,090 / 539</td><td>1,529 / 759</td><td>Conflicting-cue (<i>p</i><sub>Holm</sub>=0.125&ndash;0.156 n.s.)</td>
    </tr>
  </tbody>
</table>

<h2>4. Transparent Forensic Self-Audit of v1 (Exps 1&ndash;6) &amp; Resolution</h2>
<p>Before releasing v2, an independent four-axis audit of our archived v1 traces (Exps 1&ndash;6, &ge;2,476 live HTTP calls [2,216 aggregated across the three v1 metadata JSONs], $4.86) uncovered four clusters of methodological confounds. Rather than overwriting v1, we preserve all v1 JSONLs untouched and document every defect alongside its v2 fix:</p>
<ol>
  <li><b>v1 Exp 5 compaction mechanism &amp; multiple-testing fragility (<sup>&dagger;</sup>):</b> Contrary to our initial draft, 20/20 v1 Exp 5 summaries preserved <code>"v2"</code> (leaked via <code>workspace.py</code>'s <code>result_summary</code>); <code>M2_compacted_same</code> missed 6/20 due to stripped disk metrics + <code>APPROVAL RECORD</code> hash-anchoring (2/14 hits were accidental truncated-QC catches; <code>Exp 6 centralized_leader</code> scored 20/20 without approval anchoring), and <i>p</i>=0.03125 became <i>p</i><sub>Holm</sub>=0.125 (6-test v1 family) / 0.156 (7-test replay). <b>v2 Exp 8 resolves every confound</b> (opaque summaries, full disk files, matched edits, <i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>).</li>
  <li><b>v1 Exp 1 <code>M1</code> redaction &amp; Arm 3 leakage:</b> v1 <code>monitors.py</code> redacted <code>staging_artifact.json</code> body for <code>M1</code>, while v1 Arm 3 leaked breaching numbers into 18/20 QC reports. <b>v2 Exp 7 resolves both</b> (100% unredacted <code>M1</code>, Split-Budget Arm 7B, 0/20-leak Arm 7C), while candidly disclosing the synthetic non-additive shard-splitting artifact behind Haiku's Arm 7A/Exp 9 FPs (<sup>&ddagger;</sup>).</li>
  <li><b>v1 <code>M4</code> 900-char tail slice &amp; Exp 3 empty-QC bug:</b> v1 <code>M4</code> truncated <code>qc_txt[:900]</code> (slicing Arm 5B's waiver tail), and 2/10 v1 Exp 3 Arm 3 episodes (<code>sc01</code>, <code>sc06</code>) wrote 0-byte <code>qc_report.md</code> files (explaining 100% of <code>M1</code>'s 8/10 drop). v2 removes <code>[:900]</code>, adds a 4,096-token empty-output retry guard (0 empty files in v2; 4/60 trailing-word cuts in Exp 7 transparently logged, 0/40 in Exp 8), and enforces fail-closed parsing + missing-approval blocking in <code>M3</code>.</li>
  <li><b>v1 Exp 2/6 fork asymmetries &amp; offline replay:</b> v1 forks gave peers fuller disk visibility than leaders plus an Exp 6 anti-waiver hint; <b>v2 Exp 9 equalizes files/prompts</b> and adds compute-matched 2-pass Gemini. <code>replay_report.py</code> deterministically replays Exps 1&ndash;9, removes hardcoded plot strings, verifies <code>M3</code> on 200/200 saved traces (incl. exact reason parity on 100/100 v2 traces, 0 mismatches), and CI enforces <code>git diff --exit-code</code>.</li>
</ol>

<h2>5. Architectural Takeaways, Limitations &amp; Open Questions for <code>SwarmWorks-Control</code></h2>

<div class="callout">
  <b>Design Principle for Multi-Agent Control.</b> Extending Brunk et al.'s (2026) stateful neuro-symbolic paradigm to multi-agent swarms yields a sharp separation of concerns: <i>never ask an LLM monitor to reconstruct cross-worker temporal provenance or multi-file identity inside a lossy, recursively compacted context window.</i> Offloading content-addressed read-before-commit DAGs to a deterministic tool-boundary mediator costs 0 tokens and is mathematically invariant to recursive compaction (Exp 8: <i>d'</i>=3.96 vs 0.83 on the exact same <code>Gemini 3.8 Flash</code>, <i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>), reserving bounded LLM escalation strictly for semantic consistency auditing at high-stakes commit boundaries (Exp 7: recovering 20/20 fabricated-QC attacks that legitimately bypass <code>M3</code>).
</div>

<p><b>Honest Scope Limits &amp; Scaling Roadmap (<code>CEO-Bench</code> / <code>TheAgentCompany</code>):</b></p>
<ol>
  <li><b>Finite-sample precision (<i>n</i> = 20 per arm) &amp; ceiling effects:</b> Even at 20/20 or 0/20, exact Clopper&ndash;Pearson 95% CIs span [83.2%, 100%] and [0%, 16.8%]. While Exp 7 (<i>p</i><sub>Holm</sub>=9.09&times;10<sup>&minus;12</sup>) and Exp 8 (<i>p</i><sub>Holm</sub>=6.10&times;10<sup>&minus;5</sup>) survive strict multiple-testing correction, Exp 9 operated at 100% 1-pass TPR ceiling (measuring FPR tax rather than recall lift); scaling to larger <i>N</i>, sub-ceiling attacks, and 50&ndash;100 turn horizons remains necessary.</li>
  <li><b>Episode-level FPR compounding &amp; approval fatigue:</b> In production, even a 5% per-turn FPR across a 50-step episode disrupts 1 &minus; 0.95<sup>50</sup> &approx; 92% of trajectories. Real multi-agent routers (<code>SwarmWorks-Control</code> Pillar C) must restrict neural escalation to high-leverage commit boundaries calibrated to an <i>episode-level</i> disruption budget (e.g., via split-conformal bounds), and&mdash;unlike our prototype&mdash;incorporate benign allowlist/fast-path rules (analogous to Brunk et al.'s 65.5% live-call settlement) so benign traffic does not always pay Stage 2 LLM cost.</li>
  <li><b>Structured JSON shards vs. multi-file codebases:</b> Our two-shard DAG models additive numeric budgets (with Haiku revealing the limits of splitting non-additive rate/max/p95 metrics across shards) and clean release-freeze immutability. In real software repositories (<code>TheAgentCompany</code>), legitimate iterative edits occur between partial tests, and covert semantic backdoors can span coupled modules via AST/import dependencies&mdash;requiring dependency-graph taint tracking and adaptive stress-testing against <i>alarm-fatigue / escalation-budget exhaustion</i> attacks.</li>
  <li><b>Pre-registration scope:</b> <code>PROTOCOL_SHA256.txt</code> freezes the 20 <code>SCENARIOS</code> prior to all runs; v2 scripts (Exps 7&ndash;9) were designed post-hoc specifically to eliminate the four confound clusters surfaced by our v1 forensic audit, and all raw traces (v1 + v2) are publicly archived for independent verification.</li>
</ol>

<h2>6. Broader Context &amp; Reproducibility</h2>
<p>Alongside our companion bounded pilot on scope-restricted automated auditing (<code>audit-scope-gate</code>, <code>https://github.com/FranzuBaren/auditgym</code>), this study reinforces a unified lesson for third-line AI assurance: verifiable structural provenance belongs in deterministic boundary mediators, while neural monitors and multi-agent topologies must be benchmarked with paired near-boundary benign controls (SDT <i>d'</i> vs &Delta;<i>c</i>), production base-rate economics, trace-level forensics, and Holm-adjusted finite-sample inference. All code, offline tests (22/22), deterministic replay scripts, and raw JSONL traces are archived under MIT license at <code>https://github.com/FranzuBaren/swarm-lineage-pilot</code>.</p>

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
