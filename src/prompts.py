"""Prompting strategies for scientific conflict detection."""

from __future__ import annotations

CONFLICT_TYPES = [
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
]

STRATEGIES: dict[str, dict[str, str]] = {
    "zero_shot": {
        "system": (
            "You are a scientific literature analyst. Given Paper A and Paper B, "
            "identify the scientific conflict between them and return ONLY valid JSON "
            "with no markdown code fences or extra prose."
        ),
        "user_template": (
            "Compare Paper A and Paper B and determine how they conflict.\n\n"
            "Allowed conflict_type values (choose exactly one):\n"
            "- contradictory_results\n"
            "- methodological_disagreement\n"
            "- replication_failure\n"
            "- definition_scope_mismatch\n"
            "- effect_size_disagreement\n"
            "- outdated_information\n\n"
            "Return a JSON object with exactly these keys:\n"
            '{{\n'
            '  "conflicting_claim": "<one-sentence statement of the disputed claim>",\n'
            '  "conflict_type": "<one of the 6 allowed conflict_type values>",\n'
            '  "explanation": "<2-4 sentences explaining the disagreement between Paper A and Paper B>"\n'
            '}}\n\n'
            "=== PAPER A ===\n{paper_a_text}\n\n"
            "=== PAPER B ===\n{paper_b_text}\n"
        ),
    },
    "taxonomy_cot": {
        "system": (
            "You are an expert meta-science reviewer specializing in diagnosing why "
            "scientific papers disagree. Analyze both papers carefully before emitting "
            "ONLY a single valid JSON object (no markdown fences, no extra text outside JSON)."
        ),
        "user_template": (
            "Classify the scientific conflict between Paper A and Paper B using the taxonomy below.\n\n"
            "Conflict Taxonomy & Decision Boundaries:\n"
            "1. contradictory_results: Both papers test essentially the same setup/population/metric "
            "and reach opposite qualitative conclusions.\n"
            "2. methodological_disagreement: Papers reach different conclusions because they use or critique "
            "different experimental setups, training regimes, metrics, baselines, or statistical methods "
            "(e.g., Paper B shows Paper A's result is an artifact of Paper A's metric or protocol).\n"
            "3. replication_failure: Paper B directly attempts to reproduce Paper A's experiment/protocol "
            "under the same conditions and fails to obtain the reported result.\n"
            "4. definition_scope_mismatch: Papers disagree because they study different populations, "
            "task settings, regimes, or definitions of a construct (e.g., greenfield toy tasks vs. "
            "complex real-world maintenance, or different definitions of a term).\n"
            "5. effect_size_disagreement: Both papers agree on the direction of an effect, but differ "
            "substantially on its magnitude or practical significance.\n"
            "6. outdated_information: Paper B supersedes Paper A strictly because newer data, models, or "
            "standards replaced older knowledge without a deeper methodological or scope dispute.\n\n"
            "Before deciding, silently trace these 4 steps:\n"
            "Step 1: State Paper A's core claim, method/metrics, and study scope.\n"
            "Step 2: State Paper B's core claim, method/metrics, and study scope.\n"
            "Step 3: Identify whether the divergence stems from measurement/protocol artifacts "
            "(methodological_disagreement), different populations/task scopes (definition_scope_mismatch), "
            "direct failed reproduction (replication_failure), effect magnitude (effect_size_disagreement), "
            "or pure opposite outcomes under matching setups (contradictory_results).\n"
            "Step 4: Output ONLY the final JSON object with exact keys:\n"
            '{{\n'
            '  "conflicting_claim": "<concise sentence stating the shared disputed claim>",\n'
            '  "conflict_type": "<exact snake_case label from the 6 categories above>",\n'
            '  "explanation": "<2-4 clear sentences citing how Paper A and Paper B differ>"\n'
            '}}\n\n'
            "=== PAPER A ===\n{paper_a_text}\n\n"
            "=== PAPER B ===\n{paper_b_text}\n"
        ),
    },
}


def build_prompt(strategy_name: str, paper_a_text: str, paper_b_text: str) -> tuple[str, str]:
    """Return (system_instruction, user_prompt) for the requested strategy."""
    if strategy_name not in STRATEGIES:
        raise ValueError(f"Unknown strategy '{strategy_name}'. Available: {list(STRATEGIES)}")
    strategy = STRATEGIES[strategy_name]
    user_prompt = strategy["user_template"].format(
        paper_a_text=paper_a_text,
        paper_b_text=paper_b_text,
    )
    return strategy["system"], user_prompt
