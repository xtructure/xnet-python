"""Configuration primitives for XNet.

Covers the Range type from the Java xutil package. The broader XField/XParameter/
XConfiguration machinery is not migrated — downstream modules use plain @dataclass
config objects instead (see migration_plan_core.md §4.1 and §5, Phase 1).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Range[T]:
    """Inclusive range with optional open ends.

    None for minimum or maximum means that end is unbounded (open).
    The string format matches Java's Range.toString():
      - Point range (min == max): "value"
      - Bounded:                  "[min .. max]"
      - Open end:                 "*" in place of the bound
    """

    minimum: T | None = None
    maximum: T | None = None

    def __post_init__(self) -> None:
        if self.minimum is not None and self.maximum is not None:
            if self.minimum > self.maximum:  # type: ignore[operator]
                raise ValueError(f"minimum {self.minimum!r} must be <= maximum {self.maximum!r}")

    # ------------------------------------------------------------------
    # Convenience constructors
    # ------------------------------------------------------------------

    @classmethod
    def open(cls) -> Range[T]:
        """Return an unbounded range (no minimum or maximum)."""
        return cls()

    @classmethod
    def point(cls, value: T) -> Range[T]:
        """Return a single-point range [value, value]."""
        return cls(value, value)

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def contains(self, value: T | None) -> bool:
        """True if value is non-None and falls within [minimum, maximum]."""
        if value is None:
            return False
        if self.minimum is not None and value < self.minimum:  # type: ignore[operator]
            return False
        if self.maximum is not None and value > self.maximum:  # type: ignore[operator]
            return False
        return True

    def vet(self, value: T | None) -> T | None:
        """Clamp value to this range.

        - None  → returns minimum (may itself be None for open range)
        - Below minimum → returns minimum
        - Above maximum → returns maximum
        - Within range  → returns value unchanged
        """
        if value is None:
            return self.minimum
        if self.contains(value):
            return value
        if self.minimum is not None and value < self.minimum:  # type: ignore[operator]
            return self.minimum
        return self.maximum

    # ------------------------------------------------------------------
    # String representation
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        min_s = "*" if self.minimum is None else str(self.minimum)
        max_s = "*" if self.maximum is None else str(self.maximum)
        if self.minimum is not None and self.minimum == self.maximum:
            return min_s
        return f"[{min_s} .. {max_s}]"
