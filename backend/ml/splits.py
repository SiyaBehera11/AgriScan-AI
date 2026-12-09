"""Deterministic, class-stratified splits with optional leaf-group isolation."""

from collections import defaultdict
import random


def make_splits(samples, train_fraction=0.70, validation_fraction=0.15, test_fraction=0.15, seed=42, group_by_path=None):
    """Return train/validation/test index lists.

    ``samples`` is a sequence of (relative_path, class_index). If ``group_by_path``
    maps paths to leaf group IDs, related images stay in a single split.
    """
    ratios = (train_fraction, validation_fraction, test_fraction)
    if any(r <= 0 for r in ratios) or abs(sum(ratios) - 1.0) > 1e-8:
        raise ValueError("split fractions must be positive and sum to 1")

    class_to_indices = defaultdict(list)
    for index, (_, class_index) in enumerate(samples):
        class_to_indices[class_index].append(index)

    rng = random.Random(seed)
    result = {"train": [], "validation": [], "test": []}
    group_by_path = group_by_path or {}

    for class_index, indices in sorted(class_to_indices.items()):
        groups = defaultdict(list)
        for index in indices:
            path = samples[index][0]
            group_id = group_by_path.get(path, f"__image__:{path}")
            groups[group_id].append(index)

        if len(groups) < 3:
            raise ValueError(f"Class {class_index} has fewer than three independent groups")

        group_items = list(groups.items())
        rng.shuffle(group_items)
        group_items.sort(key=lambda item: len(item[1]), reverse=True)
        total = len(indices)
        targets = {"validation": total * validation_fraction, "test": total * test_fraction}
        assigned = {"validation": 0, "test": 0}

        # Reserve one group for training, and greedily fill the split furthest
        # below its target. Group isolation takes priority over exact ratios.
        for group_id, group_indices in group_items[:-1]:
            deficits = {name: targets[name] - assigned[name] for name in targets}
            destination = max(deficits, key=deficits.get)
            if deficits[destination] > 0:
                result[destination].extend(group_indices)
                assigned[destination] += len(group_indices)
            else:
                result["train"].extend(group_indices)
        result["train"].extend(group_items[-1][1])

    for indices in result.values():
        indices.sort()
    return result
