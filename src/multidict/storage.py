

import os
from typing import Any, Iterable


class ListStorage:
    """Pure-Python backend: a flat list of ``(key, value)`` pairs.

    This is the interface the Rust backend implements as well, so it is kept
    deliberately coarse.  Every call does a whole operation -- ``find`` returns
    *all* matching indices at once -- because a fine-grained interface would
    spend more time crossing the language boundary than doing work.

    Case folding lives here rather than being passed in as a callback for the
    same reason: a Python function invoked once per stored key from Rust would
    be slower than not using Rust at all.
    """

    __slots__ = ("_case_insensitive", "_entries", "_normed")

    def __init__(self, case_insensitive: bool = False):
        self._case_insensitive = case_insensitive
        self._entries: list[tuple[str, Any]] = []
        # normalized keys, kept parallel to _entries so a lookup never
        # re-folds a key it has already seen
        self._normed: list[str] = []

    @property
    def case_insensitive(self) -> bool:
        return self._case_insensitive

    def norm(self, key: str) -> str:
        return key.lower() if self._case_insensitive else key

    def __len__(self) -> int:
        return len(self._entries)

    # -- lookup ----------------------------------------------------------

    def find(self, key: str) -> list[int]:
        """Return the index of every entry matching ``key``."""
        key = self.norm(key)
        return [i for i, k in enumerate(self._normed) if k == key]

    def find_first(self, key: str) -> int:
        """Return the index of the first entry matching ``key``, or -1."""
        key = self.norm(key)
        for i, k in enumerate(self._normed):
            if k == key:
                return i
        return -1

    def value_at(self, index: int) -> Any:
        return self._entries[index][1]

    def items(self) -> list[tuple[str, Any]]:
        return list(self._entries)

    def keys(self) -> list[str]:
        return [k for k, _ in self._entries]

    def values(self) -> list[Any]:
        return [v for _, v in self._entries]

    def normed_items(self) -> list[tuple[str, Any]]:
        """Items with keys normalized, for equality checks."""
        return [(k, v) for k, (_, v) in zip(self._normed, self._entries)]

    # -- mutation --------------------------------------------------------

    def append(self, key: str, value: Any) -> None:
        self._entries.append((key, value))
        self._normed.append(self.norm(key))

    def extend(self, pairs: Iterable[tuple[str, Any]]) -> None:
        for key, value in pairs:
            self.append(key, value)

    def replace(self, pairs: Iterable[tuple[str, Any]]) -> None:
        """Discard everything and store ``pairs`` instead."""
        self._entries = []
        self._normed = []
        self.extend(pairs)

    def pop_at(self, index: int) -> Any:
        del self._normed[index]
        return self._entries.pop(index)[1]

    def pop_last(self) -> tuple[str, Any]:
        self._normed.pop()
        return self._entries.pop()

    def remove_at(self, indices: list[int]) -> None:
        """Remove every listed index.  ``indices`` must be ascending."""
        for index in reversed(indices):  # back-to-front keeps indices valid
            del self._entries[index]
            del self._normed[index]

    def clear(self) -> None:
        self._entries.clear()
        self._normed.clear()


def _select_backend() -> type:
    """Pick the storage backend at import time.

    Set ``MULTIDICT_NO_EXTENSIONS=1`` to force the pure-Python one; the test
    suite uses this to run every test against both backends.
    """
    if os.environ.get("MULTIDICT_NO_EXTENSIONS"):
        return ListStorage
    try:
        from multidict._multidict_rs import RustStorage
    except ImportError:
        return ListStorage
    return RustStorage


Storage = _select_backend()
