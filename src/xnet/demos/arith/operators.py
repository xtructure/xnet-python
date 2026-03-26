"""Mutation and crossover operators for the arith demo."""

from __future__ import annotations

from xnet.xevolution.genome import Genome
from xnet.xevolution.operator import CrossoverOperator, MutateOperator
from xnet.xevolution.operator import GenomeFactory
from xnet.xutil import random_utils as ru

from xnet.demos.arith.decoder import EXPRESSION_LENGTH


class ArithMutateOperator(MutateOperator):
    """Per-bit-flip mutation: each bit is independently flipped with probability
    *mutate_rate*.  Default rate matches the Java demo (0.01)."""

    def __init__(self, genome_factory: GenomeFactory, mutate_rate: float = 0.01) -> None:
        self._factory = genome_factory
        self._rate = mutate_rate

    def mutate(self, id_number: int, genome: Genome) -> Genome:
        bits = list(str(genome.data))
        for i in range(len(bits)):
            if ru.event_occurs(self._rate):
                bits[i] = "0" if bits[i] == "1" else "1"
        return self._factory(id_number, "".join(bits))


class ArithCrossoverOperator(CrossoverOperator):
    """Single-point crossover: picks a random split point in [0, EXPRESSION_LENGTH)
    then combines the two parent chromosomes.  50 % chance of which half comes first."""

    def __init__(self, genome_factory: GenomeFactory) -> None:
        self._factory = genome_factory

    def crossover(self, id_number: int, genome1: Genome, genome2: Genome) -> Genome:
        c1 = str(genome1.data)
        c2 = str(genome2.data)
        point = ru.next_int(EXPRESSION_LENGTH)
        if ru.next_boolean():
            child_data = c1[:point] + c2[point:]
        else:
            child_data = c2[:point] + c1[point:]
        return self._factory(id_number, child_data)
