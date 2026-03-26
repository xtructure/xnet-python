"""Tests for xnet.xsim.reporter: Reporter base class."""

import io

import pytest

from xnet.xsim.border import Address, Border
from xnet.xsim.clock import Phase, SimTime
from xnet.xsim.reporter import Reporter
from xnet.xsim.component import Component
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Concrete Reporter for testing
# ---------------------------------------------------------------------------


class _SummingReporter(Reporter):
    """Sums all observed values and reports the total."""

    def __init__(self, component_id: XId, target_ids: set[XId]) -> None:
        total_id = XId("total")
        super().__init__(component_id, frozenset({total_id}), frozenset(target_ids))
        self._total_id = total_id

    def calculate(self) -> None:
        total = sum(v for v in self._observations.values() if isinstance(v, (int, float)))
        self._statistics[self._total_id] = total

    def write(self, out: io.TextIOBase) -> None:  # type: ignore[override]
        out.write(f"total={self._statistics.get(self._total_id, 0)}\n")


class _SimpleSource(Component):
    def __init__(self, cid: XId, part_id: XId) -> None:
        super().__init__(cid, frozenset({part_id}), frozenset())
        self._part_id = part_id
        self._value: object = 0

    def set_value(self, v: object) -> None:
        self._value = v

    def get_data(self, part_id: XId) -> object:
        return self._value if part_id == self._part_id else None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_reporter_stores_source_and_target_ids() -> None:
    tgt_id = XId("obs")
    r = _SummingReporter(XId("r"), {tgt_id})
    assert tgt_id in r.target_ids
    assert XId("total") in r.source_ids


# ---------------------------------------------------------------------------
# prepare() clears observations
# ---------------------------------------------------------------------------


def test_prepare_clears_observations_each_tick() -> None:
    obs_id = XId("obs")
    r = _SummingReporter(XId("r"), {obs_id})

    # Manually inject an observation
    r._observations[obs_id] = 99  # type: ignore[assignment]

    # prepare() must clear before pulling new data
    r.update(SimTime(0, Phase.PREPARE))
    assert r._observations == {}


# ---------------------------------------------------------------------------
# Foreign data flows into observations
# ---------------------------------------------------------------------------


def test_add_foreign_data_stores_in_observations() -> None:
    obs_id = XId("obs")
    r = _SummingReporter(XId("r"), {obs_id})
    src = _SimpleSource(XId("src"), XId("val"))
    r.add_foreign_data(obs_id, Address(src, XId("val")), 42)
    assert r._observations[obs_id] == 42


def test_reporter_receives_foreign_data_via_border() -> None:
    val_id = XId("val")
    obs_id = XId("obs")
    src = _SimpleSource(XId("src"), val_id)
    src.set_value(7)

    r = _SummingReporter(XId("r"), {obs_id})
    border = Border()
    border.associate(Address(src, val_id), Address(r, obs_id))
    r.add_border(border)

    r.update(SimTime(0, Phase.PREPARE))
    assert r._observations[obs_id] == 7


# ---------------------------------------------------------------------------
# Statistics computed from observations
# ---------------------------------------------------------------------------


def test_reporter_computes_statistics_from_observations() -> None:
    a_id = XId("a")
    b_id = XId("b")
    src_a = _SimpleSource(XId("sa"), XId("va"))
    src_b = _SimpleSource(XId("sb"), XId("vb"))
    src_a.set_value(3)
    src_b.set_value(5)

    r = _SummingReporter(XId("r"), {a_id, b_id})
    border = Border()
    border.associate(Address(src_a, XId("va")), Address(r, a_id))
    border.associate(Address(src_b, XId("vb")), Address(r, b_id))
    r.add_border(border)

    # PREPARE: pull observations; CALCULATE: compute statistics
    r.update(SimTime(0, Phase.PREPARE))
    r.update(SimTime(0, Phase.CALCULATE))

    assert r.get_data(XId("total")) == 8


# ---------------------------------------------------------------------------
# get_data returns from statistics
# ---------------------------------------------------------------------------


def test_get_data_returns_none_for_unknown_part_id() -> None:
    r = _SummingReporter(XId("r"), set())
    assert r.get_data(XId("unknown")) is None


def test_get_data_returns_computed_statistic() -> None:
    obs_id = XId("obs")
    r = _SummingReporter(XId("r"), {obs_id})
    r._observations[obs_id] = 10  # type: ignore[assignment]
    r.update(SimTime(0, Phase.CALCULATE))
    assert r.get_data(XId("total")) == 10


# ---------------------------------------------------------------------------
# write()
# ---------------------------------------------------------------------------


def test_reporter_write_outputs_statistics() -> None:
    obs_id = XId("obs")
    r = _SummingReporter(XId("r"), {obs_id})
    r._observations[obs_id] = 42  # type: ignore[assignment]
    r.update(SimTime(0, Phase.CALCULATE))

    buf = io.StringIO()
    r.write(buf)
    assert "42" in buf.getvalue()
