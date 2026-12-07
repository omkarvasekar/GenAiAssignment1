"""Detect scientific conflicts across paper pairs using Groq LLMs."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

import groq
from dotenv import load_dotenv

from pdf_extractor import load_pair_texts
from prompts import CONFLICT_TYPES, STRATEGIES, build_prompt

# Connection & model configuration adapted from Ex1_AI_Study_Buddy (1).ipynb
MODELS = ["openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
PAIR_DIRS = ["Pair1", "Pair2", "Pair3"]


def create_groq_client() -> groq.Groq:
    """Load GROQ_API_KEY from .env/environment and return an initialized Groq client."""
    load_dotenv()
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Set it as an environment variable or place it in a .env file."
        )
    return groq.Groq(api_key=api_key, max_retries=1, timeout=30)


def ask_llm(
    client: groq.Groq,
    instructions: str,
    text: str,
    temperature: float = 0.3,
    max_tokens: int = 5000,
    models: list[str] | None = None,
) -> tuple[str, str]:
    """Send instructions + text to Groq and return (model_used, answer_text)."""
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": text},
    ]
    last_problem = "No model returned a complete answer."
    for model in (models or MODELS):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                reasoning_effort="low" if model.startswith("openai/") else "none",
                max_completion_tokens=max_tokens,
            )
            choice = response.choices[0]
            answer = choice.message.content or ""
            if choice.finish_reason == "stop" and answer.strip():
                print(f"Model: {model}")
                return model, answer
            last_problem = f"{model}: empty or unfinished answer ({choice.finish_reason})."
        except groq.AuthenticationError:
            raise RuntimeError(
                "Groq authentication failed. Check your GROQ_API_KEY and rerun."
            ) from None
        except groq.APIError as err:
            last_problem = f"{model}: {type(err).__name__} ({err})."
    raise RuntimeError(f"Groq request failed across all models: {last_problem}")


def parse_json_response(raw_text: str) -> dict[str, str]:
    """Extract and validate the required JSON fields from an LLM response."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError(f"Could not locate JSON object in response:\n{raw_text}")
        data = json.loads(match.group(0))

    required = ("conflicting_claim", "conflict_type", "explanation")
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError(f"JSON missing required keys {missing}: {data}")

    conflict_type = str(data["conflict_type"]).strip().lower()
    if conflict_type not in CONFLICT_TYPES:
        raise ValueError(
            f"Invalid conflict_type '{conflict_type}'. Expected one of {CONFLICT_TYPES}"
        )

    return {
        "conflicting_claim": str(data["conflicting_claim"]).strip(),
        "conflict_type": conflict_type,
        "explanation": str(data["explanation"]).strip(),
    }


def extract_all_pairs(
    repo_root: Path,
    input_mode: str,
    save_extracted: bool = True,
) -> dict[str, tuple[str, str]]:
    """Extract identical Paper A / Paper B texts once per pair for reuse across strategies."""
    pair_texts: dict[str, tuple[str, str]] = {}
    extracted_dir = repo_root / "extracted_texts" / input_mode
    if save_extracted:
        extracted_dir.mkdir(parents=True, exist_ok=True)

    for pair_name in PAIR_DIRS:
        pair_id = pair_name.lower()
        paper_a_text, paper_b_text = load_pair_texts(repo_root / pair_name, input_mode=input_mode)
        pair_texts[pair_id] = (paper_a_text, paper_b_text)
        if save_extracted:
            (extracted_dir / f"{pair_id}_paper_a.txt").write_text(paper_a_text, encoding="utf-8")
            (extracted_dir / f"{pair_id}_paper_b.txt").write_text(paper_b_text, encoding="utf-8")
    return pair_texts


def run_pipeline(
    repo_root: Path,
    input_mode: str,
    strategies: list[str],
    temperature: float,
    extract_only: bool = False,
) -> None:
    """Run extraction and (unless extract_only) execute Groq strategies on all pairs."""
    pair_texts = extract_all_pairs(repo_root, input_mode=input_mode, save_extracted=True)
    print(f"Extracted {len(pair_texts)} paper pairs in '{input_mode}' mode.")
    if extract_only:
        return

    client = create_groq_client()
    output_dir = repo_root / "outputs" / input_mode
    output_dir.mkdir(parents=True, exist_ok=True)

    summary_records = []
    for pair_name in PAIR_DIRS:
        pair_id = pair_name.lower()
        paper_a_text, paper_b_text = pair_texts[pair_id]
        for strategy_name in strategies:
            print(f"\nRunning {pair_id} | strategy={strategy_name} | mode={input_mode} ...")
            system_msg, user_msg = build_prompt(strategy_name, paper_a_text, paper_b_text)
            model_used, raw_answer = ask_llm(
                client,
                instructions=system_msg,
                text=user_msg,
                temperature=temperature,
            )
            parsed = parse_json_response(raw_answer)

            out_file = output_dir / f"{pair_id}_{strategy_name}.json"
            out_file.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
            print(f"Saved {out_file.relative_to(repo_root)} -> conflict_type={parsed['conflict_type']}")

            summary_records.append(
                {
                    "pair_id": pair_id,
                    "input_mode": input_mode,
                    "strategy": strategy_name,
                    "model": model_used,
                    "paper_a_chars": len(paper_a_text),
                    "paper_b_chars": len(paper_b_text),
                    "output": parsed,
                    "raw_response": raw_answer,
                }
            )

    summary_file = output_dir / "all_results.json"
    summary_file.write_text(json.dumps(summary_records, indent=2), encoding="utf-8")
    print(f"\nCompleted {len(summary_records)} runs. Summary written to {summary_file.relative_to(repo_root)}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Detect scientific conflicts between paper pairs using Groq LLMs."
    )
    parser.add_argument(
        "--input-mode",
        choices=["abstracts", "sections"],
        default="abstracts",
        help="Whether to feed only abstracts or abstracts plus intro/conclusion sections.",
    )
    parser.add_argument(
        "--strategies",
        nargs="+",
        choices=list(STRATEGIES.keys()),
        default=list(STRATEGIES.keys()),
        help="Prompting strategies to evaluate.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.3,
        help="Sampling temperature passed to Groq chat completions.",
    )
    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="Only extract PDF texts to extracted_texts/ without calling Groq.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    run_pipeline(
        repo_root=repo_root,
        input_mode=args.input_mode,
        strategies=args.strategies,
        temperature=args.temperature,
        extract_only=args.extract_only,
    )


if __name__ == "__main__":
    main()
