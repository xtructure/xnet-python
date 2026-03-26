"""Tests for xnet.xsim.simulation: Simulation lifecycle, tick sequencing."""

import pytest

from xnet.xsim.border import Address
from xnet.xsim.clock import Phase, SimTime
from xnet.xsim.component import Component
from xnet.xsim.simulation import IllegalStateError, Simulation, SimulationListener, SimulationState
from xnet.xsim.terminator import TickTerminator
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Minimal component helpers
# ---------------------------------------------------------------------------


class _LoggingComponent(Component):
    """Records (tick, phase) for every update() call."""

    def __init__(self, cid: XId) -> None:
        super().__init__(cid, frozenset(), frozenset())
        self.calls: list[SimTime] = []

    def get_data(self, part_id: XId) -> object:
        return None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass

    def update(self, time: SimTime) -> None:
        self.calls.append(time)
        super().update(time)


class _RecordingListener:
    """Collects all SimulationListener events."""

    def __init__(self) -> None:
        self.states: list[SimulationState] = []
        self.times: list[SimTime] = []
        self.added: list[Component] = []
        self.removed: list[Component] = []

    def simulation_component_added(self, sim: Simulation, component: Component) -> None:
        self.added.append(component)

    def simulation_component_removed(self, sim: Simulation, component: Component) -> None:
        self.removed.append(component)

    def simulation_time_changed(self, sim: Simulation, time: SimTime) -> None:
        self.times.append(time)

    def simulation_state_changed(self, sim: Simulation, state: SimulationState) -> None:
        self.states.append(state)


def _make_sim() -> Simulation:
    return Simulation(XId("sim"))


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_simulation_starts_in_initial_state() -> None:
    sim = _make_sim()
    assert sim.state == SimulationState.INITIAL


def test_simulation_starts_at_tick_zero() -> None:
    sim = _make_sim()
    assert sim.tick == 0


def test_simulation_id() -> None:
    sim = Simulation(XId("my-sim"))
    assert sim.id == XId("my-sim")


# ---------------------------------------------------------------------------
# init()
# ---------------------------------------------------------------------------


def test_init_moves_to_ready() -> None:
    sim = _make_sim()
    sim.init()
    assert sim.state == SimulationState.READY


def test_init_twice_raises() -> None:
    sim = _make_sim()
    sim.init()
    with pytest.raises(IllegalStateError):
        sim.init()


def test_init_from_wrong_state_raises() -> None:
    sim = _make_sim()
    sim.init()
    sim.finish()
    with pytest.raises(IllegalStateError):
        sim.init()


# ---------------------------------------------------------------------------
# finish()
# ---------------------------------------------------------------------------


def test_finish_from_ready() -> None:
    sim = _make_sim()
    sim.init()
    sim.finish()
    assert sim.state == SimulationState.FINISHED


def test_finish_from_initial_raises() -> None:
    sim = _make_sim()
    with pytest.raises(IllegalStateError):
        sim.finish()


def test_finish_from_finished_raises() -> None:
    sim = _make_sim()
    sim.init()
    sim.finish()
    with pytest.raises(IllegalStateError):
        sim.finish()


# ---------------------------------------------------------------------------
# pause()
# ---------------------------------------------------------------------------


def test_pause_from_initial_raises() -> None:
    sim = _make_sim()
    with pytest.raises(IllegalStateError):
        sim.pause()


def test_pause_from_ready_raises() -> None:
    sim = _make_sim()
    sim.init()
    with pytest.raises(IllegalStateError):
        sim.pause()


# ---------------------------------------------------------------------------
# step()
# ---------------------------------------------------------------------------


def test_step_requires_init_first() -> None:
    sim = _make_sim()
    with pytest.raises(IllegalStateError):
        sim.step()


def test_step_executes_one_tick() -> None:
    sim = _make_sim()
    comp = _LoggingComponent(XId("c"))
    sim.add_component(comp)
    sim.init()
    sim.step()

    assert sim.tick == 1
    # 4 phases fired for tick 0
    assert comp.calls == [
        SimTime(0, Phase.PREPARE),
        SimTime(0, Phase.CALCULATE),
        SimTime(0, Phase.UPDATE),
        SimTime(0, Phase.CLEAN_UP),
    ]


def test_step_returns_to_ready_after_tick() -> None:
    sim = _make_sim()
    sim.init()
    sim.step()
    assert sim.state == SimulationState.READY


def test_step_increments_tick_each_call() -> None:
    sim = _make_sim()
    sim.init()
    sim.step()
    sim.step()
    sim.step()
    assert sim.tick == 3


# ---------------------------------------------------------------------------
# Phase ordering within a tick
# ---------------------------------------------------------------------------


def test_phases_fire_in_prepare_calculate_update_cleanup_order() -> None:
    sim = _make_sim()
    comp = _LoggingComponent(XId("c"))
    sim.add_component(comp)
    sim.init()
    sim.step()

    phases = [t.phase for t in comp.calls]
    assert phases == [Phase.PREPARE, Phase.CALCULATE, Phase.UPDATE, Phase.CLEAN_UP]


def test_phases_fire_at_correct_tick() -> None:
    sim = _make_sim()
    comp = _LoggingComponent(XId("c"))
    sim.add_component(comp)
    sim.init()
    sim.step()
    sim.step()

    ticks = [t.tick for t in comp.calls]
    assert ticks == [0, 0, 0, 0, 1, 1, 1, 1]


# ---------------------------------------------------------------------------
# run() with TickTerminator
# ---------------------------------------------------------------------------


def test_run_stops_after_tick_bound() -> None:
    sim = _make_sim()
    terminator = TickTerminator(XId("term"), sim, 3)
    sim.add_component(terminator)
    sim.init()
    sim.run()

    assert sim.state == SimulationState.FINISHED
    assert sim.tick == 3


def test_run_from_finished_raises() -> None:
    sim = _make_sim()
    sim.add_component(TickTerminator(XId("t"), sim, 1))
    sim.init()
    sim.run()
    with pytest.raises(IllegalStateError):
        sim.run()


def test_run_without_terminator_runs_indefinitely_so_use_step() -> None:
    # This test uses step() to avoid an infinite loop
    sim = _make_sim()
    comp = _LoggingComponent(XId("c"))
    sim.add_component(comp)
    sim.init()
    for _ in range(5):
        sim.step()
    assert sim.tick == 5


# ---------------------------------------------------------------------------
# Component management
# ---------------------------------------------------------------------------


def test_add_component_registers_it() -> None:
    sim = _make_sim()
    c = _LoggingComponent(XId("c"))
    sim.add_component(c)
    assert c in sim.components


def test_add_component_twice_is_idempotent() -> None:
    sim = _make_sim()
    c = _LoggingComponent(XId("c"))
    sim.add_component(c)
    sim.add_component(c)
    assert sim.components.count(c) == 1


def test_remove_component_deregisters_it() -> None:
    sim = _make_sim()
    c = _LoggingComponent(XId("c"))
    sim.add_component(c)
    sim.remove_component(c)
    assert c not in sim.components


# ---------------------------------------------------------------------------
# Listeners
# ---------------------------------------------------------------------------


def test_listener_notified_of_state_changes() -> None:
    sim = _make_sim()
    listener = _RecordingListener()
    sim.add_listener(listener)
    sim.init()
    sim.finish()
    assert SimulationState.READY in listener.states
    assert SimulationState.FINISHED in listener.states


def test_listener_notified_of_component_added() -> None:
    sim = _make_sim()
    listener = _RecordingListener()
    sim.add_listener(listener)
    c = _LoggingComponent(XId("c"))
    sim.add_component(c)
    assert c in listener.added


def test_listener_notified_of_component_removed() -> None:
    sim = _make_sim()
    listener = _RecordingListener()
    sim.add_listener(listener)
    c = _LoggingComponent(XId("c"))
    sim.add_component(c)
    sim.remove_component(c)
    assert c in listener.removed


def test_listener_notified_of_time_change_after_step() -> None:
    sim = _make_sim()
    listener = _RecordingListener()
    sim.add_listener(listener)
    sim.init()
    sim.step()
    # Should have seen a time change after the tick completed
    assert len(listener.times) >= 1


def test_remove_listener_stops_notifications() -> None:
    sim = _make_sim()
    listener = _RecordingListener()
    sim.add_listener(listener)
    sim.remove_listener(listener)
    sim.init()
    assert listener.states == []


# ---------------------------------------------------------------------------
# Multiple components — all updated each tick
# ---------------------------------------------------------------------------


def test_all_components_updated_each_tick() -> None:
    sim = _make_sim()
    comps = [_LoggingComponent(XId(f"c{i}")) for i in range(3)]
    for c in comps:
        sim.add_component(c)
    sim.init()
    sim.step()

    for c in comps:
        assert len(c.calls) == 4  # 4 phases
