"""Population: a collection of Genome objects with aggregate statistics.

Collapses Java's Population interface + AbstractPopulation + PopulationImpl.
Statistics are tracked for fitness, complexity, eval_count, and age.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from xnet.xevolution.genome import Genome
from xnet.xutil.id import XId

POPULATION_BASE_ID = XId("Population")

# Numeric genome attributes tracked by refresh_stats()
_NUMERIC_ATTRS: tuple[str, ...] = ("fitness", "complexity", "eval_count", "age")


class Population:
    """A collection of Genome objects managed as a single evolving generation.

    Call refresh_stats() after any batch of fitness updates to recompute
    aggregate statistics. Call increment_age() at the end of each epoch.
    """

    def __init__(self, id_number: int = 0) -> None:
        self._id: XId = POPULATION_BASE_ID.create_child(id_number)
        self._genomes: dict[XId, Genome] = {}
        self._age: int = 0
        self._age_last_improved: int = 0
        self._genome_id_num: int = 0
        self._average: dict[str, float] = {}
        self._highest: dict[str, Genome] = {}
        self._lowest: dict[str, Genome] = {}
        self._highest_ever: dict[str, Genome] = {}
        self._lowest_ever: dict[str, Genome] = {}

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    @property
    def id(self) -> XId:
        return self._id

    # ------------------------------------------------------------------
    # Age tracking
    # ------------------------------------------------------------------

    @property
    def age(self) -> int:
        return self._age

    @property
    def age_last_improved(self) -> int:
        """Population age when the all-time best fitness was last updated."""
        return self._age_last_improved

    @property
    def genome_id_num(self) -> int:
        """Next available genome instance number."""
        return self._genome_id_num

    # ------------------------------------------------------------------
    # Collection mutators
    # ------------------------------------------------------------------

    def add(self, genome: Genome) -> bool:
        """Add genome; returns True if it was not already present."""
        changed = genome.id not in self._genomes
        self._genomes[genome.id] = genome
        if genome.id.instance_nums:
            self._genome_id_num = max(self._genome_id_num, genome.id.instance_nums[-1] + 1)
        return changed

    def add_all(self, genomes: Iterable[Genome]) -> bool:
        changed = False
        for g in genomes:
            changed |= self.add(g)
        return changed

    def remove(self, genome: Genome) -> bool:
        if genome.id in self._genomes:
            del self._genomes[genome.id]
            return True
        return False

    def remove_by_id(self, gid: XId) -> bool:
        if gid in self._genomes:
            del self._genomes[gid]
            return True
        return False

    def remove_dead_genomes(self) -> None:
        dead = [gid for gid, g in self._genomes.items() if g.is_marked_for_death()]
        for gid in dead:
            del self._genomes[gid]

    # ------------------------------------------------------------------
    # Collection queries
    # ------------------------------------------------------------------

    def get(self, gid: XId) -> Genome | None:
        return self._genomes.get(gid)

    def ids(self) -> set[XId]:
        return set(self._genomes)

    def is_empty(self) -> bool:
        return len(self._genomes) == 0

    def __iter__(self) -> Iterator[Genome]:
        return iter(list(self._genomes.values()))

    def __len__(self) -> int:
        return len(self._genomes)

    def __contains__(self, item: object) -> bool:
        if isinstance(item, Genome):
            return item.id in self._genomes
        return False

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def refresh_stats(self) -> None:
        """Recompute aggregate statistics from current genome attributes.

        Computes per-attribute averages, and highest/lowest genome for each
        attribute. Tracks all-time best/worst genomes; updates age_last_improved
        whenever the all-time best fitness is surpassed.
        """
        genomes = list(self._genomes.values())
        if not genomes:
            return

        self._average.clear()
        for attr in _NUMERIC_ATTRS:
            total: float = sum(float(getattr(g, attr)) for g in genomes)
            self._average[attr] = total / len(genomes)

        self._highest.clear()
        self._lowest.clear()
        for attr in self._average:
            _attr = attr
            sorted_gs = sorted(genomes, key=lambda g: float(getattr(g, _attr)), reverse=True)
            highest = sorted_gs[0]
            lowest = sorted_gs[-1]
            self._highest[attr] = highest
            self._lowest[attr] = lowest

            prev_ever_high = self._highest_ever.get(attr)
            if prev_ever_high is None or float(getattr(highest, attr)) > float(
                getattr(prev_ever_high, attr)
            ):
                self._highest_ever[attr] = highest
                if attr == "fitness":
                    self._age_last_improved = self._age

            prev_ever_low = self._lowest_ever.get(attr)
            if prev_ever_low is None or float(getattr(lowest, attr)) < float(
                getattr(prev_ever_low, attr)
            ):
                self._lowest_ever[attr] = lowest

    def get_average(self, attr: str) -> float | None:
        return self._average.get(attr)

    def get_highest(self, attr: str) -> Genome | None:
        return self._highest.get(attr)

    def get_lowest(self, attr: str) -> Genome | None:
        return self._lowest.get(attr)

    def get_highest_ever(self, attr: str) -> Genome | None:
        return self._highest_ever.get(attr)

    def get_lowest_ever(self, attr: str) -> Genome | None:
        return self._lowest_ever.get(attr)

    # ------------------------------------------------------------------
    # Aging
    # ------------------------------------------------------------------

    def increment_age(self) -> None:
        """Increment population age and all genome ages by one."""
        self._age += 1
        for genome in self._genomes.values():
            genome.increment_age()

    # ------------------------------------------------------------------
    # Representation
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        avg = self._average.get("fitness")
        return (
            f"Population(id={self._id!r}, size={len(self)}, age={self._age}, avg_fitness={avg!r})"
        )
