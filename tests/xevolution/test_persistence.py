"""Tests for xnet.xevolution.persistence: JSON population I/O."""

import os
import json
import pytest

from xnet.xevolution.genome import Genome, GENOME_BASE_ID
from xnet.xevolution.persistence import load_population, write_population
from xnet.xevolution.population import Population
from xnet.xutil.id import XId


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _factory(id_number: int, data: object) -> Genome:
    return Genome(id_number, data)


def _populated(n: int = 3) -> Population:
    p = Population(0)
    for i in range(n):
        g = Genome(i, f"data{i}")
        g.fitness = float(i + 1)
        g.complexity = float(i) * 0.1
        p.add(g)
    p.refresh_stats()
    return p


# ---------------------------------------------------------------------------
# write_population
# ---------------------------------------------------------------------------


def test_write_creates_json_file(tmp_path) -> None:
    p = _populated()
    write_population(p, str(tmp_path))
    expected = tmp_path / f"Population{p.age}.json"
    assert expected.exists()


def test_write_file_is_valid_json(tmp_path) -> None:
    p = _populated()
    write_population(p, str(tmp_path))
    path = tmp_path / f"Population{p.age}.json"
    with open(path) as f:
        data = json.load(f)
    assert "genomes" in data


def test_write_includes_all_genomes(tmp_path) -> None:
    p = _populated(4)
    write_population(p, str(tmp_path))
    path = tmp_path / f"Population{p.age}.json"
    with open(path) as f:
        data = json.load(f)
    assert len(data["genomes"]) == 4


def test_write_creates_output_dir_if_missing(tmp_path) -> None:
    subdir = str(tmp_path / "nested" / "dir")
    p = _populated(2)
    write_population(p, subdir)
    assert os.path.isdir(subdir)


# ---------------------------------------------------------------------------
# load_population
# ---------------------------------------------------------------------------


def test_load_restores_genome_count(tmp_path) -> None:
    p = _populated(3)
    write_population(p, str(tmp_path))
    path = str(tmp_path / f"Population{p.age}.json")
    loaded = load_population(path, _factory)
    assert len(loaded) == 3


def test_load_restores_genome_data(tmp_path) -> None:
    p = Population(0)
    g = Genome(0, "mydata")
    g.fitness = 5.0
    p.add(g)
    write_population(p, str(tmp_path))
    path = str(tmp_path / "Population0.json")
    loaded = load_population(path, _factory)
    restored = loaded.get(GENOME_BASE_ID.create_child(0))
    assert restored is not None
    assert restored.data == "mydata"


def test_load_restores_fitness(tmp_path) -> None:
    p = Population(0)
    g = Genome(0, "d")
    g.fitness = 3.14
    p.add(g)
    write_population(p, str(tmp_path))
    loaded = load_population(str(tmp_path / "Population0.json"), _factory)
    restored = loaded.get(g.id)
    assert restored is not None
    assert restored.fitness == pytest.approx(3.14)


def test_load_restores_age(tmp_path) -> None:
    p = _populated(2)
    p.increment_age()
    p.increment_age()
    write_population(p, str(tmp_path))
    path = str(tmp_path / f"Population{p.age}.json")
    loaded = load_population(path, _factory)
    assert loaded.age == 2


def test_load_restores_genome_age(tmp_path) -> None:
    p = Population(0)
    g = Genome(0, "d")
    for _ in range(3):
        g.increment_age()
    p.add(g)
    write_population(p, str(tmp_path))
    loaded = load_population(str(tmp_path / "Population0.json"), _factory)
    restored = loaded.get(g.id)
    assert restored is not None
    assert restored.age == 3


def test_load_restores_parent_ids(tmp_path) -> None:
    p = Population(0)
    g = Genome(1, "child")
    g.parent1_id = GENOME_BASE_ID.create_child(0)
    p.add(g)
    write_population(p, str(tmp_path))
    loaded = load_population(str(tmp_path / "Population0.json"), _factory)
    restored = loaded.get(g.id)
    assert restored is not None
    assert restored.parent1_id == GENOME_BASE_ID.create_child(0)


def test_load_restores_death_mark(tmp_path) -> None:
    p = Population(0)
    g = Genome(0, "d")
    g.mark_for_death()
    p.add(g)
    write_population(p, str(tmp_path))
    loaded = load_population(str(tmp_path / "Population0.json"), _factory)
    restored = loaded.get(g.id)
    assert restored is not None
    assert restored.is_marked_for_death()


# ---------------------------------------------------------------------------
# Round-trip: write then load is lossless
# ---------------------------------------------------------------------------


def test_round_trip_preserves_all_attributes(tmp_path) -> None:
    p = Population(0)
    g = Genome(0, "roundtrip")
    g.fitness = 9.9
    g.complexity = 1.5
    g._eval_count = 7  # type: ignore[attr-defined]
    g._age = 4  # type: ignore[attr-defined]
    g.parent1_id = GENOME_BASE_ID.create_child(99)
    g.applied_op = "CopyMutateOperator"
    p.add(g)
    p._age = 5  # type: ignore[attr-defined]
    p._age_last_improved = 3  # type: ignore[attr-defined]

    write_population(p, str(tmp_path))
    loaded = load_population(str(tmp_path / "Population5.json"), _factory)

    assert loaded.age == 5
    assert loaded.age_last_improved == 3
    restored = loaded.get(g.id)
    assert restored is not None
    assert restored.fitness == pytest.approx(9.9)
    assert restored.complexity == pytest.approx(1.5)
    assert restored.eval_count == 7
    assert restored.age == 4
    assert restored.parent1_id == GENOME_BASE_ID.create_child(99)
    assert restored.applied_op == "CopyMutateOperator"
