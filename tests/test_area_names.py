"""Names on a generic area's groups (scripts/corpus/area_names.py): stamped once, and they follow their works."""
import area_names as an

OLD = {("regions", 0): [f"a{n}" for n in range(30)], ("regions", 1): [f"b{n}" for n in range(30)]}


def stamped():
    names = {"regions": {"0": {"name": "A works"}, "1": {"name": "B works", "line": "b"}}}
    assert an.stamp(names, OLD) and not an.stamp(names, OLD)
    return names


def test_a_name_follows_its_works_when_the_ids_swap():
    found, left = an.resolve(stamped(), {("regions", 0): OLD[("regions", 1)], ("regions", 1): OLD[("regions", 0)]})
    assert {g: e["name"] for (_, g), e in found.items()} == {1: "A works", 0: "B works"} and not left


def test_a_name_whose_works_scattered_is_left_out():
    groups = {("regions", g): [i for n, i in enumerate(OLD[("regions", 0)] + OLD[("regions", 1)]) if n % 4 == g] for g in range(4)}
    found, left = an.resolve(stamped(), groups)
    assert found == {} and len(left) == 2


def test_two_groups_that_became_one_lose_both_names():
    found, left = an.resolve(stamped(), {("regions", 0): OLD[("regions", 0)] + OLD[("regions", 1)]})
    assert found == {} and len(left) == 2


def test_a_group_swallowed_by_a_larger_one_loses_its_name():
    found, _ = an.resolve(stamped(), {("regions", 0): OLD[("regions", 0)] + [f"c{n}" for n in range(50)], ("regions", 1): OLD[("regions", 1)]})
    assert {e["name"] for e in found.values()} == {"B works"}


def test_names_go_on_and_come_off():
    mp, cur = {"clusters": [{"level": "region", "id": 0}, {"level": "cluster", "id": 0, "name": "old"}]}, {"communities": []}
    an.put(mp, cur, {("regions", 0): {"name": "A", "line": "l"}})
    assert mp["clusters"] == [{"level": "region", "id": 0, "name": "A", "line": "l"}, {"level": "cluster", "id": 0}]
    D = {"regions": [{"id": 0, "name": "x, y", "line": "Named by code from its top phrases."}], "clusters": [{"id": 0, "name": "p", "line": "Named by code from"}]}
    assert an.on_export(D, mp, cur) == 1
    assert D["regions"][0]["name"] == "A" and D["clusters"][0] == {"id": 0, "name": "p", "line": ""}
