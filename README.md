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

**Key comparison happens in exactly one place.** It lives in the storage
backend behind `find(key)` / `find_first(key)`, and `__getitem__`, `getall`,
`__contains__`, `pop`, `popall`, and `__delitem__` are all written in terms of
those two calls. Case folding is a property of the storage, set by a single
class attribute, which makes the case-insensitive variant one line:

```python
class CIMultiDict(MultiDict):
    _case_insensitive = True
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

## Rust backend

`storage.py` defines the backend interface and a pure-Python `ListStorage`;
`rust/` implements the same interface as `RustStorage` via
[PyO3](https://pyo3.rs). The backend is chosen once at import time, falling
back to Python when the extension is not built.

Only *storage* is in Rust — the flat pair list, the scan, and the cached
normalized keys. The whole public API, `update`'s replace-in-place bookkeeping,
and every `KeyError`-vs-default rule stay in Python, so the semantics are
defined in exactly one place and the two backends cannot drift.

The interface is deliberately coarse. `find` returns *all* matching indices in
one call, and case folding lives inside the backend rather than being passed in
as a callback — a Python function invoked once per stored key from Rust would
cost more than it saves.

Measured speedup over the pure-Python backend:

| items | construction | `md[key]` | `getall(key)` |
|---|---|---|---|
| 8 (typical headers) | 1.20x | 2.45x | 1.88x |
| 40 | 1.08x | 2.31x | 2.18x |
| 1000 | 1.20x | 2.33x | 2.48x |

Roughly 2x on lookups and little on construction — the honest result for a
container this small, where per-call FFI overhead eats much of the win. The
scan itself is far faster in Rust; crossing the boundary is what costs.

## Development

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), and a Rust toolchain
(`cargo`) to build the extension.

```bash
uv sync           # create .venv, build the Rust extension, install editable
uv run pytest     # 296 tests -- the whole suite, once per backend
```

`tests/conftest.py` swaps the backend per test, so every test runs against both
implementations and any divergence fails by name. To force the pure-Python
backend outside the tests:

```bash
MULTIDICT_NO_EXTENSIONS=1 uv run python
```

## Status

Working: all four classes on either backend, with tests covering construction,
lookup, mutation, `update` semantics, equality, the live-view behavior of
proxies, and case folding.

Not done:

- Lookups are still linear scans in both backends. An index from normalized key
  to positions would make them O(1); `find` is the only method that would change.
- No published wheels. Installing from source needs `cargo`; without it the
  package still works on the pure-Python backend.
- No type stubs, and no benchmark suite in the repo (the numbers above came
  from an ad-hoc script).
