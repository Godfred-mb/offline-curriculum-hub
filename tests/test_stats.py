"""Statistics against textbook values."""
import numpy as np
import pytest

import stats


def test_mcnemar_exact_textbook():
    # 9 pairs favour main, 1 favours the rung: p = 2 * (C(10,0) + C(10,1)) / 2^10 = 0.021484375
    a = [1] * 9 + [0] + [1] * 20
    b = [0] * 9 + [1] + [1] * 20
    n01, n10, p = stats.mcnemar_exact(a, b)
    assert (n10, n01) == (9, 1)
    assert p == pytest.approx(0.021484375)


def test_mcnemar_no_discordance():
    assert stats.mcnemar_exact([1, 0, 1], [1, 0, 1])[2] == 1.0


def test_holm_textbook():
    assert np.allclose(stats.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert np.allclose(stats.holm([0.5, 0.5]), [1.0, 1.0])


# Krippendorff (2011), "Computing Krippendorff's alpha-reliability", reliability data with 4 coders x 12 units.
KRIPP = [
    [1, 2, 3, 3, 2, 1, 4, 1, 2, None, None, None],
    [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, None, 3],
    [None, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, None],
    [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, None],
]


def units():
    return [[KRIPP[c][u] for c in range(4)] for u in range(12)]


@pytest.mark.parametrize("level,expected", [("nominal", 0.743), ("ordinal", 0.815), ("interval", 0.849)])
def test_krippendorff_textbook(level, expected):
    assert stats.krippendorff_alpha(units(), level) == pytest.approx(expected, abs=0.001)


def test_cohen_kappa_textbook():
    # 2x2 table: both yes 20, A yes B no 5, A no B yes 10, both no 15 (n=50): po=0.70, pe=0.50, kappa=0.40
    x = [1] * 20 + [1] * 5 + [0] * 10 + [0] * 15
    y = [1] * 20 + [0] * 5 + [1] * 10 + [0] * 15
    assert stats.cohen_kappa(x, y) == pytest.approx(0.40)


def test_bootstrap_and_tost():
    a = np.array([1, 1, 0, 1] * 30)
    b = a.copy()
    d, lo, hi = stats.paired_bootstrap(a, b, ["s"] * len(a), 500, 1)
    assert d == 0 and lo == 0 and hi == 0
    assert stats.tost(a, b, ["s"] * len(a), 0.10, 500, 1)["equivalent"]
