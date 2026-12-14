import numpy as np
import pytest

from s1_audit.audit import index_records
from s1_audit.statistics import holm, paired_summary


def test_two_repairs_on_thirty_questions_are_not_strong_evidence():
    base = np.array([1] * 15 + [0] * 15)
    treatment = base.copy()
    treatment[15:17] = 1
    result = paired_summary(base, treatment)
    assert result["repairs"] == 2
    assert result["regressions"] == 0
    assert result["delta_pp"] == pytest.approx(100 * 2 / 30)
    assert result["mcnemar_p"] == 0.5


def test_pairing_matters_even_for_identical_aggregate_gain():
    a = paired_summary([0] * 10 + [1] * 8, [1] * 10 + [0] * 8)
    assert a["repairs"] == 10 and a["regressions"] == 8
    assert a["mcnemar_p"] > 0.5


def test_unchanged_answers_have_zero_effect():
    result = paired_summary([0, 1], [0, 1])
    assert result["ci95_pp"] == [0.0, 0.0]
    assert result["mcnemar_p"] == 1


def test_holm_respects_original_order_and_monotonicity():
    assert holm([0.03, 0.01, 0.9]) == pytest.approx([0.06, 0.03, 0.9])


def test_duplicate_questions_fail_instead_of_mispairing():
    row = {"doc": {"problem": "same question"}, "exact_match": 1}
    with pytest.raises(ValueError, match="Duplicate"):
        index_records([row, row])


def test_gpqa_question_schema_pairs_by_content():
    row = {"doc": {"Question": "  A science question "}, "exact_match": 0}
    assert list(index_records([row])) == ["A science question"]
