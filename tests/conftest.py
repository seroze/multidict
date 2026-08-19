import pytest

from multidict import MultiDict
from multidict.storage import ListStorage

try:
    from multidict._multidict_rs import RustStorage
except ImportError:  # extension not built, e.g. a pure-Python sdist install
    RustStorage = None


BACKENDS = {"python": ListStorage, "rust": RustStorage}


@pytest.fixture(params=list(BACKENDS), autouse=True)
def backend(request, monkeypatch):
    """Run every test in the suite against each storage backend.

    Swapping the class attribute rather than the ``MULTIDICT_NO_EXTENSIONS``
    env var means both backends are exercised in a single pytest run -- the
    env var is read once at import time, too early for a fixture to reach.
    """
    storage = BACKENDS[request.param]
    if storage is None:
        pytest.skip("Rust extension is not built")
    monkeypatch.setattr(MultiDict, "_storage_cls", storage)
    return request.param
