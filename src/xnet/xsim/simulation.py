"""Simulation, SimulationState, and SimulationListener for xsim."""

from __future__ import annotations

import time as _time
from enum import Enum, auto
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from xnet.xsim.clock import Phase, STANDARD_PHASES, SimTime
from xnet.xsim.component import Component
from xnet.xutil.id import XId

if TYPE_CHECKING:
    pass


class SimulationState(Enum):
    """Lifecycle states of a Simulation."""

    INITIAL = auto()
    READY = auto()
    STEPPING = auto()
    RUNNING = auto()
    FINISHED = auto()


@runtime_checkable
class SimulationListener(Protocol):
    """Observer protocol for simulation lifecycle events."""

    def simulation_component_added(self, sim: Simulation, component: Component) -> None: ...

    def simulation_component_removed(self, sim: Simulation, component: Component) -> None: ...

    def simulation_time_changed(self, sim: Simulation, time: SimTime) -> None: ...

    def simulation_state_changed(self, sim: Simulation, state: SimulationState) -> None: ...


class Simulation:
    """A discrete-event simulation engine.

    The simulation runs synchronously: :meth:`step` executes one full tick
    (all phases) and returns; :meth:`run` loops until a terminator fires or
    :meth:`finish` is called.

    Lifecycle::

        sim = Simulation(sim_id)
        sim.add_component(my_component)
        sim.init()    # INITIAL → READY
        sim.step()    # READY → STEPPING → READY  (one tick)
        sim.run()     # READY → RUNNING → FINISHED (runs to termination)

    Valid state transitions:

    +--------------------+----------+-------------------------------------+
    | Method             | Required | Result state                        |
    +====================+==========+=====================================+
    | init()             | INITIAL  | READY                               |
    +--------------------+----------+-------------------------------------+
    | step()             | READY or | STEPPING during tick; READY or      |
    |                    | RUNNING  | FINISHED after                      |
    +--------------------+----------+-------------------------------------+
    | run()              | READY or | RUNNING during loop; FINISHED after |
    |                    | STEPPING |                                     |
    +--------------------+----------+-------------------------------------+
    | pause()            | STEPPING | READY                               |
    |                    | or       |                                     |
    |                    | RUNNING  |                                     |
    +--------------------+----------+-------------------------------------+
    | finish()           | READY,   | FINISHED                            |
    |                    | STEPPING |                                     |
    |                    | or       |                                     |
    |                    | RUNNING  |                                     |
    +--------------------+----------+-------------------------------------+
    """

    def __init__(
        self,
        sim_id: XId,
        phases: tuple[Phase, ...] = STANDARD_PHASES,
        tick_delay: float = 0.0,
    ) -> None:
        """Create a new simulation.

        Args:
            sim_id: Identifier for this simulation.
            phases: Ordered tuple of phases executed each tick.
            tick_delay: Seconds to sleep between ticks when running.
                        0 (the default) means no sleep.
        """
        self._id = sim_id
        self._phases = phases
        self._tick_delay = tick_delay
        self._tick = 0
        self._state = SimulationState.INITIAL
        self._components: list[Component] = []
        self._listeners: list[SimulationListener] = []

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> XId:
        return self._id

    @property
    def tick(self) -> int:
        return self._tick

    @property
    def time(self) -> SimTime:
        """Current simulation time (start of next tick to be executed)."""
        return SimTime(self._tick, self._phases[0])

    @property
    def state(self) -> SimulationState:
        return self._state

    @property
    def tick_delay(self) -> float:
        return self._tick_delay

    @tick_delay.setter
    def tick_delay(self, value: float) -> None:
        self._tick_delay = max(0.0, value)

    # ------------------------------------------------------------------
    # Component management
    # ------------------------------------------------------------------

    @property
    def components(self) -> list[Component]:
        return list(self._components)

    def add_component(self, component: Component) -> None:
        if component not in self._components:
            self._components.append(component)
            self._notify_component_added(component)

    def remove_component(self, component: Component) -> None:
        if component in self._components:
            self._components.remove(component)
            self._notify_component_removed(component)

    # ------------------------------------------------------------------
    # Listener management
    # ------------------------------------------------------------------

    def add_listener(self, listener: SimulationListener) -> None:
        self._listeners.append(listener)

    def remove_listener(self, listener: SimulationListener) -> None:
        self._listeners.remove(listener)

    # ------------------------------------------------------------------
    # Lifecycle control
    # ------------------------------------------------------------------

    def init(self) -> None:
        """INITIAL → READY."""
        if self._state != SimulationState.INITIAL:
            raise IllegalStateError(f"init() requires INITIAL state, got {self._state.name}")
        self._set_state(SimulationState.READY)

    def step(self) -> None:
        """Execute one full tick (all phases) synchronously.

        READY or RUNNING → STEPPING during execution → READY (or FINISHED).
        """
        if self._state not in (SimulationState.READY, SimulationState.RUNNING):
            raise IllegalStateError(
                f"step() requires READY or RUNNING state, got {self._state.name}"
            )
        self._set_state(SimulationState.STEPPING)
        self._execute_tick()
        if self._state == SimulationState.STEPPING:
            self._set_state(SimulationState.READY)

    def run(self) -> None:
        """Loop step() until a terminator fires or finish() is called.

        READY or STEPPING → RUNNING → FINISHED.
        """
        if self._state not in (SimulationState.READY, SimulationState.STEPPING):
            raise IllegalStateError(
                f"run() requires READY or STEPPING state, got {self._state.name}"
            )
        self._set_state(SimulationState.RUNNING)
        while self._state == SimulationState.RUNNING:
            self._execute_tick()
            if self._tick_delay > 0.0 and self._state == SimulationState.RUNNING:
                _time.sleep(self._tick_delay)

    def pause(self) -> None:
        """STEPPING or RUNNING → READY.

        In the synchronous model this is a no-op (run() loops synchronously
        and cannot be interrupted from outside), but the state transition is
        preserved for API compatibility.
        """
        if self._state not in (SimulationState.STEPPING, SimulationState.RUNNING):
            raise IllegalStateError(
                f"pause() requires STEPPING or RUNNING state, got {self._state.name}"
            )
        if self._state != SimulationState.READY:
            self._set_state(SimulationState.READY)

    def finish(self) -> None:
        """Move to FINISHED from any active state.

        Called by terminators when their stopping condition is met.
        """
        if self._state not in (
            SimulationState.READY,
            SimulationState.STEPPING,
            SimulationState.RUNNING,
        ):
            raise IllegalStateError(
                f"finish() requires READY, STEPPING, or RUNNING state, got {self._state.name}"
            )
        self._set_state(SimulationState.FINISHED)

    # ------------------------------------------------------------------
    # Internal tick execution
    # ------------------------------------------------------------------

    def _execute_tick(self) -> None:
        """Execute all phases for the current tick, then increment tick."""
        for phase in self._phases:
            if self._state == SimulationState.FINISHED:
                break
            self._execute_phase(SimTime(self._tick, phase))
        if self._state != SimulationState.FINISHED:
            self._tick += 1
            self._notify_time_changed(SimTime(self._tick, self._phases[0]))

    def _execute_phase(self, time: SimTime) -> None:
        """Update all components for *time*, checking terminators after each."""
        from xnet.xsim.terminator import Terminator

        for component in list(self._components):
            component.update(time)
            if (
                isinstance(component, Terminator)
                and component.terminal_condition_reached()
                and self._state != SimulationState.FINISHED
            ):
                self.finish()

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------

    def _set_state(self, state: SimulationState) -> None:
        self._state = state
        self._notify_state_changed(state)

    # ------------------------------------------------------------------
    # Listener notifications
    # ------------------------------------------------------------------

    def _notify_component_added(self, component: Component) -> None:
        for listener in self._listeners:
            listener.simulation_component_added(self, component)

    def _notify_component_removed(self, component: Component) -> None:
        for listener in self._listeners:
            listener.simulation_component_removed(self, component)

    def _notify_time_changed(self, time: SimTime) -> None:
        for listener in self._listeners:
            listener.simulation_time_changed(self, time)

    def _notify_state_changed(self, state: SimulationState) -> None:
        for listener in self._listeners:
            listener.simulation_state_changed(self, state)

    # ------------------------------------------------------------------
    # Representation
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return f"Simulation({self._id!r}, tick={self._tick}, state={self._state.name})"


class IllegalStateError(Exception):
    """Raised when a lifecycle method is called in a disallowed state."""
