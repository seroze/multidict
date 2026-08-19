

from typing import Any, Iterator

from multidict.abc import AbstractReadOnlyMultiDict
from multidict.multidict import CIMultiDict, MultiDict, _MARKER


class MultiDictProxy(AbstractReadOnlyMultiDict):
    """A read-only *view* over a :class:`MultiDict`.

    The proxy does not copy anything: it keeps a reference to the wrapped
    multidict, so later changes to that multidict are visible through the
    proxy.  Use :meth:`copy` when you want a detached, mutable snapshot.
    """

    #: the kind of multidict this proxy is allowed to wrap
    _impl_cls: type[MultiDict] = MultiDict

    def __init__(self, arg: "MultiDict | MultiDictProxy"):
        if isinstance(arg, MultiDictProxy):
            # wrapping a proxy in a proxy adds nothing, point at the same impl
            arg = arg._impl
        if not isinstance(arg, self._impl_cls):
            raise TypeError(
                f"{type(self).__name__} requires a {self._impl_cls.__name__} "
                f"instance, not {type(arg).__name__}"
            )
        self._impl: MultiDict = arg

    # -- read-only interface, delegated to the wrapped multidict ---------

    def __getitem__(self, key: str) -> Any:
        return self._impl[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self._impl.get(key, default)

    def getone(self, key: str, default: Any = _MARKER) -> Any:
        return self._impl.getone(key, default)

    def getall(self, key: str, default: Any = _MARKER) -> list[Any]:
        return self._impl.getall(key, default)

    def __contains__(self, key: str) -> bool:
        return key in self._impl

    def __len__(self) -> int:
        return len(self._impl)

    def __iter__(self) -> Iterator[str]:
        return iter(self._impl)

    def keys(self) -> list[str]:
        return self._impl.keys()

    def values(self) -> list[Any]:
        return self._impl.values()

    def items(self) -> list[tuple[str, Any]]:
        return self._impl.items()

    def copy(self) -> MultiDict:
        """Return a new, *mutable* snapshot of the same kind as the wrapped dict."""
        return self._impl.copy()

    def __eq__(self, other: object) -> bool:
        if isinstance(other, MultiDictProxy):
            other = other._impl
        return self._impl == other

    def __repr__(self) -> str:
        body = ", ".join(f"{k!r}: {v!r}" for k, v in self.items())
        return f"<{type(self).__name__}({body})>"


class CIMultiDictProxy(MultiDictProxy):
    """A read-only view over a :class:`CIMultiDict`."""

    _impl_cls = CIMultiDict
