"""Tests for xnet.xsim.clock: Phase, SimTime, STANDARD_PHASES."""

import pytest

from xnet.xsim.clock import Phase, STANDARD_PHASES, SimTime


# ---------------------------------------------------------------------------
# Phase
# ---------------------------------------------------------------------------


def test_phase_values_are_ordered() -> None:
    assert Phase.PREPARE < Phase.CALCULATE < Phase.UPDATE < Phase.CLEAN_UP


def test_standard_phases_order() -> None:
    assert STANDARD_PHASES == (Phase.PREPARE, Phase.CALCULATE, Phase.UPDATE, Phase.CLEAN_UP)


def test_phase_is_int_enum() -> None:
    assert isinstance(Phase.PREPARE, int)


# ---------------------------------------------------------------------------
# SimTime construction
# ---------------------------------------------------------------------------


def test_simtime_stores_tick_and_phase() -> None:
    t = SimTime(3, Phase.CALCULATE)
    assert t.tick == 3
    assert t.phase == Phase.CALCULATE


def test_simtime_is_frozen() -> None:
    t = SimTime(0, Phase.PREPARE)
    with pytest.raises((AttributeError, TypeError)):
        t.tick = 99  # type: ignore[misc]


def test_simtime_equality() -> None:
    assert SimTime(5, Phase.UPDATE) == SimTime(5, Phase.UPDATE)


def test_simtime_inequality_tick() -> None:
    assert SimTime(1, Phase.PREPARE) != SimTime(2, Phase.PREPARE)


def test_simtime_inequality_phase() -> None:
    assert SimTime(0, Phase.PREPARE) != SimTime(0, Phase.CLEAN_UP)


def test_simtime_hashable() -> None:
    s = {SimTime(0, Phase.PREPARE), SimTime(0, Phase.PREPARE), SimTime(1, Phase.PREPARE)}
    assert len(s) == 2


# ---------------------------------------------------------------------------
# SimTime ordering
# ---------------------------------------------------------------------------


def test_simtime_earlier_tick_is_less() -> None:
    assert SimTime(0, Phase.CLEAN_UP) < SimTime(1, Phase.PREPARE)


def test_simtime_same_tick_earlier_phase_is_less() -> None:
    assert SimTime(2, Phase.PREPARE) < SimTime(2, Phase.CALCULATE)
    assert SimTime(2, Phase.CALCULATE) < SimTime(2, Phase.UPDATE)
    assert SimTime(2, Phase.UPDATE) < SimTime(2, Phase.CLEAN_UP)


def test_simtime_sorted_gives_natural_order() -> None:
    times = [
        SimTime(1, Phase.PREPARE),
        SimTime(0, Phase.CLEAN_UP),
        SimTime(0, Phase.PREPARE),
        SimTime(1, Phase.CLEAN_UP),
    ]
    expected = [
        SimTime(0, Phase.PREPARE),
        SimTime(0, Phase.CLEAN_UP),
        SimTime(1, Phase.PREPARE),
        SimTime(1, Phase.CLEAN_UP),
    ]
    assert sorted(times) == expected


# ---------------------------------------------------------------------------
# SimTime __str__
# ---------------------------------------------------------------------------


def test_simtime_str() -> None:
    assert str(SimTime(7, Phase.UPDATE)) == "7:UPDATE"
