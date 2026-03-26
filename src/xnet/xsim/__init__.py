"""xnet.xsim — discrete-event simulation engine."""

from xnet.xsim.border import Address, Border, Transform
from xnet.xsim.clock import Phase, STANDARD_PHASES, SimTime
from xnet.xsim.component import Component
from xnet.xsim.reporter import Reporter
from xnet.xsim.simulation import IllegalStateError, Simulation, SimulationListener, SimulationState
from xnet.xsim.terminator import DataTerminator, TickTerminator, Terminator

__all__ = [
    # clock
    "Phase",
    "STANDARD_PHASES",
    "SimTime",
    # component
    "Component",
    # border
    "Address",
    "Border",
    "Transform",
    # simulation
    "Simulation",
    "SimulationState",
    "SimulationListener",
    "IllegalStateError",
    # terminator
    "Terminator",
    "TickTerminator",
    "DataTerminator",
    # reporter
    "Reporter",
]
