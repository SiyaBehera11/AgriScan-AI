import pytest

from ml.splits import make_splits


def test_stratified_splits_are_disjoint_complete_and_deterministic():
    samples = [(f"crop_a/{i}.jpg", 0) for i in range(10)] + [(f"crop_b/{i}.jpg", 1) for i in range(9)]
    first = make_splits(samples, seed=17)
    second = make_splits(samples, seed=17)

    assert first == second
    flattened = first["train"] + first["validation"] + first["test"]
    assert sorted(flattened) == list(range(len(samples)))
    assert len(flattened) == len(set(flattened))
    for split in first.values():
        assert {samples[index][1] for index in split} == {0, 1}


def test_grouped_splits_keep_related_leaf_photos_together():
    samples = [(f"class_a/{i}.jpg", 0) for i in range(12)] + [(f"class_b/{i}.jpg", 1) for i in range(9)]
    groups = {}
    for index, (path, _) in enumerate(samples):
        groups[path] = f"leaf-a-{index // 2}" if index < 12 else f"leaf-b-{(index - 12) // 3}"

    splits = make_splits(samples, seed=5, group_by_path=groups)
    index_to_split = {index: name for name, indices in splits.items() for index in indices}
    group_to_splits = {}
    for index, (path, _) in enumerate(samples):
        group_to_splits.setdefault(groups[path], set()).add(index_to_split[index])
    assert all(len(assigned) == 1 for assigned in group_to_splits.values())


def test_class_with_fewer_than_three_groups_is_rejected():
    with pytest.raises(ValueError, match="fewer than three independent groups"):
        make_splits([(f"only/{i}.jpg", 0) for i in range(2)])
