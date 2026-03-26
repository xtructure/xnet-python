"""Tests for xnet.demos.arith.decoder."""

import pytest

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
from xnet.xevolution.genome import Genome


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------


def test_expression_length_is_58() -> None:
    assert EXPRESSION_LENGTH == 58


def test_expression_length_formula() -> None:
    assert EXPRESSION_LENGTH == NUMBER_BIT_LENGTH + 9 * (OP_BIT_LENGTH + NUMBER_BIT_LENGTH)


# ---------------------------------------------------------------------------
# to_number
# ---------------------------------------------------------------------------


def test_to_number_zero() -> None:
    assert to_number("0000") == 0


def test_to_number_one() -> None:
    assert to_number("0001") == 1


def test_to_number_max() -> None:
    assert to_number("1111") == 15


def test_to_number_mid() -> None:
    assert to_number("1000") == 8


# ---------------------------------------------------------------------------
# to_op
# ---------------------------------------------------------------------------


def test_to_op_index_0_is_plus() -> None:
    assert to_op("00") is Op.PLUS


def test_to_op_index_1_is_minus() -> None:
    assert to_op("01") is Op.MINUS


def test_to_op_index_2_is_times() -> None:
    assert to_op("10") is Op.TIMES


def test_to_op_index_3_is_divide() -> None:
    assert to_op("11") is Op.DIVIDE


# ---------------------------------------------------------------------------
# Op.apply
# ---------------------------------------------------------------------------


def test_op_plus() -> None:
    assert Op.PLUS.apply(3, 4) == 7


def test_op_minus() -> None:
    assert Op.MINUS.apply(10, 3) == 7


def test_op_times() -> None:
    assert Op.TIMES.apply(4, 4) == 16


def test_op_divide_exact() -> None:
    assert Op.DIVIDE.apply(8, 4) == 2


def test_op_divide_truncates_toward_zero_positive() -> None:
    # 7 / 2 = 3 (not 3.5, not floor 3)
    assert Op.DIVIDE.apply(7, 2) == 3


def test_op_divide_truncates_toward_zero_negative() -> None:
    # -7 / 2 = -3 (Java truncation, not Python floor -4)
    assert Op.DIVIDE.apply(-7, 2) == -3


def test_op_divide_by_zero_returns_none() -> None:
    assert Op.DIVIDE.apply(5, 0) is None


# ---------------------------------------------------------------------------
# decode
# ---------------------------------------------------------------------------

# Chromosome: 4-bit number then 9 x (2-bit op, 4-bit number)
# Build a known chromosome: 1 + 1 + 1 + ... (9 times) = 10
# number=0001, then 9x (op=00 i.e. PLUS, number=0001)
_KNOWN_CHROMOSOME = "0001" + ("00" + "0001") * 9  # 4 + 9*6 = 58 bits


def test_decode_known_chromosome() -> None:
    g = Genome(0, _KNOWN_CHROMOSOME)
    # 1 + 1*9 = 10
    assert decode(g) == 10


def test_decode_all_zeros_returns_zero() -> None:
    g = Genome(0, "0" * EXPRESSION_LENGTH)
    # 0 + 0 + ... = 0
    assert decode(g) == 0


def test_decode_division_by_zero_returns_none() -> None:
    # number=0001 (1), op=11 (DIVIDE), number=0000 (0), rest can be zeros
    chromosome = "0001" + "11" + "0000" + "0" * (EXPRESSION_LENGTH - 4 - 6)
    g = Genome(0, chromosome)
    assert decode(g) is None


def test_decode_returns_int_on_success() -> None:
    g = Genome(0, _KNOWN_CHROMOSOME)
    result = decode(g)
    assert isinstance(result, int)


# ---------------------------------------------------------------------------
# translate
# ---------------------------------------------------------------------------


def test_translate_known_chromosome() -> None:
    expr = translate(_KNOWN_CHROMOSOME)
    assert expr == "1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1"


def test_translate_all_zeros() -> None:
    expr = translate("0" * EXPRESSION_LENGTH)
    assert expr == "0 + 0 + 0 + 0 + 0 + 0 + 0 + 0 + 0 + 0"


def test_translate_contains_operator_symbols() -> None:
    expr = translate(_KNOWN_CHROMOSOME)
    assert "+" in expr


def test_translate_token_count() -> None:
    # 1 leading number + 9*(op + number) = 1 + 18 = 19 tokens
    tokens = translate(_KNOWN_CHROMOSOME).split()
    assert len(tokens) == 19
