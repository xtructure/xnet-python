"""Tests for xnet.xsim.component: Component phase dispatch and border data."""

import pytest

from xnet.xsim.border import Address, Border
from xnet.xsim.clock import Phase, SimTime
from xnet.xsim.component import Component
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Concrete Component helpers
# ---------------------------------------------------------------------------

_CID = XId("comp")
_PART = XId("part")


class _CountingComponent(Component):
    """Records which phase methods are called and in what order."""

    def __init__(self, component_id: XId) -> None:
        super().__init__(component_id, frozenset(), frozenset())
        self.log: list[str] = []

    def get_data(self, part_id: XId) -> object:
        return None

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass

    def prepare_before_hook(self) -> None:
        self.log.append("prepare_before")

    def prepare(self) -> None:
        self.log.append("prepare")

    def prepare_after_hook(self) -> None:
        self.log.append("prepare_after")

    def calculate_before_hook(self) -> None:
        self.log.append("calculate_before")

    def calculate(self) -> None:
        self.log.append("calculate")

    def calculate_after_hook(self) -> None:
        self.log.append("calculate_after")

    def update_before_hook(self) -> None:
        self.log.append("update_before")

    def do_update(self) -> None:
        self.log.append("do_update")

    def update_after_hook(self) -> None:
        self.log.append("update_after")

    def clean_up_before_hook(self) -> None:
        self.log.append("clean_up_before")

    def clean_up(self) -> None:
        self.log.append("clean_up")

    def clean_up_after_hook(self) -> None:
        self.log.append("clean_up_after")


class _ValueComponent(Component):
    """Stores a value and exposes it via get_data."""

    def __init__(self, component_id: XId, source_ids: set[XId], target_ids: set[XId]) -> None:
        super().__init__(component_id, source_ids, target_ids)
        self._values: dict[XId, object] = {}
        self._foreign: dict[XId, object] = {}

    def set_value(self, part_id: XId, value: object) -> None:
        self._values[part_id] = value

    def get_data(self, part_id: XId) -> object:
        return self._values.get(part_id)

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        self._foreign[target_id] = data

    @property
    def foreign(self) -> dict[XId, object]:
        return dict(self._foreign)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_component_stores_id() -> None:
    c = _CountingComponent(XId("foo"))
    assert c.id == XId("foo")


def test_component_source_and_target_ids() -> None:
    src = XId("src")
    tgt = XId("tgt")
    c = _ValueComponent(XId("c"), {src}, {tgt})
    assert c.source_ids == frozenset({src})
    assert c.target_ids == frozenset({tgt})


def test_component_empty_borders_on_creation() -> None:
    c = _CountingComponent(_CID)
    assert c._borders == set()


# ---------------------------------------------------------------------------
# Phase dispatch: hooks fire in correct order
# ---------------------------------------------------------------------------


def test_prepare_phase_fires_hooks_in_order() -> None:
    c = _CountingComponent(_CID)
    c.update(SimTime(0, Phase.PREPARE))
    assert c.log == ["prepare_before", "prepare", "prepare_after"]


def test_calculate_phase_fires_hooks_in_order() -> None:
    c = _CountingComponent(_CID)
    c.update(SimTime(0, Phase.CALCULATE))
    assert c.log == ["calculate_before", "calculate", "calculate_after"]


def test_update_phase_fires_hooks_in_order() -> None:
    c = _CountingComponent(_CID)
    c.update(SimTime(0, Phase.UPDATE))
    assert c.log == ["update_before", "do_update", "update_after"]


def test_clean_up_phase_fires_hooks_in_order() -> None:
    c = _CountingComponent(_CID)
    c.update(SimTime(0, Phase.CLEAN_UP))
    assert c.log == ["clean_up_before", "clean_up", "clean_up_after"]


def test_four_phases_called_for_full_tick() -> None:
    c = _CountingComponent(_CID)
    for phase in (Phase.PREPARE, Phase.CALCULATE, Phase.UPDATE, Phase.CLEAN_UP):
        c.update(SimTime(0, phase))
    # All 12 hooks should be in the log
    assert len(c.log) == 12


# ---------------------------------------------------------------------------
# Border management
# ---------------------------------------------------------------------------


def test_add_border_registers_border() -> None:
    c = _CountingComponent(_CID)
    b = Border()
    c.add_border(b)
    assert b in c._borders


def test_remove_border_deregisters_border() -> None:
    c = _CountingComponent(_CID)
    b = Border()
    c.add_border(b)
    c.remove_border(b)
    assert b not in c._borders


def test_remove_nonexistent_border_is_noop() -> None:
    c = _CountingComponent(_CID)
    b = Border()
    c.remove_border(b)  # should not raise


# ---------------------------------------------------------------------------
# retrieve_foreign_data via borders
# ---------------------------------------------------------------------------


_SRC_ID = XId("source")
_TGT_ID = XId("target")


def test_retrieve_foreign_data_delivers_to_add_foreign_data() -> None:
    src = _ValueComponent(XId("src"), {_SRC_ID}, set())
    src.set_value(_SRC_ID, 42)

    tgt = _ValueComponent(XId("tgt"), set(), {_TGT_ID})

    border = Border()
    src_addr = Address(src, _SRC_ID)
    tgt_addr = Address(tgt, _TGT_ID)
    border.associate(src_addr, tgt_addr)
    tgt.add_border(border)

    tgt.retrieve_foreign_data()

    assert tgt.foreign[_TGT_ID] == 42


def test_prepare_calls_retrieve_foreign_data() -> None:
    src = _ValueComponent(XId("src"), {_SRC_ID}, set())
    src.set_value(_SRC_ID, "hello")

    tgt = _ValueComponent(XId("tgt"), set(), {_TGT_ID})

    border = Border()
    border.associate(Address(src, _SRC_ID), Address(tgt, _TGT_ID))
    tgt.add_border(border)

    tgt.update(SimTime(0, Phase.PREPARE))

    assert tgt.foreign[_TGT_ID] == "hello"


def test_prepare_pulls_value_from_before_update() -> None:
    """The pull-on-request semantic: tgt reads src's state at prepare time."""
    src = _ValueComponent(XId("src"), {_SRC_ID}, set())
    src.set_value(_SRC_ID, 1)

    tgt = _ValueComponent(XId("tgt"), set(), {_TGT_ID})

    border = Border()
    border.associate(Address(src, _SRC_ID), Address(tgt, _TGT_ID))
    tgt.add_border(border)

    # src value is 1 before prepare
    tgt.update(SimTime(0, Phase.PREPARE))
    assert tgt.foreign[_TGT_ID] == 1

    # Changing src value AFTER prepare should not affect already-pulled data
    src.set_value(_SRC_ID, 99)
    assert tgt.foreign[_TGT_ID] == 1


# ---------------------------------------------------------------------------
# Equality and hash
# ---------------------------------------------------------------------------


def test_components_equal_by_id() -> None:
    a = _CountingComponent(XId("same"))
    b = _CountingComponent(XId("same"))
    assert a == b


def test_components_unequal_by_id() -> None:
    a = _CountingComponent(XId("a"))
    b = _CountingComponent(XId("b"))
    assert a != b


def test_component_hashable_and_usable_as_dict_key() -> None:
    c = _CountingComponent(XId("c"))
    d = {c: "value"}
    assert d[c] == "value"


def test_components_with_same_id_share_hash() -> None:
    a = _CountingComponent(XId("x"))
    b = _CountingComponent(XId("x"))
    assert hash(a) == hash(b)
