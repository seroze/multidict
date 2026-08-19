# multidict

An educational reimplementation of [aio-libs/multidict](https://github.com/aio-libs/multidict)
in pure Python — a dictionary that lets one key hold several values, the shape
HTTP headers and query strings actually have.

This is a learning project, written to understand how the real library works.
It is not tuned for speed and is not meant for production use; if you need this
in a real application, install the upstream package instead.


```python
from multidict import CIMultiDict, MultiDict

headers = MultiDict([("Set-Cookie", "a=1"), ("Accept", "*/*"), ("Set-Cookie", "b=2")])

headers["Set-Cookie"]           # 'a=1'      -- the first value
headers.getall("Set-Cookie")    # ['a=1', 'b=2']
len(headers)                    # 3          -- values, not keys
list(headers)                   # ['Set-Cookie', 'Accept', 'Set-Cookie']

ci = CIMultiDict([("Content-Type", "application/json")])
ci["content-type"]              # 'application/json'
ci.keys()                       # ['Content-Type']  -- original casing kept
```

## The four classes

| class | mutable | key matching |
|---|---|---|
| `MultiDict` | yes | case-sensitive |
| `MultiDictProxy` | no | case-sensitive |
| `CIMultiDict` | yes | case-insensitive |
| `CIMultiDictProxy` | no | case-insensitive |

All four implement the read-only interface declared by
`AbstractReadOnlyMultiDict` in `abc.py`: `__getitem__`, `getall`,
`__contains__`, `__len__`, `__iter__`, `keys`, `values`, `items`.

## API

**Reading** — `md[key]`, `get(key, default=None)`, `getone(key[, default])`,
and `getall(key[, default])`. The first three return the *first* value stored
under the key; `getall` returns them all, as a new list.

**Writing** (`MultiDict` and `CIMultiDict` only) — `add`, `extend`, `update`,
`md[key] = value`, `del md[key]`, `setdefault`, `pop`/`popone`, `popall`,
`popitem`, `clear`.

The distinction worth internalizing is `add` vs `[]=`: `add` appends another
value under the key, while `md[key] = value` collapses every existing value for
that key down to the one you just set.

`update` replaces values in place: the n-th existing value for a key is
overwritten by the n-th new one, surplus old values are dropped, and surplus
new ones are appended at the end. This preserves each key's original position.

## Design notes

**Storage is a flat list of `(key, value)` pairs**, not a dict of lists. That
keeps true insertion order *across* keys — insert `a, b, a` and `items()` reads
back `a, b, a`, not `a, a, b`. Header order is meaningful on the wire, so this
matches the real library. The cost is O(n) lookups, which is the right trade
for header-sized collections.

**Key comparison happens in exactly one place.** `MultiDict._find(key)` yields
the indices of matching entries, and `__getitem__`, `getall`, `__contains__`,
`pop`, `popall`, and `__delitem__` are all written in terms of it. Comparison
itself routes through the `_norm(key)` hook, which is the identity function in
the base class. That makes the case-insensitive variant four lines:

```python
class CIMultiDict(MultiDict):
    def _norm(self, key: str) -> str:
        return key.lower()
```

Keys are stored exactly as the caller spelled them and only *compared*
case-folded, so `keys()` still hands back `Content-Type` rather than
`content-type`.

**The proxies delegate rather than inherit.** `MultiDictProxy` subclasses the
abstract base and holds the wrapped dict in `self._impl`; it deliberately does
*not* subclass `MultiDict`, which would have inherited every mutating method
onto a class advertised as read-only. A proxy is a live *view*, not a snapshot:
changes to the underlying multidict are visible through it. Use `copy()` for a
detached, mutable snapshot — it returns the same concrete type it wrapped.

## Development

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync           # create .venv and install the package in editable mode
uv run pytest     # 148 tests
```

## Status

Working: all four classes, with tests covering construction, lookup, mutation,
`update` semantics, equality, the live-view behavior of proxies, and case
folding.

Not done:

- `storage.py` is an empty placeholder. `_find` is the seam an indexed backend
  would replace to get O(1) lookups instead of linear scans.
- No `istr`-style key interning; `CIMultiDict` calls `.lower()` on every stored
  key during a scan rather than caching a folded form.
- No Rust or C backend, no type stubs, no benchmarks.
