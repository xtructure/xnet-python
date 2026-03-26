"""Binary Indexed Tree (Fenwick Tree) for prefix-sum queries.

Direct migration of Java's BinaryIndexedTree. Indices are 1-based throughout.
The tree auto-expands when ensure_index() is called with an index beyond the
current maximum.

Integer.lowestOneBit(i) from Java translates to i & (-i) in Python, which works
identically via two's-complement integer arithmetic.
"""

from __future__ import annotations


class BinaryIndexedTree:
    """Fenwick tree supporting O(log n) point update and prefix-sum query.

    The tree maintains per-index frequencies (freq) and a prefix-sum tree (tree).
    All indices are 1-based; index 0 is unused.
    """

    _DEFAULT_SIZE: int = 1 << 4  # 16

    def __init__(self, size: int = _DEFAULT_SIZE) -> None:
        """Create a tree sized to the smallest power of 2 >= size.

        Args:
            size: Minimum capacity. Must be > 0.
        """
        if size <= 0:
            raise ValueError("size must be > 0")
        # Match Java: if size is already a power of 2, use it; otherwise next power of 2.
        if size & (size - 1) == 0:
            self._max_index = size
        else:
            self._max_index = 1 << size.bit_length()
        self._tree: list[int] = [0] * (self._max_index + 1)
        self._freq: list[int] = [0] * (self._max_index + 1)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def max_index(self) -> int:
        """The highest index whose frequency is tracked by this tree."""
        return self._max_index

    def get_total_frequency(self) -> int:
        """Return the sum of all frequencies in the tree."""
        return self._tree[self._max_index]

    def get_frequency(self, index: int) -> int:
        """Return the individual (non-cumulative) frequency at index."""
        return self._freq[index]

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def get_cumulative_frequency(self, index: int) -> int:
        """Return the sum of frequencies from index 1 up to index (inclusive)."""
        total = 0
        i = index
        while i > 0:
            total += self._tree[i]
            i -= i & (-i)  # remove lowest set bit (Java: Integer.lowestOneBit)
        return total

    def get_index(self, cumulative_frequency: int) -> int:
        """Find the highest index whose cumulative frequency equals cumulative_frequency.

        Returns -(index + 1) if no index has exactly that cumulative frequency
        (the next-highest index is used). This matches Java's behaviour.
        """
        if cumulative_frequency < 0 or cumulative_frequency > self._tree[self._max_index]:
            raise ValueError(
                f"cumulative_frequency {cumulative_frequency} out of range "
                f"[0, {self._tree[self._max_index]}]"
            )
        remaining = cumulative_frequency
        index = 0
        bitmask = self._max_index
        while bitmask > 0 and index < self._max_index:
            i = index + bitmask
            if i <= self._max_index and remaining >= self._tree[i]:
                index = i
                remaining -= self._tree[i]
            bitmask >>= 1
        if remaining > 0:
            return -(index + 1)
        return index

    def update(self, index: int, count: int) -> int:
        """Add count to the frequency at index and propagate up the tree.

        Args:
            index: 1-based index in [1, max_index].
            count: Value to add (may be negative, but must not make freq < 0).

        Returns:
            The new frequency at index.

        Raises:
            ValueError: If index is out of range or if the update would produce
                        a negative frequency.
        """
        if index < 1 or index > self._max_index:
            raise ValueError(f"index {index} out of range [1, {self._max_index}]")
        if self._freq[index] + count < 0:
            raise ValueError(f"update would produce negative frequency at index {index}")
        self._freq[index] += count
        i = index
        while i <= self._max_index:
            self._tree[i] += count
            i += i & (-i)  # advance to parent (Java: Integer.lowestOneBit)
        return self._freq[index]

    def ensure_index(self, index: int) -> None:
        """Expand the tree if index exceeds the current max_index.

        Performs a single doubling of capacity per call (matching Java). Call
        repeatedly or loop until max_index >= index if the target is more than
        twice the current capacity.
        """
        if self._max_index < index:
            old_max = self._max_index
            self._max_index <<= 1
            new_tree: list[int] = [0] * (self._max_index + 1)
            new_freq: list[int] = [0] * (self._max_index + 1)
            for i in range(len(self._tree)):
                new_tree[i] = self._tree[i]
            for i in range(len(self._freq)):
                new_freq[i] = self._freq[i]
            # Preserve the total-frequency invariant at the new root node.
            new_tree[self._max_index] = new_tree[self._max_index >> 1]
            self._tree = new_tree
            self._freq = new_freq
            _ = old_max  # referenced only for clarity; expansion is complete

    def __repr__(self) -> str:
        return f"BinaryIndexedTree(max_index={self._max_index}, total={self.get_total_frequency()})"
