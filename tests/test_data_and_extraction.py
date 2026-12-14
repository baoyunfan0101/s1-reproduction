from s1_audit.datasets import proportional_sample
from s1_audit.inference import boxed_answer, integer_score


def test_nested_box_and_last_answer():
    assert boxed_answer(r"\boxed{0} then \boxed{\frac{1}{2}}") == r"\frac{1}{2}"
    assert boxed_answer(r"\boxed{broken") is None


def test_grading_never_uses_target_to_extract_answer():
    result = integer_score(r"Reasoning mentions 123. Final Answer: 25", "123")
    assert result["extracted_answer"] == "25"
    assert result["exact_match"] == 0
    assert integer_score(r"\boxed{025}", "25")["exact_match"] == 1


def test_stratified_sample_is_frozen_and_has_no_duplicates():
    rows = [{"id": i, "subject": "a" if i < 30 else "b", "level": "1"} for i in range(100)]
    sample = proportional_sample(rows, 20, 640)
    assert sample == proportional_sample(rows, 20, 640)
    assert len({r["id"] for r in sample}) == 20
    assert sum(r["subject"] == "a" for r in sample) == 6
