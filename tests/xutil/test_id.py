"""Tests for xnet.xutil.id: XId, XValId, IdObject, IdObjectManager."""

import pytest

from xnet.xutil.id import IdObject, IdObjectManager, XId, XValId


# ---------------------------------------------------------------------------
# XId — construction and validation
# ---------------------------------------------------------------------------


def test_xid_empty_base_raises() -> None:
    with pytest.raises(ValueError):
        XId("")


def test_xid_root_has_no_instance_nums() -> None:
    xid = XId("BASE")
    assert xid.base == "BASE"
    assert xid.instance_nums == ()


def test_xid_child_stores_instance_nums() -> None:
    xid = XId("BASE", (0, 1, 2))
    assert xid.instance_nums == (0, 1, 2)


def test_xid_default_instance_nums_is_empty_tuple() -> None:
    assert XId("A").instance_nums == ()


# ---------------------------------------------------------------------------
# XId — string format (the observable serialisation format)
# ---------------------------------------------------------------------------


def test_xid_str_root() -> None:
    assert str(XId("EXAMPLE")) == "EXAMPLE"


def test_xid_str_child_single() -> None:
    assert str(XId("EXAMPLE", (0,))) == "EXAMPLE:[0]"


def test_xid_str_child_multiple() -> None:
    # Java's List.toString() produces spaces after commas; list() in Python matches.
    assert str(XId("EXAMPLE", (0, 1, 2))) == "EXAMPLE:[0, 1, 2]"


# ---------------------------------------------------------------------------
# XId — parse (round-trip)
# ---------------------------------------------------------------------------


def test_xid_parse_root() -> None:
    assert XId.parse("EXAMPLE") == XId("EXAMPLE")


def test_xid_parse_child() -> None:
    assert XId.parse("EXAMPLE:[0, 1, 2]") == XId("EXAMPLE", (0, 1, 2))


def test_xid_parse_child_no_spaces() -> None:
    # Parser should handle commas without trailing spaces too.
    assert XId.parse("EXAMPLE:[0,1,2]") == XId("EXAMPLE", (0, 1, 2))


def test_xid_parse_child_single() -> None:
    assert XId.parse("EXAMPLE:[7]") == XId("EXAMPLE", (7,))


@pytest.mark.parametrize(
    "xid",
    [
        XId("ROOT"),
        XId("GENOME", (0,)),
        XId("GENOME", (0, 1)),
        XId("GENOME", (0, 1, 99)),
    ],
)
def test_xid_str_parse_roundtrip(xid: XId) -> None:
    assert XId.parse(str(xid)) == xid


# ---------------------------------------------------------------------------
# XId — hierarchy navigation
# ---------------------------------------------------------------------------


def test_xid_create_child() -> None:
    parent = XId("A")
    child = parent.create_child(3)
    assert child == XId("A", (3,))


def test_xid_create_child_appends() -> None:
    xid = XId("A", (0, 1))
    assert xid.create_child(5) == XId("A", (0, 1, 5))


def test_xid_create_parent_from_child() -> None:
    xid = XId("A", (0, 1))
    assert xid.create_parent() == XId("A", (0,))


def test_xid_create_parent_from_depth_one() -> None:
    xid = XId("A", (0,))
    assert xid.create_parent() == XId("A")


def test_xid_create_parent_from_root_is_none() -> None:
    assert XId("A").create_parent() is None


def test_xid_is_ancestor_of_direct_child() -> None:
    parent = XId("A")
    child = XId("A", (0,))
    assert parent.is_ancestor_of(child)


def test_xid_is_ancestor_of_deep_descendant() -> None:
    ancestor = XId("A", (0,))
    descendant = XId("A", (0, 1, 2))
    assert ancestor.is_ancestor_of(descendant)


def test_xid_is_not_ancestor_different_base() -> None:
    assert not XId("A").is_ancestor_of(XId("B", (0,)))


def test_xid_is_not_ancestor_of_self() -> None:
    xid = XId("A", (0,))
    assert not xid.is_ancestor_of(xid)


def test_xid_is_not_ancestor_of_sibling() -> None:
    assert not XId("A", (0,)).is_ancestor_of(XId("A", (1,)))


def test_xid_is_descendant_of() -> None:
    assert XId("A", (0, 1)).is_descendant_of(XId("A", (0,)))
    assert XId("A", (0, 1)).is_descendant_of(XId("A"))


def test_xid_is_not_descendant_of_self() -> None:
    xid = XId("A", (0,))
    assert not xid.is_descendant_of(xid)


# ---------------------------------------------------------------------------
# XId — equality, hash, ordering
# ---------------------------------------------------------------------------


def test_xid_equality() -> None:
    assert XId("A", (0, 1)) == XId("A", (0, 1))


def test_xid_inequality_different_base() -> None:
    assert XId("A") != XId("B")


def test_xid_inequality_different_nums() -> None:
    assert XId("A", (0,)) != XId("A", (1,))


def test_xid_hash_equal_objects() -> None:
    assert hash(XId("A", (0, 1))) == hash(XId("A", (0, 1)))


def test_xid_usable_as_dict_key() -> None:
    d: dict[XId, str] = {XId("A"): "root", XId("A", (0,)): "child"}
    assert d[XId("A")] == "root"
    assert d[XId("A", (0,))] == "child"


def test_xid_ordering_by_base() -> None:
    assert XId("A") < XId("B")
    assert XId("B") > XId("A")


def test_xid_ordering_root_before_child() -> None:
    assert XId("A") < XId("A", (0,))


def test_xid_ordering_by_instance_nums() -> None:
    assert XId("A", (0,)) < XId("A", (1,))
    assert XId("A", (0, 0)) < XId("A", (0, 1))


def test_xid_new_produces_unique_ids() -> None:
    ids = {XId.new() for _ in range(20)}
    assert len(ids) == 20


# ---------------------------------------------------------------------------
# XValId
# ---------------------------------------------------------------------------


def test_xvalid_str() -> None:
    xvid: XValId[float] = XValId("fitness", float)
    assert str(xvid) == "fitness:[float]"


def test_xvalid_str_int_type() -> None:
    xvid: XValId[int] = XValId("count", int)
    assert str(xvid) == "count:[int]"


def test_xvalid_equality() -> None:
    assert XValId("fitness", float) == XValId("fitness", float)


def test_xvalid_inequality_different_type() -> None:
    assert XValId("x", float) != XValId("x", int)


def test_xvalid_inequality_different_base() -> None:
    assert XValId("a", float) != XValId("b", float)


def test_xvalid_hashable() -> None:
    d: dict[XValId[float], str] = {XValId("fitness", float): "fit"}
    assert d[XValId("fitness", float)] == "fit"


def test_xvalid_empty_base_raises() -> None:
    with pytest.raises(ValueError):
        XValId("", float)


# ---------------------------------------------------------------------------
# IdObject
# ---------------------------------------------------------------------------


class _Obj(IdObject):
    """Minimal concrete subclass for testing."""

    pass


def test_idobject_equality_same_id() -> None:
    a = _Obj(XId("A"))
    b = _Obj(XId("A"))
    assert a == b


def test_idobject_inequality_different_id() -> None:
    assert _Obj(XId("A")) != _Obj(XId("B"))


def test_idobject_hash_consistent_with_equality() -> None:
    a = _Obj(XId("A"))
    b = _Obj(XId("A"))
    assert hash(a) == hash(b)


def test_idobject_ordering() -> None:
    a = _Obj(XId("A"))
    b = _Obj(XId("B"))
    assert a < b


def test_idobject_usable_in_set() -> None:
    s = {_Obj(XId("A")), _Obj(XId("A")), _Obj(XId("B"))}
    assert len(s) == 2


# ---------------------------------------------------------------------------
# IdObjectManager
# ---------------------------------------------------------------------------


def test_manager_register_and_get() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    obj = _Obj(XId("A"))
    mgr.register(obj)
    assert mgr.get(XId("A")) is obj


def test_manager_get_missing_returns_none() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    assert mgr.get(XId("Z")) is None


def test_manager_duplicate_register_raises() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    obj = _Obj(XId("A"))
    mgr.register(obj)
    with pytest.raises(ValueError):
        mgr.register(_Obj(XId("A")))


def test_manager_unregister_by_object() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    obj = _Obj(XId("A"))
    mgr.register(obj)
    mgr.unregister(obj)
    assert mgr.get(XId("A")) is None


def test_manager_unregister_by_id() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    obj = _Obj(XId("A"))
    mgr.register(obj)
    mgr.unregister_by_id(XId("A"))
    assert mgr.get(XId("A")) is None


def test_manager_unregister_missing_is_noop() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    mgr.unregister_by_id(XId("MISSING"))  # should not raise


def test_manager_ids() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    mgr.register(_Obj(XId("A")))
    mgr.register(_Obj(XId("B")))
    assert mgr.ids() == {XId("A"), XId("B")}


def test_manager_len() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    mgr.register(_Obj(XId("A")))
    mgr.register(_Obj(XId("B")))
    assert len(mgr) == 2


def test_manager_contains() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    mgr.register(_Obj(XId("A")))
    assert XId("A") in mgr
    assert XId("Z") not in mgr


def test_manager_clear() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    mgr.register(_Obj(XId("A")))
    mgr.clear()
    assert len(mgr) == 0


def test_manager_get_ancestors() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    root = _Obj(XId("X"))
    depth1 = _Obj(XId("X", (0,)))
    depth2 = _Obj(XId("X", (0, 1)))
    mgr.register(root)
    mgr.register(depth1)
    mgr.register(depth2)
    # ancestors of depth2 are root and depth1
    ancestors = mgr.get_ancestors(XId("X", (0, 1)))
    assert root in ancestors
    assert depth1 in ancestors
    assert depth2 not in ancestors


def test_manager_get_descendants() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    root = _Obj(XId("X"))
    child_a = _Obj(XId("X", (0,)))
    child_b = _Obj(XId("X", (1,)))
    grandchild = _Obj(XId("X", (0, 0)))
    mgr.register(root)
    mgr.register(child_a)
    mgr.register(child_b)
    mgr.register(grandchild)
    descendants = mgr.get_descendants(XId("X"))
    assert child_a in descendants
    assert child_b in descendants
    assert grandchild in descendants
    assert root not in descendants


def test_manager_ancestors_different_base_excluded() -> None:
    mgr: IdObjectManager[_Obj] = IdObjectManager()
    mgr.register(_Obj(XId("A")))
    mgr.register(_Obj(XId("B", (0,))))
    # "A" is not an ancestor of "B:[0]"
    assert len(mgr.get_ancestors(XId("B", (0,)))) == 0
