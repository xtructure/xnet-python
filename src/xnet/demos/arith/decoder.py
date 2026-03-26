"""Arithmetic expression genome decoder for the arith demo.

A genome's data is a 58-bit binary string encoding:
  4 bits  — leading number (0-15)
  9 × (2 bits op + 4 bits number) — nine operator/operand pairs

Evaluation is left-to-right integer arithmetic.  Division by zero
yields None; all other results are plain Python ints.
"""

from __future__ import annotations

from enum import Enum

from xnet.xevolution.genome import Genome

NUMBER_BIT_LENGTH: int = 4
OP_BIT_LENGTH: int = 2
EXPRESSION_LENGTH: int = 58  # 4 + 9*(2+4)


class Op(Enum):
    """Arithmetic operation encoded in 2 bits (index order matters)."""

    PLUS = "+"
    MINUS = "-"
    TIMES = "*"
    DIVIDE = "/"

    def apply(self, x: int, y: int) -> int | None:
        """Apply this operation to x and y.

        Returns None on division by zero (matches Java's Integer.MIN_VALUE sentinel).
        Division truncates toward zero (Java integer semantics).
        """
        if self is Op.PLUS:
            return x + y
        if self is Op.MINUS:
            return x - y
        if self is Op.TIMES:
            return x * y
        # DIVIDE
        if y == 0:
            return None
        return int(x / y)  # truncate toward zero, not floor


def to_number(gene: str) -> int:
    """Parse a binary string to an integer (0-15 for a 4-bit gene)."""
    return int(gene, 2)


def to_op(gene: str) -> Op:
    """Parse a 2-bit binary string to an Op (index 0-3 maps to PLUS-DIVIDE)."""
    return list(Op)[int(gene, 2)]


def decode(genome: Genome) -> int | None:
    """Decode and evaluate the genome's binary-string expression.

    Returns the integer result, or None on division by zero.
    """
    chromosome: str = str(genome.data)
    result = to_number(chromosome[:NUMBER_BIT_LENGTH])
    offset = NUMBER_BIT_LENGTH
    for _ in range(9):
        op = to_op(chromosome[offset : offset + OP_BIT_LENGTH])
        offset += OP_BIT_LENGTH
        num = to_number(chromosome[offset : offset + NUMBER_BIT_LENGTH])
        offset += NUMBER_BIT_LENGTH
        maybe = op.apply(result, num)
        if maybe is None:
            return None
        result = maybe
    return result


def translate(chromosome: str) -> str:
    """Convert a binary chromosome to a human-readable expression string."""
    parts: list[str] = [str(to_number(chromosome[:NUMBER_BIT_LENGTH]))]
    offset = NUMBER_BIT_LENGTH
    for _ in range(9):
        op = to_op(chromosome[offset : offset + OP_BIT_LENGTH])
        offset += OP_BIT_LENGTH
        num = to_number(chromosome[offset : offset + NUMBER_BIT_LENGTH])
        offset += NUMBER_BIT_LENGTH
        parts.append(op.value)
        parts.append(str(num))
    return " ".join(parts)
