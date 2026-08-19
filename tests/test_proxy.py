import pytest

from multidict import CIMultiDict, CIMultiDictProxy, MultiDict, MultiDictProxy
from multidict.abc import AbstractReadOnlyMultiDict


MUTATORS = ["add", "extend", "update", "pop", "popone", "popall", "popitem",
            "setdefault", "clear"]


@pytest.fixture
def impl():
    return MultiDict([("a", 1), ("b", 2), ("a", 3)])


@pytest.fixture
def proxy(impl):
    return MultiDictProxy(impl)


class TestConstruction:
    def test_wraps_a_multidict(self, impl):
        assert MultiDictProxy(impl).items() == impl.items()

    def test_wraps_an_empty_multidict(self):
        assert len(MultiDictProxy(MultiDict())) == 0

    def test_rejects_a_plain_dict(self):
        with pytest.raises(TypeError):
            MultiDictProxy({"a": 1})

    def test_rejects_a_list_of_pairs(self):
        with pytest.raises(TypeError):
            MultiDictProxy([("a", 1)])

    def test_error_message_names_both_types(self):
        with pytest.raises(TypeError, match="MultiDictProxy requires a MultiDict"):
            MultiDictProxy({"a": 1})

    def test_proxy_of_proxy_flattens_instead_of_nesting(self, impl, proxy):
        assert MultiDictProxy(proxy)._impl is impl

    def test_proxy_of_proxy_is_equal_to_the_original(self, proxy):
        assert MultiDictProxy(proxy) == proxy

    def test_is_an_abstract_multidict(self, proxy):
        assert isinstance(proxy, AbstractReadOnlyMultiDict)

    def test_is_not_a_multidict(self, proxy):
        # inheriting from MultiDict would have dragged the mutators along
        assert not isinstance(proxy, MultiDict)


class TestReadDelegation:
    def test_getitem_returns_first_value(self, proxy):
        assert proxy["a"] == 1

    def test_getitem_missing_raises(self, proxy):
        with pytest.raises(KeyError):
            proxy["zz"]

    def test_get(self, proxy):
        assert proxy.get("a") == 1
        assert proxy.get("zz") is None
        assert proxy.get("zz", "fallback") == "fallback"

    def test_getone(self, proxy):
        assert proxy.getone("a") == 1
        assert proxy.getone("zz", "fallback") == "fallback"
        with pytest.raises(KeyError):
            proxy.getone("zz")

    def test_getall(self, proxy):
        assert proxy.getall("a") == [1, 3]
        assert proxy.getall("zz", []) == []
        with pytest.raises(KeyError):
            proxy.getall("zz")

    def test_getall_returns_a_new_list(self, proxy):
        values = proxy.getall("a")
        values.append(99)
        assert proxy.getall("a") == [1, 3]

    def test_contains(self, proxy):
        assert "a" in proxy
        assert "zz" not in proxy

    def test_len(self, proxy):
        assert len(proxy) == 3

    def test_iter(self, proxy):
        assert list(proxy) == ["a", "b", "a"]

    def test_keys_values_items(self, proxy):
        assert proxy.keys() == ["a", "b", "a"]
        assert proxy.values() == [1, 2, 3]
        assert proxy.items() == [("a", 1), ("b", 2), ("a", 3)]

    def test_repr_names_the_proxy_not_the_impl(self, proxy):
        assert repr(proxy) == "<MultiDictProxy('a': 1, 'b': 2, 'a': 3)>"


class TestLiveView:
    def test_sees_values_added_later(self, impl, proxy):
        impl.add("c", 4)
        assert proxy["c"] == 4
        assert len(proxy) == 4

    def test_sees_values_removed_later(self, impl, proxy):
        impl.popall("a")
        assert "a" not in proxy
        assert proxy.items() == [("b", 2)]

    def test_sees_replacements(self, impl, proxy):
        impl["a"] = 9
        assert proxy.getall("a") == [9]

    def test_sees_a_clear(self, impl, proxy):
        impl.clear()
        assert len(proxy) == 0

    def test_two_proxies_share_one_impl(self, impl):
        first, second = MultiDictProxy(impl), MultiDictProxy(impl)
        impl.add("c", 4)
        assert first.items() == second.items() == impl.items()


class TestReadOnly:
    @pytest.mark.parametrize("name", MUTATORS)
    def test_mutating_methods_are_absent(self, proxy, name):
        assert not hasattr(proxy, name)

    def test_setitem_raises(self, proxy):
        with pytest.raises(TypeError):
            proxy["a"] = 9

    def test_delitem_raises(self, proxy):
        with pytest.raises(TypeError):
            del proxy["a"]

    def test_impl_is_untouched_after_failed_writes(self, impl, proxy):
        with pytest.raises(TypeError):
            proxy["a"] = 9
        assert impl.items() == [("a", 1), ("b", 2), ("a", 3)]


class TestCopy:
    def test_copy_is_mutable(self, proxy):
        copy = proxy.copy()
        copy.add("c", 4)
        assert copy["c"] == 4

    def test_copy_is_detached_from_the_impl(self, impl, proxy):
        copy = proxy.copy()
        copy.add("c", 4)
        impl.add("d", 5)
        assert "c" not in proxy
        assert "d" not in copy

    def test_copy_has_the_same_contents(self, impl, proxy):
        assert proxy.copy().items() == impl.items()

    def test_copy_of_a_plain_proxy_is_a_multidict(self, proxy):
        assert type(proxy.copy()) is MultiDict

    def test_copy_keeps_case_insensitivity(self):
        # a plain proxy may wrap a CIMultiDict; the copy must stay CI
        copy = MultiDictProxy(CIMultiDict([("Key", 1)])).copy()
        assert type(copy) is CIMultiDict
        assert copy["KEY"] == 1


class TestEquality:
    def test_equal_to_the_wrapped_impl(self, impl, proxy):
        assert proxy == impl

    def test_equal_to_the_impl_in_reverse(self, impl, proxy):
        assert impl == proxy

    def test_equal_to_another_proxy_over_the_same_impl(self, impl, proxy):
        assert proxy == MultiDictProxy(impl)

    def test_equal_to_a_proxy_over_an_equal_impl(self, proxy):
        assert proxy == MultiDictProxy(MultiDict([("a", 1), ("b", 2), ("a", 3)]))

    def test_not_equal_to_different_contents(self, proxy):
        assert proxy != MultiDict([("a", 1)])

    def test_not_equal_across_case_sensitivity(self):
        plain = MultiDictProxy(MultiDict([("A", 1)]))
        insensitive = CIMultiDictProxy(CIMultiDict([("A", 1)]))
        assert plain != insensitive

    def test_equal_to_a_plain_mapping(self):
        assert MultiDictProxy(MultiDict([("a", 1)])) == {"a": 1}


class TestCIMultiDictProxy:
    @pytest.fixture
    def ci_impl(self):
        return CIMultiDict([("Content-Type", "json"), ("Accept", "*"),
                            ("CONTENT-TYPE", "xml")])

    @pytest.fixture
    def ci_proxy(self, ci_impl):
        return CIMultiDictProxy(ci_impl)

    @pytest.mark.parametrize(
        "key", ["Content-Type", "content-type", "CONTENT-TYPE", "CoNtEnT-tYpE"]
    )
    def test_lookup_ignores_case(self, ci_proxy, key):
        assert ci_proxy[key] == "json"
        assert ci_proxy.getall(key) == ["json", "xml"]
        assert key in ci_proxy

    def test_keys_keep_their_original_case(self, ci_proxy):
        assert ci_proxy.keys() == ["Content-Type", "Accept", "CONTENT-TYPE"]

    def test_is_a_multidict_proxy(self, ci_proxy):
        assert isinstance(ci_proxy, MultiDictProxy)

    def test_rejects_a_case_sensitive_multidict(self):
        with pytest.raises(TypeError, match="requires a CIMultiDict"):
            CIMultiDictProxy(MultiDict([("a", 1)]))

    def test_accepts_another_ci_proxy(self, ci_impl, ci_proxy):
        assert CIMultiDictProxy(ci_proxy)._impl is ci_impl

    def test_copy_is_a_ci_multidict(self, ci_proxy):
        copy = ci_proxy.copy()
        assert type(copy) is CIMultiDict
        assert copy["accept"] == "*"

    def test_is_a_live_view(self, ci_impl, ci_proxy):
        ci_impl.add("X-Trace", "abc")
        assert ci_proxy["x-trace"] == "abc"

    def test_equality_folds_case(self, ci_proxy):
        assert ci_proxy == CIMultiDictProxy(
            CIMultiDict([("content-type", "json"), ("accept", "*"),
                         ("content-type", "xml")])
        )

    @pytest.mark.parametrize("name", MUTATORS)
    def test_mutating_methods_are_absent(self, ci_proxy, name):
        assert not hasattr(ci_proxy, name)

    def test_setitem_raises(self, ci_proxy):
        with pytest.raises(TypeError):
            ci_proxy["accept"] = "x"

    def test_a_plain_proxy_may_wrap_a_ci_multidict(self, ci_impl):
        # the base proxy accepts any MultiDict, CI included
        assert MultiDictProxy(ci_impl)["content-type"] == "json"
