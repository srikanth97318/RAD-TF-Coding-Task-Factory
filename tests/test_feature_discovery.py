import json
import subprocess

from rad_tf.discovery.engine import (
    CANDIDATES,
    candidate_novelty,
    candidate_score,
    compare_candidates,
    jaccard,
    select_diverse_candidates,
    validate_genome,
)


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def test_candidate_extraction():
    assert len(CANDIDATES) == 5
    assert len({item["task_id"] for item in CANDIDATES}) == 5
    assert all(item["affected_modules"] for item in CANDIDATES)


def test_novelty_status_handling(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "docs").mkdir()
    candidate = dict(CANDIDATES[0])
    novelty = candidate_novelty(candidate, tmp_path)
    assert novelty["status"] in {
        "verified absent in inspected scope",
        "possibly existing",
        "rejected",
        "requires human review",
    }


def test_genome_schema_validation():
    genome = {
        "task_id": "TEST-1",
        "feature_domain": "testing",
        "problem_statement": "problem",
        "expected_behavior": "behavior",
        "acceptance_criteria": ["criterion"],
        "affected_modules": ["module.py"],
        "affected_symbols": ["symbol"],
        "dependencies": ["dependency"],
        "input_output_patterns": ["input/output"],
        "state_transitions": ["state"],
        "business_rules": ["rule"],
        "edge_cases": ["edge"],
        "test_characteristics": ["test"],
        "expected_patch_scope": "small",
        "novelty_evidence": {"status": "verified absent in inspected scope"},
        "risk_score": 2,
        "candidate_score": {"total": 100, "passes": True},
    }
    assert validate_genome(genome) == []
    del genome["edge_cases"]
    assert "edge_cases" in validate_genome(genome)


def test_similarity_calculation_and_duplicate_rejection():
    assert jaccard(["a", "b"], ["b", "c"]) == 0.3333333333333333

    genomes = []
    for candidate in CANDIDATES:
        genomes.append({
            "task_id": candidate["task_id"],
            "feature_domain": candidate["feature_domain"],
            "problem_statement": candidate["problem_statement"],
            "affected_modules": candidate["affected_modules"],
            "affected_symbols": candidate["affected_symbols"],
            "dependencies": candidate["dependencies"],
            "business_rules": candidate["business_rules"],
            "test_characteristics": candidate["test_characteristics"],
            "novelty_evidence": {"status": "verified absent in inspected scope"},
            "candidate_score": {"total": 100, "passes": True},
        })
    similarity, diversity = compare_candidates(genomes)
    assert similarity["pairs"]
    assert diversity["items"]
    assert all("weighted_similarity" in pair for pair in similarity["pairs"])


def test_candidate_scoring():
    score = candidate_score(CANDIDATES[0], "verified absent in inspected scope")
    assert score["total"] >= score["threshold"]
    assert score["passes"] is True
    uncertain = candidate_score(CANDIDATES[0], "possibly existing")
    assert uncertain["total"] < score["total"]


def test_five_task_selection():
    genomes = []
    for candidate in CANDIDATES:
        genomes.append({
            "task_id": candidate["task_id"],
            "feature_domain": candidate["feature_domain"],
            "problem_statement": candidate["problem_statement"],
            "affected_modules": candidate["affected_modules"],
            "affected_symbols": candidate["affected_symbols"],
            "dependencies": candidate["dependencies"],
            "novelty_evidence": {"status": "verified absent in inspected scope"},
            "candidate_score": {"total": 100, "passes": True},
        })
    selected = select_diverse_candidates(genomes, {})
    assert len(selected) == 5


def test_insufficient_candidate_behavior():
    candidate = CANDIDATES[0]
    genome = {
        "task_id": candidate["task_id"],
        "problem_statement": candidate["problem_statement"],
        "affected_modules": candidate["affected_modules"],
        "affected_symbols": candidate["affected_symbols"],
        "feature_domain": candidate["feature_domain"],
        "novelty_evidence": {"status": "possibly existing"},
        "candidate_score": {"total": 60, "passes": False},
    }
    assert select_diverse_candidates([genome], {}) == []
