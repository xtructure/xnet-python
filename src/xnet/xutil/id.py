"""Identifier types and ID-based object registry for XNet.

Covers the Java id/ package: XId, XValId, XIdObject/AbstractXIdObject (→ IdObject),
XIdObjectManager/XIdObjectManagerImpl (→ IdObjectManager).

The Interface + Abstract + Impl hierarchy collapses to two concrete classes and one
base class. XML serialization hooks on AbstractXIdObject are not migrated.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True, order=True)
class XId:
    """Hierarchical identifier: a base string plus an ordered tuple of instance numbers.

    String format:
      Root (no instance numbers): "BASE"
      Child:                      "BASE:[0, 1, 2]"

    The format uses Python's list repr for the instance number portion, which matches
    Java's List.toString() — spaces after commas included.
    """

    base: str
    instance_nums: tuple[int, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.base:
            raise ValueError("base must not be empty")

    def __str__(self) -> str:
        if not self.instance_nums:
            return self.base
        return f"{self.base}:{list(self.instance_nums)}"

    def __repr__(self) -> str:
        if not self.instance_nums:
            return f"XId({self.base!r})"
        return f"XId({self.base!r}, {self.instance_nums!r})"

    # ------------------------------------------------------------------
    # Factory helpers
    # ------------------------------------------------------------------

    @classmethod
    def new(cls) -> XId:
        """Return a new XId with a unique UUID base and no instance numbers."""
        return cls(str(uuid.uuid4()))

    @classmethod
    def parse(cls, text: str) -> XId:
        """Parse an XId from its string representation.

        Accepts both "BASE" (root) and "BASE:[0, 1, 2]" (child).
        Spaces after commas are handled correctly.
        """
        if ":" not in text:
            return cls(text)
        base, rest = text.split(":", 1)
        inner = rest.strip()[1:-1]  # strip surrounding [ and ]
        if not inner.strip():
            return cls(base)
        nums = tuple(int(n.strip()) for n in inner.split(",") if n.strip())
        return cls(base, nums)

    # ------------------------------------------------------------------
    # Hierarchy navigation
    # ------------------------------------------------------------------

    def create_child(self, instance_num: int) -> XId:
        """Return a new XId that is a direct child of this one."""
        return XId(self.base, self.instance_nums + (instance_num,))

    def create_parent(self) -> XId | None:
        """Return the parent XId, or None if this is already a root."""
        if not self.instance_nums:
            return None
        return XId(self.base, self.instance_nums[:-1])

    def is_ancestor_of(self, other: XId) -> bool:
        """True if this XId is a strict ancestor of other (same base, proper prefix)."""
        if self.base != other.base:
            return False
        n = len(self.instance_nums)
        return n < len(other.instance_nums) and other.instance_nums[:n] == self.instance_nums

    def is_descendant_of(self, other: XId) -> bool:
        """True if this XId is a strict descendant of other."""
        return other.is_ancestor_of(self)


@dataclass(frozen=True)
class XValId[V]:
    """Typed attribute-key identifier.

    Unlike XId, XValId carries a value type and does not support instance numbers.
    It is used as a typed key in attribute maps (e.g. genome attribute constants).

    String format: "base:[TypeName]"

    Note: in Java this extended XId; in Python it is a separate class — the inheritance
    was a Java reuse convenience, not a meaningful IS-A relationship.
    """

    base: str
    value_type: type[V]

    def __post_init__(self) -> None:
        if not self.base:
            raise ValueError("base must not be empty")

    def __str__(self) -> str:
        return f"{self.base}:[{self.value_type.__name__}]"

    def __repr__(self) -> str:
        return f"XValId({self.base!r}, {self.value_type.__name__})"


class IdObject:
    """Base class for objects that are identified by an XId.

    Collapses the Java XIdObject interface + AbstractXIdObject abstract class into a
    single concrete base. Equality and ordering are by id only.
    """

    def __init__(self, id: XId) -> None:
        self.id = id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, IdObject):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, IdObject):
            return NotImplemented
        return self.id < other.id

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id!r})"


class IdObjectManager[V: IdObject]:
    """Registry mapping XIds to IdObject instances.

    Collapses the Java XIdObjectManager interface + XIdObjectManagerImpl into a single
    class. Backed by a plain dict; supports ancestor/descendant queries using XId
    hierarchy methods.
    """

    def __init__(self) -> None:
        self._objects: dict[XId, V] = {}

    def register(self, obj: V) -> None:
        """Register obj. Raises ValueError if its id is already registered."""
        if obj.id in self._objects:
            raise ValueError(f"manager already contains {obj.id}")
        self._objects[obj.id] = obj

    def unregister(self, obj: V) -> None:
        """Remove obj from the registry (no-op if not present)."""
        self._objects.pop(obj.id, None)

    def unregister_by_id(self, id: XId) -> None:
        """Remove the object with the given id (no-op if not present)."""
        self._objects.pop(id, None)

    def get(self, id: XId) -> V | None:
        """Return the object registered with id, or None."""
        return self._objects.get(id)

    def ids(self) -> set[XId]:
        """Return the set of all registered ids."""
        return set(self._objects)

    def get_ancestors(self, descendant_id: XId) -> set[V]:
        """Return all registered objects whose id is an ancestor of descendant_id."""
        return {obj for id_, obj in self._objects.items() if descendant_id.is_descendant_of(id_)}

    def get_descendants(self, ancestor_id: XId) -> set[V]:
        """Return all registered objects whose id is a descendant of ancestor_id."""
        return {obj for id_, obj in self._objects.items() if ancestor_id.is_ancestor_of(id_)}

    def clear(self) -> None:
        """Remove all registered objects."""
        self._objects.clear()

    def __len__(self) -> int:
        return len(self._objects)

    def __contains__(self, id: object) -> bool:
        return id in self._objects
