import pytest

from multidict import CIMultiDict, MultiDict


@pytest.fixture
def md():
    """Three items, with 'a' appearing twice and split by 'b'."""
    return MultiDict([("a", 1), ("b", 2), ("a", 3)])


class TestConstruction:
    def test_empty(self):
        assert len(MultiDict()) == 0
        assert MultiDict().items() == []

    def test_from_pairs_keeps_duplicates(self, md):
        assert md.items() == [("a", 1), ("b", 2), ("a", 3)]

    def test_from_mapping(self):
        assert MultiDict({"a": 1, "b": 2}).items() == [("a", 1), ("b", 2)]

    def test_from_kwargs(self):
        assert MultiDict(a=1, b=2).items() == [("a", 1), ("b", 2)]

    def test_positional_and_kwargs_combine(self):
        assert MultiDict([("a", 1)], b=2).items() == [("a", 1), ("b", 2)]

    def test_from_another_multidict(self, md):
        assert MultiDict(md).items() == md.items()

    def test_insertion_order_is_global_not_grouped_by_key(self, md):
        # the whole point of the flat pair list: 'b' stays between the two 'a's
        assert md.keys() == ["a", "b", "a"]

    def test_rejects_extra_positional(self):
        with pytest.raises(TypeError):
            MultiDict([("a", 1)], [("b", 2)])

    def test_rejects_non_pairs(self):
        with pytest.raises((TypeError, ValueError)):
            MultiDict([1, 2, 3])


class TestLookup:
    def test_getitem_returns_first_value(self, md):
        assert md["a"] == 1

    def test_getitem_missing_raises(self, md):
        with pytest.raises(KeyError):
            md["zz"]

    def test_get_returns_first_value(self, md):
        assert md.get("a") == 1

    def test_get_missing_returns_default(self, md):
        assert md.get("zz") is None
        assert md.get("zz", "fallback") == "fallback"

    def test_getone_missing_raises_without_default(self, md):
        with pytest.raises(KeyError):
            md.getone("zz")

    def test_getone_missing_returns_default(self, md):
        assert md.getone("zz", "fallback") == "fallback"

    def test_getall_returns_every_value_in_order(self, md):
        assert md.getall("a") == [1, 3]

    def test_getall_returns_a_new_list(self, md):
        values = md.getall("a")
        values.append(99)
        assert md.getall("a") == [1, 3]

    def test_getall_missing_raises_without_default(self, md):
        with pytest.raises(KeyError):
            md.getall("zz")

    def test_getall_missing_returns_default(self, md):
        assert md.getall("zz", []) == []

    def test_contains(self, md):
        assert "a" in md
        assert "zz" not in md

    def test_len_counts_values_not_keys(self, md):
        assert len(md) == 3

    def test_iter_repeats_duplicated_keys(self, md):
        assert list(md) == ["a", "b", "a"]

    def test_keys_values_items(self, md):
        assert md.keys() == ["a", "b", "a"]
        assert md.values() == [1, 2, 3]
        assert md.items() == [("a", 1), ("b", 2), ("a", 3)]

    def test_items_is_a_snapshot(self, md):
        items = md.items()
        md.add("c", 4)
        assert items == [("a", 1), ("b", 2), ("a", 3)]


class TestMutation:
    def test_add_appends_without_replacing(self, md):
        md.add("a", 4)
        assert md.getall("a") == [1, 3, 4]

    def test_add_new_key(self, md):
        md.add("c", 4)
        assert md.items()[-1] == ("c", 4)

    def test_extend_keeps_existing_values(self, md):
        md.extend([("a", 4)])
        assert md.getall("a") == [1, 3, 4]

    def test_extend_accepts_kwargs(self, md):
        md.extend(c=4)
        assert md["c"] == 4

    def test_setitem_collapses_to_one_value(self, md):
        md["a"] = 9
        assert md.getall("a") == [9]

    def test_setitem_keeps_original_position(self, md):
        md["a"] = 9
        assert md.items() == [("a", 9), ("b", 2)]

    def test_setitem_new_key_appends(self, md):
        md["c"] = 4
        assert md.items()[-1] == ("c", 4)

    def test_delitem_removes_every_value(self, md):
        del md["a"]
        assert md.items() == [("b", 2)]

    def test_delitem_missing_raises(self, md):
        with pytest.raises(KeyError):
            del md["zz"]

    def test_pop_removes_only_the_first_value(self, md):
        assert md.pop("a") == 1
        assert md.getall("a") == [3]

    def test_pop_missing_raises_without_default(self, md):
        with pytest.raises(KeyError):
            md.pop("zz")

    def test_pop_missing_returns_default(self, md):
        assert md.pop("zz", "fallback") == "fallback"

    def test_popone_is_pop(self, md):
        assert md.popone("a") == 1
        assert md.getall("a") == [3]

    def test_popall_removes_the_key_entirely(self, md):
        assert md.popall("a") == [1, 3]
        assert "a" not in md
        assert md.items() == [("b", 2)]

    def test_popall_with_values_scattered_across_storage(self):
        md = MultiDict([("a", 1), ("b", 2), ("a", 3), ("c", 4), ("a", 5)])
        assert md.popall("a") == [1, 3, 5]
        assert md.items() == [("b", 2), ("c", 4)]

    def test_popall_missing_raises_without_default(self, md):
        with pytest.raises(KeyError):
            md.popall("zz")

    def test_popitem_returns_the_last_pair(self, md):
        assert md.popitem() == ("a", 3)
        assert len(md) == 2

    def test_popitem_on_empty_raises(self):
        with pytest.raises(KeyError):
            MultiDict().popitem()

    def test_setdefault_returns_existing_without_inserting(self, md):
        assert md.setdefault("a", 99) == 1
        assert md.getall("a") == [1, 3]

    def test_setdefault_inserts_when_missing(self, md):
        assert md.setdefault("c", 4) == 4
        assert md["c"] == 4

    def test_clear(self, md):
        md.clear()
        assert len(md) == 0
        assert md.items() == []


class TestUpdate:
    def test_replaces_value_in_place(self):
        md = MultiDict([("a", 1), ("b", 2)])
        md.update([("a", 9)])
        assert md.items() == [("a", 9), ("b", 2)]

    def test_surplus_existing_values_are_dropped(self):
        md = MultiDict([("a", 1), ("b", 2), ("a", 3)])
        md.update([("a", 9)])
        assert md.items() == [("a", 9), ("b", 2)]

    def test_surplus_new_values_are_appended(self):
        md = MultiDict([("a", 1), ("b", 2)])
        md.update([("a", 8), ("a", 9)])
        assert md.items() == [("a", 8), ("b", 2), ("a", 9)]

    def test_nth_old_value_takes_nth_new_value(self):
        md = MultiDict([("a", 1), ("b", 2), ("a", 3)])
        md.update([("a", 8), ("a", 9)])
        assert md.items() == [("a", 8), ("b", 2), ("a", 9)]

    def test_unknown_key_is_appended(self):
        md = MultiDict([("a", 1)])
        md.update([("c", 3)])
        assert md.items() == [("a", 1), ("c", 3)]

    def test_untouched_keys_are_left_alone(self):
        md = MultiDict([("a", 1), ("b", 2)])
        md.update([("a", 9)])
        assert md["b"] == 2

    def test_empty_update_is_a_noop(self, md):
        before = md.items()
        md.update([])
        assert md.items() == before

    def test_accepts_mapping_and_kwargs(self):
        md = MultiDict([("a", 1)])
        md.update({"a": 8}, b=2)
        assert md.items() == [("a", 8), ("b", 2)]


class TestCopyAndEquality:
    def test_copy_is_equal_but_detached(self, md):
        copy = md.copy()
        assert copy == md
        assert copy is not md
        copy.add("c", 4)
        assert "c" not in md

    def test_copy_keeps_the_concrete_type(self):
        assert type(CIMultiDict([("A", 1)]).copy()) is CIMultiDict

    def test_equal_when_same_items_in_same_order(self):
        assert MultiDict([("a", 1), ("b", 2)]) == MultiDict([("a", 1), ("b", 2)])

    def test_order_matters(self):
        assert MultiDict([("a", 1), ("b", 2)]) != MultiDict([("b", 2), ("a", 1)])

    def test_duplicate_count_matters(self):
        assert MultiDict([("a", 1), ("a", 1)]) != MultiDict([("a", 1)])

    def test_equal_to_plain_mapping(self):
        assert MultiDict([("a", 1)]) == {"a": 1}

    def test_case_sensitive_and_insensitive_are_never_equal(self):
        assert CIMultiDict([("A", 1)]) != MultiDict([("A", 1)])
        assert MultiDict([("A", 1)]) != CIMultiDict([("A", 1)])

    def test_repr_shows_every_pair(self, md):
        assert repr(md) == "<MultiDict('a': 1, 'b': 2, 'a': 3)>"


class TestCIMultiDict:
    @pytest.fixture
    def ci(self):
        return CIMultiDict([("Content-Type", "json"), ("Accept", "*"),
                            ("CONTENT-TYPE", "xml")])

    @pytest.mark.parametrize(
        "key", ["Content-Type", "content-type", "CONTENT-TYPE", "CoNtEnT-tYpE"]
    )
    def test_lookup_ignores_case(self, ci, key):
        assert ci[key] == "json"
        assert ci.getall(key) == ["json", "xml"]
        assert key in ci

    def test_stored_keys_keep_their_original_case(self, ci):
        assert ci.keys() == ["Content-Type", "Accept", "CONTENT-TYPE"]

    def test_add_is_findable_under_any_case(self, ci):
        ci.add("X-Trace", "abc")
        assert ci["x-trace"] == "abc"

    def test_duplicates_differing_only_in_case_are_the_same_key(self, ci):
        assert len(ci.getall("content-type")) == 2

    def test_get_and_getone(self, ci):
        assert ci.get("ACCEPT") == "*"
        assert ci.get("missing") is None
        assert ci.getone("accept") == "*"

    def test_setitem_collapses_across_cases(self):
        ci = CIMultiDict([("H", 1), ("other", 0), ("h", 2)])
        ci["h"] = 9
        assert ci.items() == [("h", 9), ("other", 0)]

    def test_update_uses_the_spelling_the_caller_passed(self, ci):
        ci.update([("content-type", "text")])
        assert ci.items() == [("content-type", "text"), ("Accept", "*")]

    def test_pop_ignores_case(self, ci):
        assert ci.pop("CONTENT-type") == "json"
        assert ci.getall("content-type") == ["xml"]

    def test_popall_ignores_case(self, ci):
        assert ci.popall("content-TYPE") == ["json", "xml"]
        assert "content-type" not in ci

    def test_delitem_ignores_case(self, ci):
        del ci["ACCEPT"]
        assert "accept" not in ci

    def test_setdefault_ignores_case(self, ci):
        assert ci.setdefault("ACCEPT", "zzz") == "*"
        assert ci.getall("accept") == ["*"]

    def test_equality_folds_case(self):
        assert CIMultiDict([("A", 1)]) == CIMultiDict([("a", 1)])
        assert CIMultiDict([("A", 1)]) != CIMultiDict([("a", 2)])

    def test_base_class_stays_case_sensitive(self):
        md = MultiDict([("A", 1)])
        assert "a" not in md
        assert "A" in md
        with pytest.raises(KeyError):
            md["a"]
