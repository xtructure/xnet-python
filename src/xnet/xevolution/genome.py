"""Genome: an individual in an evolutionary population.

Collapses Java's Genome interface + AbstractGenome + GenomeImpl into a single
concrete class. The chromosome data type is untyped (object), mirroring
Java's generic D parameter.
"""

from __future__ import annotations

from xnet.xutil.id import XId

GENOME_BASE_ID = XId("Genome")


class Genome:
    """An individual in an evolutionary population.

    Attributes tracked:
      fitness      — primary selection criterion (float, default 0.0)
      complexity   — secondary metric (float, default 0.0)
      eval_count   — number of times this genome has been evaluated (int)
      death_mark   — True if this genome is scheduled for removal (bool)
      age          — number of generations this genome has survived (int)
      parent1_id   — XId of first parent, or None
      parent2_id   — XId of second parent (crossover only), or None
      applied_op   — name of the operator that produced this genome, or None
    """

    def __init__(self, id_number: int, data: object) -> None:
        if data is None:
            raise ValueError("data must not be None")
        self._id: XId = GENOME_BASE_ID.create_child(id_number)
        self._data: object = data
        self._fitness: float = 0.0
        self._complexity: float = 0.0
        self._eval_count: int = 0
        self._death_mark: bool = False
        self._age: int = 0
        self.parent1_id: XId | None = None
        self.parent2_id: XId | None = None
        self.applied_op: str | None = None

    @property
    def id(self) -> XId:
        return self._id

    @property
    def data(self) -> object:
        return self._data

    @property
    def fitness(self) -> float:
        return self._fitness

    @fitness.setter
    def fitness(self, value: float) -> None:
        self._fitness = value

    @property
    def complexity(self) -> float:
        return self._complexity

    @complexity.setter
    def complexity(self, value: float) -> None:
        self._complexity = value

    @property
    def eval_count(self) -> int:
        return self._eval_count

    @property
    def age(self) -> int:
        return self._age

    def increment_eval_count(self) -> None:
        self._eval_count += 1

    def mark_for_death(self) -> None:
        self._death_mark = True

    def is_marked_for_death(self) -> bool:
        return self._death_mark

    def increment_age(self) -> None:
        self._age += 1

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Genome):
            return NotImplemented
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(self._id)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Genome):
            return NotImplemented
        return self._id < other._id

    def __str__(self) -> str:
        return str(self._id)

    def __repr__(self) -> str:
        return f"Genome(id={self._id!r}, fitness={self._fitness!r})"
