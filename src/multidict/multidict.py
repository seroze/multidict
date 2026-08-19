

from typing import Any, Iterator, Mapping

from multidict.abc import AbstractReadOnlyMultiDict


_MARKER = object()


class MultiDict(AbstractReadOnlyMultiDict):
    """A dict-like container where a key may hold more than one value.

    Values are kept in a flat list of ``(key, value)`` pairs, so iteration
    yields items in true insertion order across keys (the same way aiohttp's
    multidict behaves) rather than grouped per key.  Lookups are linear scans,
    which is the right trade-off for the small collections this is meant for
    (HTTP headers, query strings).

    Subclasses change how keys are matched by overriding :meth:`_norm`; every
    lookup in this class goes through :meth:`_find`, so nothing else needs to
    know about it.
    """

    def __init__(self, *args, **kwargs):
        self._storage: list[tuple[str, Any]] = []
        self.extend(*args, **kwargs)

    # -- key handling ----------------------------------------------------

    def _norm(self, key: str) -> str:
        """Return the form of ``key`` used for lookups and comparisons.

        Identity here, so this class is case-sensitive.  ``CIMultiDict``
        overrides it to fold case.
        """
        return key

    def _find(self, key: str) -> Iterator[int]:
        """Yield the index of every entry matching ``key``.

        The single place key comparison happens.  Lazy, so callers that only
        want the first match stop scanning early -- but materialize the
        indices with ``list()`` before mutating ``_storage``.
        """
        key = self._norm(key)
        for index, (k, _) in enumerate(self._storage):
            if self._norm(k) == key:
                yield index

    def _norm_items(self) -> list[tuple[str, Any]]:
        """Items with keys normalized, for equality checks."""
        return [(self._norm(k), v) for k, v in self._storage]

    @staticmethod
    def _parse(args, kwargs) -> list[tuple[str, Any]]:
        """Normalize the (mapping | multidict | iterable-of-pairs, **kwargs) call form."""
        if len(args) > 1:
            raise TypeError(f"expected at most 1 positional argument, got {len(args)}")

        pairs: list[tuple[str, Any]] = []
        if args:
            arg = args[0]
            if isinstance(arg, MultiDict):
                pairs.extend(arg.items())
            elif isinstance(arg, Mapping):
                pairs.extend(arg.items())
            else:
                for item in arg:
                    key, value = item  # raises for anything that is not a pair
                    pairs.append((key, value))
        pairs.extend(kwargs.items())
        return pairs

    # -- read-only interface ---------------------------------------------

    def __getitem__(self, key: str) -> Any:
        """Return the *first* value for ``key``."""
        for index in self._find(key):
            return self._storage[index][1]
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def getone(self, key: str, default: Any = _MARKER) -> Any:
        try:
            return self[key]
        except KeyError:
            if default is _MARKER:
                raise
            return default

    def getall(self, key: str, default: Any = _MARKER) -> list[Any]:
        """Return a new list of every value stored under ``key``.

        The list is new, the values inside it are the originals.
        """
        values = [self._storage[index][1] for index in self._find(key)]
        if values:
            return values
        if default is _MARKER:
            raise KeyError(key)
        return default

    def __contains__(self, key: str) -> bool:
        return any(True for _ in self._find(key))

    def __len__(self) -> int:
        return len(self._storage)

    def __iter__(self) -> Iterator[str]:
        """Iterate over keys, repeating a key once per value it holds."""
        return iter(self.keys())

    def keys(self) -> list[str]:
        return [k for k, _ in self._storage]

    def values(self) -> list[Any]:
        return [v for _, v in self._storage]

    def items(self) -> list[tuple[str, Any]]:
        return list(self._storage)

    def copy(self) -> "MultiDict":
        return self.__class__(self._storage)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, MultiDict):
            # a case-sensitive dict is never equal to a case-insensitive one,
            # even when their contents happen to line up
            if type(self)._norm is not type(other)._norm:
                return False
            return self._norm_items() == other._norm_items()
        if isinstance(other, Mapping):
            return self._norm_items() == [
                (self._norm(k), v) for k, v in other.items()
            ]
        return NotImplemented

    def __repr__(self) -> str:
        body = ", ".join(f"{k!r}: {v!r}" for k, v in self._storage)
        return f"<{self.__class__.__name__}({body})>"

    # -- mutation --------------------------------------------------------

    def add(self, key: str, value: Any) -> None:
        """Append ``value`` under ``key``, keeping any values already there."""
        self._storage.append((key, value))

    def extend(self, *args, **kwargs) -> None:
        """Add every pair from the argument, keeping existing values."""
        self._storage.extend(self._parse(args, kwargs))

    def update(self, *args, **kwargs) -> None:
        """Replace the values of the keys given, keeping their position.

        For a key present in both, the n-th existing value is overwritten by
        the n-th new one; surplus existing values are dropped and surplus new
        values are appended at the end.  The replacement carries the key as
        the caller spelled it, which matters for ``CIMultiDict``.
        """
        pairs = self._parse(args, kwargs)
        if not pairs:
            return

        # bucket the new pairs by normalized key, keeping the original spelling
        pending: dict[str, list[tuple[str, Any]]] = {}
        for key, value in pairs:
            pending.setdefault(self._norm(key), []).append((key, value))

        used: dict[str, int] = dict.fromkeys(pending, 0)
        storage: list[tuple[str, Any]] = []
        for key, value in self._storage:
            norm_key = self._norm(key)
            bucket = pending.get(norm_key)
            if bucket is None:
                storage.append((key, value))
                continue
            index = used[norm_key]
            if index < len(bucket):
                storage.append(bucket[index])
                used[norm_key] = index + 1
            # else: this key ran out of replacements, drop the leftover value

        # whatever did not fit into an existing slot goes to the end,
        # in the order it was passed in
        seen: dict[str, int] = dict.fromkeys(pending, 0)
        for key, value in pairs:
            norm_key = self._norm(key)
            if seen[norm_key] >= used[norm_key]:
                storage.append((key, value))
            seen[norm_key] += 1

        self._storage = storage

    def __setitem__(self, key: str, value: Any) -> None:
        """Drop every value for ``key`` and store ``value`` instead."""
        self.update(((key, value),))

    def __delitem__(self, key: str) -> None:
        """Remove every value stored under ``key``."""
        if self.popall(key, None) is None:
            raise KeyError(key)

    def setdefault(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            self.add(key, default)
            return default

    def pop(self, key: str, default: Any = _MARKER) -> Any:
        """Remove and return the first value for ``key``."""
        for index in self._find(key):
            return self._storage.pop(index)[1]
        if default is _MARKER:
            raise KeyError(key)
        return default

    popone = pop

    def popall(self, key: str, default: Any = _MARKER) -> list[Any]:
        """Remove ``key`` entirely and return all of its values."""
        indices = list(self._find(key))  # materialize before mutating
        if not indices:
            if default is _MARKER:
                raise KeyError(key)
            return default
        values = [self._storage[index][1] for index in indices]
        for index in reversed(indices):  # back-to-front keeps indices valid
            del self._storage[index]
        return values

    def popitem(self) -> tuple[str, Any]:
        """Remove and return the most recently added pair."""
        if not self._storage:
            raise KeyError("empty multidict")
        return self._storage.pop()

    def clear(self) -> None:
        self._storage.clear()


class CIMultiDict(MultiDict):
    """A :class:`MultiDict` whose keys match without regard to case.

    Keys are stored exactly as the caller spelled them -- ``keys()`` and
    ``items()`` hand back ``Content-Type``, not ``content-type`` -- only the
    matching is case-folded.
    """

    def _norm(self, key: str) -> str:
        return key.lower()
