"""Tests for xnet.xsim.border: Address and Border."""

import pytest

from xnet.xsim.border import Address, Border
from xnet.xsim.clock import Phase, SimTime
from xnet.xsim.component import Component
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Minimal Component for testing
# ---------------------------------------------------------------------------


class _SimpleComponent(Component):
    def __init__(self, cid: XId, source_ids: set[XId] | None = None) -> None:
        super().__init__(cid, source_ids or set(), set())
        self._data: dict[XId, object] = {}

    def set_data(self, part_id: XId, value: object) -> None:
        self._data[part_id] = value

    def get_data(self, part_id: XId) -> object:
        return self._data.get(part_id)

    def add_foreign_data(
        self, target_id: XId, source_address: Address | None, data: object
    ) -> None:
        pass


_C1 = _SimpleComponent(XId("c1"), {XId("p1")})
_C2 = _SimpleComponent(XId("c2"))
_P1 = XId("p1")
_P2 = XId("p2")


# ---------------------------------------------------------------------------
# Address construction
# ---------------------------------------------------------------------------


def test_address_stores_component_and_part_id() -> None:
    addr = Address(_C1, _P1)
    assert addr.component is _C1
    assert addr.part_id == _P1


def test_address_str() -> None:
    addr = Address(_C1, _P1)
    assert str(addr) == f"{_C1.id}.{_P1}"


# ---------------------------------------------------------------------------
# Address.matches
# ---------------------------------------------------------------------------


def test_address_matches_exact_component_and_part_id() -> None:
    addr = Address(_C1, _P1)
    assert addr.matches(_C1, _P1)


def test_address_matches_wildcard_component() -> None:
    addr = Address(_C1, _P1)
    assert addr.matches(None, _P1)


def test_address_matches_wildcard_part_id() -> None:
    addr = Address(_C1, _P1)
    assert addr.matches(_C1, None)


def test_address_matches_both_wildcards() -> None:
    addr = Address(_C1, _P1)
    assert addr.matches(None, None)


def test_address_does_not_match_wrong_component() -> None:
    addr = Address(_C1, _P1)
    assert not addr.matches(_C2, _P1)


def test_address_does_not_match_wrong_part_id() -> None:
    addr = Address(_C1, _P1)
    assert not addr.matches(_C1, _P2)


# ---------------------------------------------------------------------------
# Address equality and hash
# ---------------------------------------------------------------------------


def test_address_equality() -> None:
    assert Address(_C1, _P1) == Address(_C1, _P1)


def test_address_inequality_component() -> None:
    assert Address(_C1, _P1) != Address(_C2, _P1)


def test_address_inequality_part_id() -> None:
    assert Address(_C1, _P1) != Address(_C1, _P2)


def test_address_hashable() -> None:
    a = Address(_C1, _P1)
    b = Address(_C1, _P1)
    s = {a, b}
    assert len(s) == 1


# ---------------------------------------------------------------------------
# Border associate and get_data
# ---------------------------------------------------------------------------


def _make_components() -> tuple[_SimpleComponent, _SimpleComponent, XId, XId]:
    src = _SimpleComponent(XId("src"), {XId("out")})
    tgt = _SimpleComponent(XId("tgt"), set())
    out_id = XId("out")
    in_id = XId("in")
    return src, tgt, out_id, in_id


def test_border_get_data_returns_source_value() -> None:
    src, tgt, out_id, in_id = _make_components()
    src.set_data(out_id, 7)

    border = Border()
    border.associate(Address(src, out_id), Address(tgt, in_id))

    data = border.get_data(tgt)
    assert data == {in_id: {Address(src, out_id): 7}}


def test_border_get_data_applies_transform() -> None:
    src, tgt, out_id, in_id = _make_components()
    src.set_data(out_id, 3)

    border = Border()
    border.associate(Address(src, out_id), Address(tgt, in_id), transform=lambda x: x * 2)  # type: ignore[arg-type]

    data = border.get_data(tgt)
    assert data[in_id][Address(src, out_id)] == 6


def test_border_get_data_no_transform_is_identity() -> None:
    src, tgt, out_id, in_id = _make_components()
    src.set_data(out_id, "raw")

    border = Border()
    border.associate(Address(src, out_id), Address(tgt, in_id))

    data = border.get_data(tgt)
    assert data[in_id][Address(src, out_id)] == "raw"


def test_border_get_data_empty_if_component_not_targeted() -> None:
    src, tgt, out_id, in_id = _make_components()
    src.set_data(out_id, 5)

    other = _SimpleComponent(XId("other"), set())

    border = Border()
    border.associate(Address(src, out_id), Address(tgt, in_id))

    # Asking for 'other' — no matching targets
    assert border.get_data(other) == {}


def test_border_multiple_sources_for_one_target() -> None:
    src1 = _SimpleComponent(XId("s1"), {XId("v")})
    src2 = _SimpleComponent(XId("s2"), {XId("v")})
    tgt = _SimpleComponent(XId("tgt"), set())
    v = XId("v")
    t = XId("t")
    src1.set_data(v, 10)
    src2.set_data(v, 20)

    border = Border()
    border.associate(Address(src1, v), Address(tgt, t))
    border.associate(Address(src2, v), Address(tgt, t))

    data = border.get_data(tgt)
    assert len(data[t]) == 2
    assert data[t][Address(src1, v)] == 10
    assert data[t][Address(src2, v)] == 20


def test_border_associate_returns_self_for_chaining() -> None:
    border = Border()
    src = _SimpleComponent(XId("s"), {XId("v")})
    tgt = _SimpleComponent(XId("t"), set())
    result = border.associate(Address(src, XId("v")), Address(tgt, XId("in")))
    assert result is border


# ---------------------------------------------------------------------------
# Border named-component management
# ---------------------------------------------------------------------------


def test_border_add_component_registers_by_id_string() -> None:
    comp = _SimpleComponent(XId("foo"))
    border = Border()
    border.add_component(comp)
    assert border.get_component("foo") is comp


def test_border_add_component_attaches_border_to_component() -> None:
    comp = _SimpleComponent(XId("bar"))
    border = Border()
    border.add_component(comp)
    assert border in comp._borders


def test_border_name_component_registers_under_custom_name() -> None:
    comp = _SimpleComponent(XId("baz"))
    border = Border()
    border.name_component("alias", comp)
    assert border.get_component("alias") is comp


def test_border_get_component_returns_none_for_unknown_name() -> None:
    border = Border()
    assert border.get_component("nope") is None
