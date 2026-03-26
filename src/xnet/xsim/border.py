"""Address and Border for xsim."""

from __future__ import annotations

from typing import Callable, TYPE_CHECKING

from xnet.xutil.id import XId

if TYPE_CHECKING:
    from xnet.xsim.component import Component

Transform = Callable[[object], object]


class Address:
    """A (component, part_id) pair identifying a data source or target.

    ``None`` in :meth:`matches` acts as a wildcard (matches any value).
    """

    def __init__(self, component: Component, part_id: XId) -> None:
        self._component = component
        self._part_id = part_id

    @property
    def component(self) -> Component:
        return self._component

    @property
    def part_id(self) -> XId:
        return self._part_id

    def matches(self, component: Component | None, part_id: XId | None) -> bool:
        """Return True if the given component and/or part_id match this address.

        A ``None`` argument is a wildcard that matches any value.
        """
        if component is not None and component != self._component:
            return False
        if part_id is not None and part_id != self._part_id:
            return False
        return True

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Address):
            return NotImplemented
        return self.matches(other.component, other.part_id)

    def __hash__(self) -> int:
        return hash((self._component, self._part_id))

    def __repr__(self) -> str:
        return f"Address({self._component!r}, {self._part_id!r})"

    def __str__(self) -> str:
        return f"{self._component.id}.{self._part_id}"


class Border:
    """Connects source addresses to target addresses with optional transforms.

    Usage::

        border = Border()
        border.associate(source_addr, target_addr)
        # or with a transform:
        border.associate(source_addr, target_addr, transform=some_fn)

    Components are registered with the border so they know to pull data through
    it.  Use :meth:`add_component` (registers by id string) or
    :meth:`name_component` (registers under a custom name) to wire up
    components and call :meth:`associate` to define data flows.
    """

    def __init__(self) -> None:
        # target_address → [(transform | None, source_address), ...]
        self._target_to_sources: dict[Address, list[tuple[Transform | None, Address]]] = {}
        # name → component (for named-component association support)
        self._named_components: dict[str, Component] = {}

    # ------------------------------------------------------------------
    # Component registration
    # ------------------------------------------------------------------

    def add_component(self, component: Component) -> None:
        """Register *component* under its id string and attach this border to it."""
        name = str(component.id)
        self._named_components[name] = component
        component.add_border(self)

    def name_component(self, name: str, component: Component) -> None:
        """Register *component* under *name* and attach this border to it."""
        self._named_components[name] = component
        component.add_border(self)

    def get_component(self, name: str) -> Component | None:
        """Return the component registered under *name*, or None."""
        return self._named_components.get(name)

    # ------------------------------------------------------------------
    # Association
    # ------------------------------------------------------------------

    def associate(
        self,
        source: Address,
        target: Address,
        transform: Transform | None = None,
    ) -> Border:
        """Associate *source* with *target*, optionally via *transform*.

        Multiple sources may be associated with a single target; they are
        delivered in registration order.
        """
        if target not in self._target_to_sources:
            self._target_to_sources[target] = []
        self._target_to_sources[target].append((transform, source))
        return self

    # ------------------------------------------------------------------
    # Data retrieval (pull-on-request)
    # ------------------------------------------------------------------

    def get_data(self, target_component: Component) -> dict[XId, dict[Address, object]]:
        """Return all data destined for *target_component*.

        Returns ``{target_part_id: {source_address: transformed_data}}`` for
        every target address that belongs to *target_component*.  The source
        component's :meth:`~Component.get_data` is called at the moment this
        method is invoked, preserving the pull-on-request semantics: the target
        component reads its neighbours' state from *before* the current tick's
        update.
        """
        result: dict[XId, dict[Address, object]] = {}
        for target_addr, source_pairs in self._target_to_sources.items():
            if target_addr.matches(target_component, None):
                target_data: dict[Address, object] = {}
                for transform, source_addr in source_pairs:
                    raw = source_addr.component.get_data(source_addr.part_id)
                    value = transform(raw) if transform is not None else raw
                    target_data[source_addr] = value
                result[target_addr.part_id] = target_data
        return result
