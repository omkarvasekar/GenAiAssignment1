# Scientific Conflict Detection with Prompting (Assignment 1)

This repository implements an LLM prompting pipeline to detect and classify scientific disagreements across three computer science paper pairs (`Pair1/`, `Pair2/`, `Pair3/`) using Groq (`openai/gpt-oss-20b` with fallback to `qwen/qwen3.8-27b`, matching `Ex1_AI_Study_Buddy (1).ipynb`).

## Repository Structure

- `gold_labels/` — Hand-curated gold-label JSON files (`pair1.json`, `pair2.json`, `pair3.json`) with bibliographic metadata, conflict classification, section/table evidence, and explanations.
- `Pair1/`, `Pair2/`, `Pair3/` — Source PDFs (`PaperA.pdf`, `PaperB.pdf`) for each paper pair.
- `src/`
  - `pdf_extractor.py` — Deterministic text extraction (`abstracts` mode and `sections` mode) so every prompting strategy receives identical paper text per pair.
  - `prompts.py` — Definitions of the two prompting strategies (`zero_shot` and `taxonomy_cot`) and the 6 allowed `conflict_type` labels.
  - `detect_conflicts.py` — CLI pipeline connecting to Groq, executing strategies on all pairs, validating JSON output, and saving results.
- `extracted_texts/` — Cached text snippets extracted from the PDFs so inputs can be inspected and reproduced identically across runs.
- `outputs/` — Generated JSON predictions (`<pair_id>_<strategy>.json` and `all_results.json`) grouped by input mode (`abstracts/` and `sections/`).
- `report.md` — Two-page evaluation report covering pair selection, prompts, evaluation table, error analysis, abstracts-only sufficiency discussion, and AI assistant usage.

## Setup

1. Create and activate a Python virtual environment (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

2. Configure your Groq API key (do **not** commit `.env` or hardcode the key):

```powershell
$env:GROQ_API_KEY = "your-groq-api-key"
```

Or create a `.env` file in the repository root (already listed in `.gitignore`):

```env
GROQ_API_KEY=your-groq-api-key
```

## Reproducing the Outputs

Run both prompting strategies (`zero_shot` and `taxonomy_cot`) using extracted **abstracts** (primary evaluation):

```powershell
.\.venv\Scripts\python.exe src\detect_conflicts.py --input-mode abstracts
```

Run both strategies using **abstracts + introduction/conclusion sections** (ablation for evidence missing from abstracts):

```powershell
.\.venv\Scripts\python.exe src\detect_conflicts.py --input-mode sections
```

To inspect extracted PDF texts without calling the Groq API:

```powershell
.\.venv\Scripts\python.exe src\detect_conflicts.py --input-mode abstracts --extract-only
```

Generated JSON outputs are saved under `outputs/<input_mode>/<pair_id>_<strategy>.json`.
