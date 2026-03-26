"""Tests for xnet.xutil.config: Range."""

import pytest

from xnet.xutil.config import Range


# ---------------------------------------------------------------------------
# Construction and validation
# ---------------------------------------------------------------------------


def test_range_open_has_no_bounds() -> None:
    r: Range[float] = Range()
    assert r.minimum is None
    assert r.maximum is None


def test_range_min_gt_max_raises() -> None:
    with pytest.raises(ValueError):
        Range(10.0, 5.0)


def test_range_point_min_equals_max() -> None:
    r = Range.point(7)
    assert r.minimum == 7
    assert r.maximum == 7


def test_range_open_classmethod() -> None:
    r: Range[int] = Range.open()
    assert r.minimum is None and r.maximum is None


# ---------------------------------------------------------------------------
# contains
# ---------------------------------------------------------------------------


def test_range_contains_none_is_false() -> None:
    r: Range[int] = Range(0, 10)
    assert not r.contains(None)


def test_range_contains_value_at_minimum() -> None:
    assert Range(0, 10).contains(0)


def test_range_contains_value_at_maximum() -> None:
    assert Range(0, 10).contains(10)


def test_range_contains_value_in_middle() -> None:
    assert Range(0.0, 1.0).contains(0.5)


def test_range_does_not_contain_below_minimum() -> None:
    assert not Range(0, 10).contains(-1)


def test_range_does_not_contain_above_maximum() -> None:
    assert not Range(0, 10).contains(11)


def test_range_open_contains_any_value() -> None:
    r: Range[float] = Range()
    assert r.contains(-1e9)
    assert r.contains(0.0)
    assert r.contains(1e9)


def test_range_open_min_contains_above_any() -> None:
    r: Range[int] = Range(minimum=5)
    assert r.contains(5)
    assert r.contains(1000)
    assert not r.contains(4)


def test_range_open_max_contains_below_any() -> None:
    r: Range[int] = Range(maximum=5)
    assert r.contains(5)
    assert r.contains(-1000)
    assert not r.contains(6)


# ---------------------------------------------------------------------------
# vet
# ---------------------------------------------------------------------------


def test_range_vet_value_in_range() -> None:
    assert Range(0.0, 1.0).vet(0.5) == 0.5


def test_range_vet_below_minimum_clamps_to_minimum() -> None:
    assert Range(0, 10).vet(-5) == 0


def test_range_vet_above_maximum_clamps_to_maximum() -> None:
    assert Range(0, 10).vet(20) == 10


def test_range_vet_none_returns_minimum() -> None:
    assert Range(3, 9).vet(None) == 3


def test_range_vet_none_open_range_returns_none() -> None:
    r: Range[float] = Range()
    assert r.vet(None) is None


def test_range_vet_at_boundary() -> None:
    r: Range[int] = Range(0, 10)
    assert r.vet(0) == 0
    assert r.vet(10) == 10


# ---------------------------------------------------------------------------
# __str__
# ---------------------------------------------------------------------------


def test_range_str_point() -> None:
    assert str(Range.point(5)) == "5"


def test_range_str_bounded() -> None:
    assert str(Range(0, 10)) == "[0 .. 10]"


def test_range_str_open() -> None:
    assert str(Range[float]()) == "[* .. *]"


def test_range_str_open_min() -> None:
    assert str(Range(maximum=5)) == "[* .. 5]"


def test_range_str_open_max() -> None:
    assert str(Range(minimum=3)) == "[3 .. *]"


# ---------------------------------------------------------------------------
# Equality and hashability (frozen dataclass)
# ---------------------------------------------------------------------------


def test_range_equality() -> None:
    assert Range(0, 10) == Range(0, 10)


def test_range_inequality() -> None:
    assert Range(0, 10) != Range(0, 11)


def test_range_hashable() -> None:
    s = {Range(0, 1), Range(0, 1), Range(0, 2)}
    assert len(s) == 2
