"""Tests for xnet.xsim.terminator: TickTerminator and DataTerminator."""

import pytest

from xnet.xsim.border import Address, Border
from xnet.xsim.clock import Phase, SimTime
from xnet.xsim.simulation import Simulation, SimulationState
from xnet.xsim.terminator import DataTerminator, TickTerminator
from xnet.xsim.component import Component
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Minimal component for wiring DataTerminator
# ---------------------------------------------------------------------------


class _Source(Component):
    def __init__(self, cid: XId, part_id: XId) -> None:
        super().__init__(cid, frozenset({part_id}), frozenset())
        self._part_id = part_id
        self._value: object = None

    def set_value(self, value: object) -> None:
        self._value = value

    def get_data(self, part_id: XId) -> object:
        return self._value if part_id == self._part_id else None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass


# ---------------------------------------------------------------------------
# TickTerminator
# ---------------------------------------------------------------------------


def test_tick_terminator_zero_bound_raises() -> None:
    sim = Simulation(XId("sim"))
    with pytest.raises(ValueError):
        TickTerminator(XId("t"), sim, 0)


def test_tick_terminator_negative_bound_raises() -> None:
    sim = Simulation(XId("sim"))
    with pytest.raises(ValueError):
        TickTerminator(XId("t"), sim, -1)


def test_tick_terminator_not_reached_initially() -> None:
    sim = Simulation(XId("sim"))
    t = TickTerminator(XId("t"), sim, 5)
    assert not t.terminal_condition_reached()


def test_tick_terminator_fires_at_tick_bound() -> None:
    sim = Simulation(XId("sim"))
    sim.init()
    t = TickTerminator(XId("t"), sim, 3)
    sim.add_component(t)
    sim.run()
    assert sim.tick == 3
    assert sim.state == SimulationState.FINISHED


def test_tick_terminator_bound_of_one() -> None:
    sim = Simulation(XId("sim"))
    sim.init()
    t = TickTerminator(XId("t"), sim, 1)
    sim.add_component(t)
    sim.run()
    assert sim.tick == 1


def test_tick_terminator_fires_during_clean_up_phase() -> None:
    """The TickTerminator updates its state in clean_up() only."""
    sim = Simulation(XId("sim"))
    t = TickTerminator(XId("t"), sim, 1)
    sim.add_component(t)
    sim.init()

    # After PREPARE/CALCULATE/UPDATE of tick 0: not yet fired
    for phase in (Phase.PREPARE, Phase.CALCULATE, Phase.UPDATE):
        t.update(SimTime(0, phase))
    assert not t.terminal_condition_reached()

    # After CLEAN_UP of tick 0 with sim.tick still 0: fires (0 >= 1 is False)
    # Actually tick bound is 1 and sim.tick is 0 at start, so 0 >= 1 is False.
    # It fires when sim.tick >= tick_bound. With tick_bound=1:
    # tick 0 CLEAN_UP: sim.tick=0 → 0 >= 1 is False
    # tick 1 CLEAN_UP: sim.tick=1 → 1 >= 1 is True
    sim.step()  # completes tick 0; sim.tick becomes 1 after tick executes
    assert not t.terminal_condition_reached()  # was evaluated at sim.tick=0

    sim.step()  # completes tick 1; CLEAN_UP runs with sim.tick=1
    assert t.terminal_condition_reached()


def test_tick_terminator_tick_bound_property() -> None:
    sim = Simulation(XId("sim"))
    t = TickTerminator(XId("t"), sim, 10)
    assert t.tick_bound == 10


def test_tick_terminator_has_no_source_ids() -> None:
    sim = Simulation(XId("sim"))
    t = TickTerminator(XId("t"), sim, 5)
    assert t.source_ids == frozenset()


# ---------------------------------------------------------------------------
# DataTerminator
# ---------------------------------------------------------------------------


def _make_data_term_sim(threshold: float) -> tuple[Simulation, DataTerminator, _Source]:
    sim = Simulation(XId("sim"))
    val_id = XId("val")
    watch_id = XId("watch")

    source = _Source(XId("src"), val_id)
    terminator = DataTerminator(XId("term"), {watch_id: lambda d: float(d) >= threshold})  # type: ignore[arg-type]

    border = Border()
    border.associate(Address(source, val_id), Address(terminator, watch_id))
    terminator.add_border(border)

    sim.add_component(source)
    sim.add_component(terminator)
    sim.init()
    return sim, terminator, source


def test_data_terminator_empty_conditions_raises() -> None:
    with pytest.raises(ValueError):
        DataTerminator(XId("t"), {})


def test_data_terminator_not_reached_when_condition_false() -> None:
    sim, term, src = _make_data_term_sim(10.0)
    src.set_value(5.0)
    sim.step()  # condition 5.0 >= 10.0 is False
    assert not term.terminal_condition_reached()
    assert sim.state != SimulationState.FINISHED


def test_data_terminator_fires_when_condition_true() -> None:
    sim, term, src = _make_data_term_sim(10.0)
    src.set_value(5.0)
    sim.step()
    src.set_value(15.0)
    sim.run()
    assert sim.state == SimulationState.FINISHED
    assert term.terminal_condition_reached()


def test_data_terminator_fires_immediately_on_first_tick() -> None:
    sim, term, src = _make_data_term_sim(0.0)
    src.set_value(1.0)
    sim.run()
    # The terminator fires during tick 0's CLEAN_UP phase (the last phase of
    # the tick).  finish() is called before self._tick is incremented, so
    # sim.tick is 0 when the simulation stops.
    assert sim.tick == 0
    assert sim.state == SimulationState.FINISHED


def test_data_terminator_get_data_returns_satisfied_status() -> None:
    watch_id = XId("watch")
    term = DataTerminator(XId("t"), {watch_id: lambda d: bool(d)})  # type: ignore[arg-type]
    result = term.get_data(watch_id)
    assert result is False  # unsatisfied initially


def test_data_terminator_target_ids_match_conditions_keys() -> None:
    cond_id = XId("cond")
    term = DataTerminator(XId("t"), {cond_id: lambda _: True})  # type: ignore[arg-type]
    assert term.target_ids == frozenset({cond_id})


def test_data_terminator_prepare_does_not_pull_data() -> None:
    """DataTerminator overrides prepare() to be a no-op."""
    sim = Simulation(XId("sim"))
    watch_id = XId("w")
    term = DataTerminator(XId("term"), {watch_id: lambda d: True})  # type: ignore[arg-type]
    # Even if a border is attached, prepare should NOT trigger retrieve_foreign_data
    # (only clean_up does). We verify that terminal condition is not reached after
    # a PREPARE-only update.
    term.update(SimTime(0, Phase.PREPARE))
    assert not term.terminal_condition_reached()
