"""JSON persistence for Population objects.

Replaces Java's XML-based population serialization with JSON files.
File naming convention: Population{age}.json  (matches Java's Population{age}.xml).
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable

from xnet.xevolution.genome import Genome
from xnet.xevolution.population import Population
from xnet.xutil.id import XId


def write_population(population: Population, output_dir: str) -> None:
    """Write population to Population{age}.json in output_dir.

    Uses an atomic write-to-temp-then-rename strategy to avoid partial files.
    """
    filename = f"Population{population.age}.json"
    tmp_path = os.path.join(output_dir, filename + ".tmp")
    final_path = os.path.join(output_dir, filename)
    os.makedirs(output_dir, exist_ok=True)
    try:
        data = _population_to_dict(population)
        with open(tmp_path, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp_path, final_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def load_population(
    path: str,
    genome_factory: Callable[[int, object], Genome],
) -> Population:
    """Load a Population from a JSON file previously written by write_population."""
    with open(path) as f:
        data = json.load(f)
    return _dict_to_population(data, genome_factory)


# ------------------------------------------------------------------
# Serialisation helpers
# ------------------------------------------------------------------


def _population_to_dict(population: Population) -> dict:  # type: ignore[type-arg]
    return {
        "id": str(population.id),
        "age": population.age,
        "age_last_improved": population.age_last_improved,
        "genome_id_num": population.genome_id_num,
        "genomes": [_genome_to_dict(g) for g in sorted(population)],
    }


def _genome_to_dict(genome: Genome) -> dict:  # type: ignore[type-arg]
    d: dict = {  # type: ignore[type-arg]
        "id": str(genome.id),
        "data": genome.data,
        "fitness": genome.fitness,
        "complexity": genome.complexity,
        "eval_count": genome.eval_count,
        "death_mark": genome.is_marked_for_death(),
        "age": genome.age,
    }
    if genome.parent1_id is not None:
        d["parent1_id"] = str(genome.parent1_id)
    if genome.parent2_id is not None:
        d["parent2_id"] = str(genome.parent2_id)
    if genome.applied_op is not None:
        d["applied_op"] = genome.applied_op
    return d


def _dict_to_population(
    data: dict,  # type: ignore[type-arg]
    genome_factory: Callable[[int, object], Genome],
) -> Population:
    pop_id = XId.parse(data["id"])
    instance_num = pop_id.instance_nums[0] if pop_id.instance_nums else 0
    population = Population(instance_num)
    population._age = data["age"]  # noqa: SLF001
    population._age_last_improved = data["age_last_improved"]  # noqa: SLF001
    population._genome_id_num = data["genome_id_num"]  # noqa: SLF001
    for gd in data["genomes"]:
        genome_id = XId.parse(gd["id"])
        id_number = genome_id.instance_nums[-1] if genome_id.instance_nums else 0
        genome = genome_factory(id_number, gd["data"])
        genome.fitness = gd["fitness"]
        genome.complexity = gd.get("complexity", 0.0)
        genome._eval_count = gd.get("eval_count", 0)  # noqa: SLF001
        genome._age = gd.get("age", 0)  # noqa: SLF001
        if gd.get("death_mark", False):
            genome.mark_for_death()
        if "parent1_id" in gd:
            genome.parent1_id = XId.parse(gd["parent1_id"])
        if "parent2_id" in gd:
            genome.parent2_id = XId.parse(gd["parent2_id"])
        if "applied_op" in gd:
            genome.applied_op = gd["applied_op"]
        population.add(genome)
    return population
