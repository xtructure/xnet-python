"""xutil — foundation package for XNet.

Re-exports the public API of all xutil submodules so callers can write:
    from xnet.xutil import XId, Range, BinaryIndexedTree, ...
"""

from xnet.xutil.binary_indexed_tree import BinaryIndexedTree
from xnet.xutil.config import Range
from xnet.xutil.id import IdObject, IdObjectManager, XId, XValId
from xnet.xutil.random_utils import (
    event_occurs,
    next_boolean,
    next_double,
    next_double_between,
    next_double_in_range,
    next_float,
    next_gaussian,
    next_gaussian_clamped,
    next_int,
    next_int_between,
    next_int_in_range,
    normalize_weights,
    normalize_weights_map,
    randomly_adjust_gaussian,
    randomly_adjust_uniform,
    roulette_select,
    roulette_select_map,
    roulette_select_map_unnormalized,
    roulette_select_unnormalized,
    select,
    set_seed,
    shuffle,
)

__all__ = [
    # id
    "XId",
    "XValId",
    "IdObject",
    "IdObjectManager",
    # config
    "Range",
    # random_utils
    "set_seed",
    "next_boolean",
    "next_float",
    "next_double",
    "next_double_between",
    "next_double_in_range",
    "next_int",
    "next_int_between",
    "next_int_in_range",
    "next_gaussian",
    "next_gaussian_clamped",
    "randomly_adjust_uniform",
    "randomly_adjust_gaussian",
    "normalize_weights",
    "normalize_weights_map",
    "roulette_select",
    "roulette_select_unnormalized",
    "roulette_select_map",
    "roulette_select_map_unnormalized",
    "select",
    "shuffle",
    "event_occurs",
    # binary_indexed_tree
    "BinaryIndexedTree",
]
