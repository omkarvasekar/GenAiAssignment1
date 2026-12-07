# Assignment 1 Report: Detecting Scientific Conflicts with Prompting

## 1. Paper Pair Selection & Why Each Disagreement Matters

We curated three landmark computer science / AI paper pairs centered on influential empirical claims that later studies challenged on methodological or scope grounds:

1. **Pair 1 — Emergent LLM Capabilities** (`methodological_disagreement`):
   - **Paper A**: Wei et al. (2022), *Emergent Abilities of Large Language Models* (`arXiv:2206.07682`).
   - **Paper B**: Schaeffer, Miranda, & Koyejo (2023), *Are Emergent Abilities of Large Language Models a Mirage?* (`arXiv:2304.15004`).
   - **Significance**: Paper A claims scaling triggers sharp, unpredictable capability jumps, whereas Paper B shows >92% of hand-annotated BIG-Bench emergent tasks rely on discontinuous or nonlinear metrics (`Multiple Choice Grade`, `Exact String Match`) and vanish under continuous metrics (`Brier Score`, `Token Edit Distance`) or higher test resolution.
2. **Pair 2 — Compute-Optimal Scaling Laws** (`methodological_disagreement`):
   - **Paper A**: Kaplan et al. (2020), *Scaling Laws for Neural Language Models* (`arXiv:2001.08361`).
   - **Paper B**: Hoffmann et al. (2022), *Training Compute-Optimal Large Language Models* (`arXiv:2203.15556`).
   - **Significance**: Paper A prescribes scaling parameters faster than tokens ($N_{\text{opt}} \propto C^{0.73}, D_{\text{opt}} \propto C^{0.27}$), while Paper B finds equal scaling ($N_{\text{opt}} \propto C^{0.5}, D_{\text{opt}} \propto C^{0.5}$), proving Chinchilla (70B, 1.4T tokens) beats Gopher (280B, 300B tokens) and showing Paper A's skew stemmed from a fixed cosine learning-rate schedule and smaller (<1B) model scale.
3. **Pair 3 — AI Coding Assistant Productivity** (`definition_scope_mismatch`):
   - **Paper A**: Peng et al. (2023), *The Impact of AI on Developer Productivity: Evidence from GitHub Copilot* (`arXiv:2302.06590`).
   - **Paper B**: Becker et al. (2025), *Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity* (`arXiv:2507.09089`).
   - **Significance**: Both run randomized controlled trials yet reach opposite signs (+55.8% speedup vs. +19% completion time) because Paper A studies 95 Upwork freelancers on a greenfield JS HTTP-server task, whereas Paper B studies 16 experienced maintainers resolving 246 real issues in mature repositories (~23k stars, 1.1M LoC) they deeply know.

## 2. Prompting Strategies

All runs used Groq (`openai/gpt-oss-20b`, `temperature=0.3`, `reasoning_effort="low"`) on identical extracted inputs per pair (`abstracts` mode, plus a `sections` ablation capped at 8,500 chars with Abstract + Intro + Section 2 + Discussion).

- **Strategy 1 (`zero_shot`)**:
  - *System*: `"You are a scientific literature analyst. Given Paper A and Paper B, identify the scientific conflict between them and return ONLY valid JSON with no markdown code fences or extra prose."`
  - *User*: Lists the 6 `conflict_type` labels without definitions, requests JSON `{conflicting_claim, conflict_type, explanation}` (2–4 sentences), and appends `=== PAPER A ===` and `=== PAPER B ===`.
- **Strategy 2 (`taxonomy_cot`)**:
  - *System*: `"You are an expert meta-science reviewer specializing in diagnosing why scientific papers disagree. Analyze both papers carefully before emitting ONLY a single valid JSON object (no markdown fences, no extra text outside JSON)."`
  - *User*: Supplies explicit definitions and decision boundaries for all 6 conflict categories, directs a 4-step silent trace (Paper A claim/method/scope; Paper B claim/method/scope; exact axis of divergence; JSON output), and appends the identical paper texts.

## 3. Evaluation Results

| Input Mode | Pair | Strategy | Predicted `conflict_type` | Type Correct? | Claim Correct? | Explanation (1–5) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `abstracts` | Pair 1 | `zero_shot` | `methodological_disagreement` | Yes | Yes | 4 |
| `abstracts` | Pair 1 | `taxonomy_cot` | `methodological_disagreement` | Yes | Yes | 5 |
| `abstracts` | Pair 2 | `zero_shot` | `methodological_disagreement` | Yes | Yes | 3 |
| `abstracts` | Pair 2 | `taxonomy_cot` | `methodological_disagreement` | Yes | Yes | 4 |
| `abstracts` | Pair 3 | `zero_shot` | `contradictory_results` | **No** (`definition_scope_mismatch`) | Partial | 2 |
| `abstracts` | Pair 3 | `taxonomy_cot` | `definition_scope_mismatch` | Yes | Partial | 4 |
| `sections` | Pair 1 | `zero_shot` | `methodological_disagreement` | Yes | Yes | 4 |
| `sections` | Pair 1 | `taxonomy_cot` | `methodological_disagreement` | Yes | Yes | 5 |
| `sections` | Pair 2 | `zero_shot` | `contradictory_results` | **No** (`methodological_disagreement`) | Yes | 3 |
| `sections` | Pair 2 | `taxonomy_cot` | `methodological_disagreement` | Yes | Yes | 4 |
| `sections` | Pair 3 | `zero_shot` | `contradictory_results` | **No** (`definition_scope_mismatch`) | Yes | 2 |
| `sections` | Pair 3 | `taxonomy_cot` | `definition_scope_mismatch` | Yes | Yes | 5 |

Overall, `taxonomy_cot` achieved **6/6** type accuracy across both input modes (mean explanation score **4.5/5**), whereas `zero_shot` scored **3/6** (mean **3.0/5**).

## 4. Error Analysis

1. **Surface-level contradiction bias (`zero_shot` on Pair 3 in both modes)**: `zero_shot` misclassified Pair 3 as `contradictory_results`. Without explicit decision boundaries separating opposite results under matching setups from scope differences, the model anchored on the sign reversal (`55.8% faster` vs. `19% slower`) and ignored that Paper A's standalone HTTP server and Paper B's familiar mature open-source repositories test non-comparable settings. Providing category boundaries in `taxonomy_cot` resolved this error in both modes.
2. **Loss of methodological attribution under longer context (`zero_shot` on Pair 2 `sections`)**: In `abstracts`, `zero_shot` predicted `methodological_disagreement` (though its explanation still said "contradicting"), whereas in `sections` it flipped to `contradictory_results`. Longer section excerpts emphasized Chinchilla vs. Kaplan parameter/token numbers without explicitly foregrounding Kaplan's fixed cosine LR schedule, leading `zero_shot` to default to `contradictory_results`.
3. **Subtle extrapolation from abstract-only cues (`taxonomy_cot` on Pair 3 `abstracts`)**: While classifying Pair 3 correctly, `taxonomy_cot` described Paper A's subjects as *"novice developers"* by over-interpreting the abstract's closing remark about *"help[ing] people transition into software development careers."* Supplying Study Design details in `sections` mode fixed this to *"professional developers completing a synthetic HTTP-server task"* (5/5).

## 5. Are Abstracts Alone Sufficient?

**Abstracts are usually enough to tell *that* two papers conflict, but often miss *why* they disagree—making classification brittle:**
- **Pair 1**: Abstracts alone stated Paper B's core thesis (*"due to the researcher's choice of metric"*), so both strategies succeeded, though abstracts omitted quantitative proof points (92% of BIG-Bench emergent claims using discontinuous/nonlinear metrics, Brier Score curves, and Appendix BLEU/ROUGE checks).
- **Pair 2**: Abstracts gave conflicting scaling prescriptions (`very large models / modest data` vs. `equal scaling`), but omitted Kaplan et al.'s fixed $2.5 \times 10^5$-step cosine LR schedule and sub-1B parameter range (Kaplan Sec. 2.2/3; Hoffmann Sec. 2/Fig. A1). Even `taxonomy_cot` therefore relied on generic phrasing (*"different training protocols"*).
- **Pair 3**: Peng et al.'s abstract omitted participant recruitment (95 Upwork freelancers) and task artificiality, while Becker et al.'s abstract omitted Appendix B Table 3 explicitly contrasting its mature-repo setting with Peng et al.'s synthetic task—causing `zero_shot` misclassification and the *"novice developers"* hallucination.

## 6. AI Coding Assistant Disclosure

- **Antigravity (AI coding assistant)**: Used to scaffold the Python PDF extraction, prompt harness, and Groq client (`src/`), format the gold-label JSON files from verified PDF content, run the CLI scripts, and draft `README.md` and this report. All extracted texts, gold-label citations, and model outputs were directly verified against the source PDFs and saved files.
- **Groq API (`openai/gpt-oss-20b`)**: Used as the evaluated model generating conflict predictions across all paper pairs and prompting strategies.
