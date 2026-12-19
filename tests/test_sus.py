"""Тести обчислення шкали SUS."""

import pytest
from eval.sus import sus_score


def test_sus_score_calculation():
    assert sus_score([4, 2, 4, 2, 4, 2, 4, 2, 4, 2]) == 75.0
    assert sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100.0
    assert sus_score([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]) == 0.0

    with pytest.raises(ValueError):
        sus_score([3, 3, 3])
