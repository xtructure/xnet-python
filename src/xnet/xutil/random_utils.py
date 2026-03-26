"""Random number generation and selection utilities for XNet.

Migrates Java's RandomUtil static utility class to module-level functions sharing a
single module-level Random instance. Call set_seed() for deterministic behaviour in
tests.

Java types with no Python equivalent (short, byte, long) are not represented
separately — use next_int / next_int_between for all integer needs.

The generic next(Range, Class) dispatch from Java is replaced by typed functions:
next_double_between, next_int_between, next_gaussian, etc.
"""

from __future__ import annotations

import random as _random_module
from collections.abc import Collection

from xnet.xutil.config import Range

# Module-level RNG instance.  All functions in this module use _rng so that
# set_seed() affects the entire module without touching the global random state.
_rng: _random_module.Random = _random_module.Random()


def set_seed(seed: int) -> None:
    """Seed the module-level RNG for deterministic behaviour."""
    _rng.seed(seed)


# ------------------------------------------------------------------
# Basic value generators
# ------------------------------------------------------------------


def next_boolean() -> bool:
    """Return a uniformly random boolean."""
    return _rng.random() < 0.5


def next_float() -> float:
    """Return a uniformly random float in [0.0, 1.0)."""
    return _rng.random()


def next_double() -> float:
    """Return a uniformly random double in [0.0, 1.0)."""
    return _rng.random()


def next_double_between(min_val: float, max_val: float) -> float:
    """Return a uniformly random double in [min_val, max_val].

    Handles the edge case where max_val - min_val would overflow to infinity by
    sampling symmetrically from the midpoint.
    """
    if max_val - min_val == float("inf"):
        center = (max_val + min_val) / 2.0
        offset = next_double_between(0.0, max_val - center)
        return center + offset if next_boolean() else center - offset
    return (max_val - min_val) * _rng.random() + min_val


def next_double_in_range(range_: Range[float]) -> float:
    """Return a uniformly random double within the given Range."""
    lo = -float("inf") if range_.minimum is None else range_.minimum
    hi = float("inf") if range_.maximum is None else range_.maximum
    return next_double_between(lo, hi)


def next_int(n: int) -> int:
    """Return a uniformly random integer in [0, n)."""
    return _rng.randrange(n)


def next_int_between(min_val: int, max_val: int) -> int:
    """Return a uniformly random integer in [min_val, max_val] (inclusive)."""
    return _rng.randint(min_val, max_val)


def next_int_in_range(range_: Range[int]) -> int:
    """Return a uniformly random integer within the given Range."""
    lo = -(2**63) if range_.minimum is None else range_.minimum
    hi = 2**63 - 1 if range_.maximum is None else range_.maximum
    return next_int_between(lo, hi)


# ------------------------------------------------------------------
# Gaussian generators
# ------------------------------------------------------------------


def next_gaussian(mu: float = 0.0, sigma: float = 1.0) -> float:
    """Return a random value from the Gaussian distribution N(mu, sigma)."""
    return _rng.gauss(mu, sigma)


def next_gaussian_clamped(mu: float, sigma: float, min_val: float, max_val: float) -> float:
    """Return a value from N(mu, sigma) clamped to [min_val, max_val].

    Retries up to 10 times to land inside the range, then clamps. Matches
    Java's nextGaussian(mu, sigma, min, max) behaviour.
    """
    r: Range[float] = Range(min_val, max_val)
    value = next_gaussian(mu, sigma)
    for _ in range(9):
        if r.contains(value):
            break
        value = next_gaussian(mu, sigma)
    result = r.vet(value)
    return result if result is not None else min_val


# ------------------------------------------------------------------
# Parameter adjusters
# ------------------------------------------------------------------


def randomly_adjust_uniform(
    parameter: float,
    range_: Range[float] | None = None,
    perturb_factor: float = 1.0,
) -> float:
    """Adjust parameter by adding a uniform random delta in [-1, 1] * perturb_factor.

    Retries up to 10 times to stay inside range_, then clamps.
    """
    effective_range: Range[float] = range_ if range_ is not None else Range()
    result = parameter
    for _ in range(10):
        result = parameter + next_double_between(-1.0, 1.0) * perturb_factor
        if effective_range.contains(result):
            return result
    vetted = effective_range.vet(result)
    return vetted if vetted is not None else result


def randomly_adjust_gaussian(
    parameter: float,
    range_: Range[float] | None = None,
    perturb_factor: float = 1.0,
) -> float:
    """Adjust parameter by adding a Gaussian(0, 1/3) delta * perturb_factor.

    Retries up to 10 times to stay inside range_, then clamps.
    """
    effective_range: Range[float] = range_ if range_ is not None else Range()
    result = parameter
    for _ in range(10):
        result = parameter + next_gaussian(0.0, 1.0 / 3.0) * perturb_factor
        if effective_range.contains(result):
            return result
    vetted = effective_range.vet(result)
    return vetted if vetted is not None else result


# ------------------------------------------------------------------
# Weight normalisation
# ------------------------------------------------------------------


def normalize_weights(weights: list[float], smoothing_factor: float = 0.0) -> bool:
    """Normalise weights in-place so they sum to 1.0.

    Returns False (and leaves weights unchanged) if any weight is negative or
    the sum is zero. A smoothing_factor > 0 adds a proportional minimum floor
    to each weight before normalising.
    """
    for w in weights:
        if w < 0:
            return False
    total = sum(weights)
    if total == 0.0:
        return False
    smooth = total * smoothing_factor
    total += len(weights) * smooth
    for i in range(len(weights)):
        weights[i] = (weights[i] + smooth) / total
    return True


def normalize_weights_map[K](
    weights: dict[K, float], smoothing_factor: float = 0.0
) -> dict[K, float] | None:
    """Return a new dict with normalised weights, or None if sum is zero."""
    total = sum(weights.values())
    if total == 0.0:
        return None
    smooth = total * smoothing_factor
    total += len(weights) * smooth
    return {k: (w + smooth) / total for k, w in weights.items()}


# ------------------------------------------------------------------
# Roulette selection (list / array form)
# ------------------------------------------------------------------


def roulette_select(index: int, normalized_weights: list[float]) -> int:
    """Circular roulette selection starting from index.

    normalized_weights must be non-negative and sum to 1.0 (as produced by
    normalize_weights). index is the starting position in the wheel.
    """
    n = len(normalized_weights)
    if not (0 <= index < n):
        raise ValueError(f"index {index} out of range [0, {n})")
    target = _rng.random()
    while True:
        if target <= normalized_weights[index]:
            return index
        target -= normalized_weights[index]
        index = (index + 1) % n


def roulette_select_unnormalized(index: int, weights: list[float]) -> int:
    """Roulette selection on unnormalised weights, starting from index.

    Falls back to uniform selection if any weight is negative or the sum is zero.
    """
    n = len(weights)
    if not (0 <= index < n):
        raise ValueError(f"index {index} out of range [0, {n})")
    if any(w < 0 for w in weights):
        return next_int(n)
    total = sum(weights)
    if total == 0.0:
        return next_int(n)
    target = next_double_between(0.0, total)
    while True:
        if target <= weights[index]:
            return index
        target -= weights[index]
        index = (index + 1) % n


# ------------------------------------------------------------------
# Roulette selection (dict / map form)
# ------------------------------------------------------------------


def roulette_select_map[K](normalized_weights: dict[K, float]) -> K:
    """Roulette selection from a dict of pre-normalised weights."""
    target = _rng.random()
    for k, w in normalized_weights.items():
        target -= w
        if target <= 0:
            return k
    raise ValueError("weights are non-positive or do not sum to 1.0")


def roulette_select_map_unnormalized[K](weights: dict[K, float]) -> K:
    """Roulette selection from a dict of unnormalised weights.

    Falls back to uniform selection if the sum is zero.
    """
    total = sum(weights.values())
    if total == 0.0:
        return select(list(weights.keys()))
    target = next_double_between(0.0, total)
    for k, w in weights.items():
        target -= w
        if target <= 0:
            return k
    raise ValueError("weights are non-positive or do not sum to 1.0")


# ------------------------------------------------------------------
# Collection selection and shuffling
# ------------------------------------------------------------------


def select[T](objects: Collection[T], ignores: Collection[T] = ()) -> T:
    """Return a uniformly random element from objects, excluding those in ignores.

    Raises ValueError if no candidates remain after removing ignores.
    """
    candidates = [o for o in objects if o not in ignores]
    if not candidates:
        raise ValueError("cannot select one from no objects")
    return candidates[_rng.randrange(len(candidates))]


def shuffle[T](objects: Collection[T], ignores: Collection[T] = ()) -> list[T]:
    """Return a new shuffled list of objects, excluding those in ignores."""
    candidates = [o for o in objects if o not in ignores]
    _rng.shuffle(candidates)
    return candidates


# ------------------------------------------------------------------
# Probability gating
# ------------------------------------------------------------------


def event_occurs(probability: float) -> bool:
    """Return True with the given probability."""
    return _rng.random() < probability
