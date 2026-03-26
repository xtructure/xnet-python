"""Arith demo: evolve arithmetic expressions to hit a target integer."""

from xnet.demos.arith.decoder import (
    EXPRESSION_LENGTH,
    NUMBER_BIT_LENGTH,
    OP_BIT_LENGTH,
    Op,
    decode,
    to_number,
    to_op,
    translate,
)
from xnet.demos.arith.experiment import (
    ArithDecoder,
    ArithEvolutionStrategy,
    make_arith_strategy,
    make_genome_factory,
    make_population,
    run_arith,
)
from xnet.demos.arith.operators import ArithCrossoverOperator, ArithMutateOperator

__all__ = [
    "EXPRESSION_LENGTH",
    "NUMBER_BIT_LENGTH",
    "OP_BIT_LENGTH",
    "Op",
    "decode",
    "to_number",
    "to_op",
    "translate",
    "ArithDecoder",
    "ArithEvolutionStrategy",
    "make_arith_strategy",
    "make_genome_factory",
    "make_population",
    "run_arith",
    "ArithCrossoverOperator",
    "ArithMutateOperator",
]
