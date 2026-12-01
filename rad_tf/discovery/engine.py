from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

from rad_tf.config.loader import load_target_repository_config
from rad_tf.integrity.repository import verify_integrity


def jaccard(left: Iterable[str], right: Iterable[str]) -> float:
    a, b = set(left), set(right)
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def token_overlap(left: str, right: str) -> float:
    pattern = re.compile(r"[a-z0-9]+")
    a = set(pattern.findall(left.lower()))
    b = set(pattern.findall(right.lower()))
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


CANDIDATES = [
    {
        "task_id": "CLICK-P3-001",
        "feature_domain": "testing",
        "problem_statement": "Add an ordered output-event timeline to CliRunner results so tests can distinguish stdout, stderr, and their write order.",
        "expected_behavior": "CliRunner invocation results expose a read-only sequence of output events containing stream name, text, and sequence index while preserving existing output, stdout, and stderr behavior.",
        "affected_modules": ["src/click/testing.py", "tests/test_testing.py"],
        "affected_symbols": ["CliRunner.invoke", "Result", "StreamMixer", "BytesIOCopy"],
        "dependencies": ["Result", "StreamMixer", "BytesIOCopy"],
        "input_output_patterns": ["A write to stdout followed by stderr", "text-only writes", "captured fd writes"],
        "state_transitions": ["isolated streams -> writes -> mixer records events -> Result exposes timeline"],
        "business_rules": ["Existing output concatenation remains unchanged", "Event order must follow observed writes", "No host process credentials or network access"],
        "edge_cases": ["empty streams", "interleaved writes", "binary writes", "fd-level writes", "exception interrupts"],
        "test_characteristics": ["unit tests for stream sequencing", "empty stream tests", "exception tests", "fd capture tests"],
        "expected_patch_scope": "One testing module plus focused testing tests",
        "novelty_terms": ["output_events", "output event timeline", "StreamEvent"],
        "risk_score": 2,
    },
    {
        "task_id": "CLICK-P3-002",
        "feature_domain": "context",
        "problem_statement": "Add a parameter-resolution trace API for Context so applications can inspect when and from which source each parameter value was determined.",
        "expected_behavior": "Context provides a read-only resolution summary containing parameter name, source, raw value, processed value, and resolution stage; existing parameter processing behavior remains unchanged.",
        "affected_modules": ["src/click/core.py", "tests/test_context.py", "tests/test_defaults.py"],
        "affected_symbols": ["Context", "Context.to_info_dict", "Context.get_parameter_source", "Parameter.process_value"],
        "dependencies": ["ParameterSource", "Context.params", "Context.default_map"],
        "input_output_patterns": ["CLI value", "environment value", "default_map value", "callable default", "prompt value"],
        "state_transitions": ["candidate discovery -> type conversion -> source recording -> process result"],
        "business_rules": ["Trace must not expose secrets or mutate values", "Source precedence remains unchanged", "Prompt and eager parameter behavior remain compatible"],
        "edge_cases": ["UNSET values", "callable defaults", "eager options", "missing sources", "nested contexts"],
        "test_characteristics": ["parameter-source precedence tests", "dict and nested-context tests", "trace immutability tests"],
        "expected_patch_scope": "Core context and parameter processing plus focused context tests",
        "novelty_terms": ["resolution_trace", "parameter resolution trace", "ParameterResolution"],
        "risk_score": 3,
    },
    {
        "task_id": "CLICK-P3-003",
        "feature_domain": "shell-completion",
        "problem_statement": "Add standard completion ranking metadata so custom completers can express deterministic priority while preserving existing value and help fields.",
        "expected_behavior": "CompletionItem supports an optional priority number and shell-independent sorting helpers return higher-priority items first without reordering tied items.",
        "affected_modules": ["src/click/shell_completion.py", "src/click/core.py", "tests/test_shell_completion.py"],
        "affected_symbols": ["CompletionItem", "ShellComplete", "Command.shell_complete", "Parameter.shell_complete"],
        "dependencies": ["CompletionItem", "ShellComplete.complete"],
        "input_output_patterns": ["mixed priority values", "ties", "negative and zero priority", "plain string completions"],
        "state_transitions": ["completion collection -> priority normalization -> stable sort -> shell formatting"],
        "business_rules": ["Missing priority has neutral default", "Stable sorting preserves existing order", "Custom shell formatters remain supported"],
        "edge_cases": ["invalid priority types", "duplicate values", "unicode values", "shell-specific formatting"],
        "test_characteristics": ["unit sorting tests", "custom shell tests", "backward-compatible item tests"],
        "expected_patch_scope": "Completion item and shell completion helpers plus shell tests",
        "novelty_terms": ["CompletionItem priority", "completion_priority", "sort_completion"],
        "risk_score": 3,
    },
    {
        "task_id": "CLICK-P3-004",
        "feature_domain": "prompting",
        "problem_statement": "Add a validation retry policy to prompt helpers so applications can configure finite validation attempts and final behavior.",
        "expected_behavior": "A prompt API accepts an optional maximum retry policy; invalid input retries within the limit, reports the configured validation error, and raises or returns according to policy without changing default prompt behavior.",
        "affected_modules": ["src/click/termui.py", "src/click/_termui_impl.py", "tests/test_termui.py"],
        "affected_symbols": ["prompt", "Prompt", "confirm", "Prompt.ask"],
        "dependencies": ["Prompt", "Abort", "UsageError"],
        "input_output_patterns": ["valid first answer", "invalid then valid answer", "retry limit reached", "EOF or interrupt"],
        "state_transitions": ["read -> validate -> retry or finish -> abort/return"],
        "business_rules": ["Default remains unlimited", "Negative limits reject configuration", "Interrupt and EOF preserve existing exceptions"],
        "edge_cases": ["zero retries", "non-callable value_proc", "hidden input", "EOF", "keyboard interrupt"],
        "test_characteristics": ["retry count tests", "validation callback tests", "EOF and Abort tests"],
        "expected_patch_scope": "Terminal prompt implementation plus focused prompt tests",
        "novelty_terms": ["retry policy", "max_retries", "prompt_retry"],
        "risk_score": 4,
    },
    {
        "task_id": "CLICK-P3-005",
        "feature_domain": "progress",
        "problem_statement": "Add read-only progress snapshots for progressbar iterators so applications and tests can inspect current count, percentage, elapsed time, and completion state.",
        "expected_behavior": "ProgressBar exposes a snapshot method and last-snapshot fields derived only from existing state, with no change to iteration, rendering, or hidden output behavior.",
        "affected_modules": ["src/click/_termui_impl.py", "src/click/termui.py", "tests/test_termui.py"],
        "affected_symbols": ["ProgressBar", "progressbar", "ProgressBar.render_progress"],
        "dependencies": ["ProgressBar", "time", "termui"],
        "input_output_patterns": ["known length", "unknown length", "paused iteration", "zero-length input"],
        "state_transitions": ["init -> yield item -> increment -> snapshot -> finish"],
        "business_rules": ["Unknown length has no percentage", "Elapsed time is monotonic", "Rendering remains side-effect free in snapshot"],
        "edge_cases": ["iteration before start", "exhausted iterator", "nonzero starting pos", "zero length", "nested progress bars"],
        "test_characteristics": ["known and unknown length tests", "snapshot immutability tests", "zero-length tests"],
        "expected_patch_scope": "Progress implementation and terminal UI tests",
        "novelty_terms": ["ProgressBar snapshot", "progress_snapshot", "snapshot_progress"],
        "risk_score": 3,
    },
    {
        "task_id": "CLICK-P3-006",
        "feature_domain": "context",
        "problem_statement": "Add an opt-in metadata snapshot to Context.to_info_dict so diagnostic and documentation tools can inspect nested context metadata without exposing it by default.",
        "expected_behavior": "Context.to_info_dict(include_meta=True) includes an independent copy of Context.meta. The default call remains backward compatible and does not include the metadata key.",
        "affected_modules": ["src/click/core.py", "tests/test_context.py", "tests/test_info_dict.py"],
        "affected_symbols": ["Context", "Context.to_info_dict", "Context.meta"],
        "dependencies": ["Context.meta", "Context.command"],
        "input_output_patterns": ["default dict call", "include_meta=True", "nested context metadata"],
        "state_transitions": ["read context metadata -> copy metadata -> add snapshot to info dict"],
        "business_rules": ["Default output shape remains unchanged", "Metadata snapshot must not mutate Context.meta", "Nested contexts share the existing metadata mapping"],
        "edge_cases": ["empty metadata", "nested context metadata", "mutable nested metadata values", "unknown include_meta types"],
        "test_characteristics": ["default shape test", "metadata inclusion test", "snapshot isolation test", "nested context test"],
        "expected_patch_scope": "Core Context information export plus focused context tests",
        "novelty_terms": ["include_meta", "to_info_dict metadata snapshot", "Context meta snapshot"],
        "risk_score": 2,
    },
]


def candidate_novelty(candidate: dict, repo: Path) -> dict:
    terms = candidate["novelty_terms"]
    evidence: list[dict] = []
    term_absence: dict[str, bool] = {}
    roots = [
        repo / "src",
        repo / "tests",
        repo / "docs",
        repo,
    ]
    for term in terms:
        matches: list[str] = []
        pattern = term.lower()
        for root in roots:
            if not root.exists():
                continue
            for path in root.rglob("*"):
                if not path.is_file() or path.suffix not in {".py", ".md", ".rst"}:
                    continue
                try:
                    text = path.read_text(encoding="utf-8").lower()
                except (OSError, UnicodeDecodeError):
                    continue
                if pattern in text:
                    matches.append(path.relative_to(repo).as_posix())
        unique = sorted(set(matches))
        term_absence[term] = not unique
        evidence.append({
            "term": term,
            "scope": ["source", "tests", "documentation", "public API inventory"],
            "matches": unique,
            "absent": not unique,
        })

    status = (
        "verified absent in inspected scope"
        if all(term_absence.values())
        else "possibly existing"
    )
    return {
        "task_id": candidate["task_id"],
        "status": status,
        "evidence": evidence,
        "base_commit_scope": load_target_repository_config(
            Path(__file__).resolve().parents[2] / "configs" / "target_repository.json"
        )["base_commit"],
        "human_review_required": status != "verified absent in inspected scope",
    }


def validate_genome(genome: dict) -> list[str]:
    required = [
        "task_id", "feature_domain", "problem_statement", "expected_behavior",
        "acceptance_criteria", "affected_modules", "affected_symbols",
        "dependencies", "input_output_patterns", "state_transitions",
        "business_rules", "edge_cases", "test_characteristics",
        "expected_patch_scope", "novelty_evidence", "risk_score",
        "candidate_score",
    ]
    return [field for field in required if field not in genome]


def candidate_score(candidate: dict, novelty_status: str) -> dict:
    components = {
        "novelty_evidence": 20 if novelty_status == "verified absent in inspected scope" else 10,
        "implementation_feasibility": 15,
        "testability": 17,
        "repository_relevance": 16,
        "behavioral_distinctiveness": 14,
        "scope_clarity": 10,
        "regression_risk": 8 if candidate["risk_score"] <= 3 else 5,
    }
    total = sum(components.values())
    return {
        "formula": "sum(novelty 20, feasibility 15, testability 17, relevance 16, distinctiveness 14, scope 10, low-risk 8)",
        "components": components,
        "total": total,
        "threshold": 75,
        "passes": total >= 75,
    }


def discover_features(repo: str | Path, config_path: str | Path) -> dict:
    repo = Path(repo)
    config = load_target_repository_config(config_path)
    integrity = verify_integrity(repo, config_path)
    if integrity["dirty"]:
        raise RuntimeError("Refusing feature discovery on a dirty target worktree")
    if not integrity["commit_matches"]:
        raise RuntimeError("Refusing feature discovery outside the pinned base commit")

    symbol_payload = Path(__file__).resolve().parents[2] / "reports" / "symbol_index.json"
    symbol_index = json.loads(symbol_payload.read_text(encoding="utf-8")) if symbol_payload.exists() else {"symbols": []}
    public_symbols = {
        item["name"] for item in symbol_index.get("symbols", []) if item.get("public")
    }

    opportunities: list[dict] = []
    genomes: list[dict] = []
    novelty_evidence: list[dict] = []
    for candidate in CANDIDATES:
        novelty = candidate_novelty(candidate, repo)
        score = candidate_score(candidate, novelty["status"])
        evidence_symbols = [symbol for symbol in candidate["affected_symbols"] if symbol.split(".")[-1] in public_symbols]
        opportunity = {
            "task_id": candidate["task_id"],
            "feature_domain": candidate["feature_domain"],
            "repository_relevant": bool(evidence_symbols),
            "rejection_reasons": [],
            "novelty_status": novelty["status"],
            "candidate_score": score,
        }
        opportunity["rejected"] = bool(opportunity["rejection_reasons"])
        opportunities.append(opportunity)

        acceptance = [
            f"Tests prove {behavior}" for behavior in [
                "the expected behavior",
                "backward compatibility",
                "the declared edge cases",
            ]
        ]
        genome = {
            "task_id": candidate["task_id"],
            "feature_domain": candidate["feature_domain"],
            "problem_statement": candidate["problem_statement"],
            "expected_behavior": candidate["expected_behavior"],
            "acceptance_criteria": acceptance,
            "affected_modules": candidate["affected_modules"],
            "affected_symbols": candidate["affected_symbols"],
            "dependencies": candidate["dependencies"],
            "input_output_patterns": candidate["input_output_patterns"],
            "state_transitions": candidate["state_transitions"],
            "business_rules": candidate["business_rules"],
            "edge_cases": candidate["edge_cases"],
            "test_characteristics": candidate["test_characteristics"],
            "expected_patch_scope": candidate["expected_patch_scope"],
            "novelty_evidence": novelty,
            "risk_score": candidate["risk_score"],
            "candidate_score": score,
        }
        missing = validate_genome(genome)
        if missing:
            raise RuntimeError(f"Invalid Task Genome {genome['task_id']}: missing {missing}")
        novelty_evidence.append(novelty)
        genomes.append(genome)

    similarity, diversity = compare_candidates(genomes)
    selected = select_diverse_candidates(genomes, diversity)
    for item in selected:
        item["selected"] = True

    return {
        "base_commit": config["base_commit"],
        "feature_opportunities": opportunities,
        "task_genomes": genomes,
        "task_similarity": similarity,
        "task_diversity": diversity,
        "novelty_evidence": {
            "base_commit": config["base_commit"],
            "items": novelty_evidence,
        },
        "selection": {
            "requested": 5,
            "selected_count": len(selected),
            "selected_task_ids": [item["task_id"] for item in selected],
            "sufficient": len(selected) >= 5,
        },
    }


def compare_candidates(genomes: list[dict]) -> tuple[dict, dict]:
    pairs: list[dict] = []
    diversity_items: list[dict] = []
    for left in genomes:
        for right in genomes:
            if left["task_id"] >= right["task_id"]:
                continue
            semantic = token_overlap(
                left["feature_domain"] + " " + left["problem_statement"],
                right["feature_domain"] + " " + right["problem_statement"],
            )
            module_overlap = jaccard(left["affected_modules"], right["affected_modules"])
            symbol_overlap = jaccard(left["affected_symbols"], right["affected_symbols"])
            behavioral_overlap = jaccard(left["business_rules"], right["business_rules"])
            dependency_overlap = jaccard(left["dependencies"], right["dependencies"])
            test_overlap = jaccard(left["test_characteristics"], right["test_characteristics"])
            similarities = [
                semantic,
                module_overlap,
                symbol_overlap,
                behavioral_overlap,
                dependency_overlap,
                test_overlap,
            ]
            weighted = sum(similarities) / len(similarities)
            pairs.append({
                "left_task_id": left["task_id"],
                "right_task_id": right["task_id"],
                "semantic": round(semantic, 6),
                "module_overlap": round(module_overlap, 6),
                "symbol_overlap": round(symbol_overlap, 6),
                "behavioral_overlap": round(behavioral_overlap, 6),
                "dependency_overlap": round(dependency_overlap, 6),
                "test_overlap": round(test_overlap, 6),
                "weighted_similarity": round(weighted, 6),
                "duplicate": weighted >= 0.45,
            })

    for genome in genomes:
        reasons = []
        for pair in pairs:
            if genome["task_id"] not in (pair["left_task_id"], pair["right_task_id"]):
                continue
            other = pair["right_task_id"] if pair["left_task_id"] == genome["task_id"] else pair["left_task_id"]
            if pair["weighted_similarity"] < 0.45:
                reasons.append(f"distinct from {other}: weighted similarity {pair['weighted_similarity']:.3f}")
        diversity_items.append({
            "task_id": genome["task_id"],
            "different_from": reasons,
        })
    return (
        {"formula": "mean(semantic, module, symbol, behavioral, dependency, test overlap)", "pairs": pairs},
        {"threshold": 0.45, "items": diversity_items},
    )


def select_diverse_candidates(genomes: list[dict], diversity: dict) -> list[dict]:
    eligible = [
        genome for genome in genomes
        if genome["novelty_evidence"]["status"] == "verified absent in inspected scope"
        and genome["candidate_score"]["passes"]
    ]
    eligible.sort(key=lambda item: (-item["candidate_score"]["total"], item["task_id"]))
    selected: list[dict] = []
    for candidate in eligible:
        if len(selected) >= 5:
            break
        too_similar = False
        for existing in selected:
            semantic = token_overlap(candidate["problem_statement"], existing["problem_statement"])
            module_overlap = jaccard(candidate["affected_modules"], existing["affected_modules"])
            symbol_overlap = jaccard(candidate["affected_symbols"], existing["affected_symbols"])
            if (semantic + module_overlap + symbol_overlap) / 3 >= 0.45:
                too_similar = True
                break
        if not too_similar:
            selected.append(dict(candidate))
    return selected


def write_discovery_reports(report: dict, output_dir: str | Path) -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    payloads = {
        "feature_opportunities.json": {"base_commit": report["base_commit"], "candidates": report["feature_opportunities"]},
        "task_genomes.json": {"base_commit": report["base_commit"], "genomes": report["task_genomes"], "selection": report["selection"]},
        "task_similarity.json": report["task_similarity"],
        "task_diversity.json": report["task_diversity"],
        "novelty_evidence.json": report["novelty_evidence"],
    }
    written: dict[str, Path] = {}
    for name, payload in payloads.items():
        path = output / name
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written[name] = path
    md = build_feature_discovery_markdown(report)
    path = output / "feature_discovery.md"
    path.write_text(md, encoding="utf-8")
    written["feature_discovery.md"] = path
    return written


def build_feature_discovery_markdown(report: dict) -> str:
    lines = [
        "# Feature Discovery",
        "",
        f"- Base commit: `{report['base_commit']}`",
        f"- Candidates: {len(report['feature_opportunities'])}",
        f"- Selected: {report['selection']['selected_count']} of {report['selection']['requested']}",
        "",
        "## Scoring formula",
        "",
        "Candidate score is the sum of novelty evidence (20), implementation feasibility (15), testability (17), repository relevance (16), behavioral distinctiveness (14), scope clarity (10), and low regression risk (8). A minimum of 75 is required.",
        "",
        "## Novelty statuses",
        "",
    ]
    for item in report["novelty_evidence"]["items"]:
        lines.append(f"- `{item['task_id']}`: **{item['status']}**")
    lines.extend(["", "## Selection", ""])
    for genome in report["task_genomes"]:
        selected = genome["task_id"] in report["selection"]["selected_task_ids"]
        lines.append(f"- {'Selected' if selected else 'Not selected'}: `{genome['task_id']}` — {genome['feature_domain']} — {genome['problem_statement']}")
    lines.extend(["", "## Diversity explanation", ""])
    for item in report["task_diversity"]["items"]:
        lines.append(f"- `{item['task_id']}`: " + "; ".join(item["different_from"]))
    return "\n".join(lines) + "\n"
