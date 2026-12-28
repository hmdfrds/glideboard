"""Exact arithmetic controls. These do not run a layout engine or sample pixels."""

from collections import Counter


def orders(river, park):
    # Scale both sides by the same denominator. No float equality or tolerance.
    counts = Counter()
    for a in range(25):
        for b in range(25):
            time, length = a - b, a * river - b * park
            if time == 0 and length:
                counts["lost tie"] += 1
            elif time and length == 0:
                counts["false tie"] += 1
            elif time * length < 0:
                counts["reversal"] += 1
            else:
                counts["correct"] += 1
    return counts


def check():
    mismatch = {"correct": 509, "reversal": 84, "false tie": 8, "lost tie": 24}
    assert orders(120, 180) == orders(180, 120) == mismatch
    assert orders(120, 120) == orders(120 * 36, 180 * 24) == {"correct": 625}

    # Each bar gains its frame's placed width / 72 per minute. For 18 vs
    # 17.999, only an extra unit assigned to the second frame can reverse them.
    odd = range(789, 1600, 2)
    assert len(odd) == 406
    for width in (odd[0], odd[-1]):
        left = (width - 72) // 2
        assert left * 18000 < (left + 1) * 17999
        assert orders(left, left + 1) == {"correct": 601, "lost tie": 24}

    # Equal 100-unit bases shrink together until one hits its lower bound.
    # Freezing just the largest minimum leaves the next distribution too large.
    minima = (70, 78, 90)
    first_share = (240 - minima[2]) // 2
    once = (first_share, max(first_share, minima[1]), minima[2])
    assert once == (75, 78, 90) and sum(once) == 243
    fixed = (240 - sum(minima[1:]), *minima[1:])
    assert fixed == (72, 78, 90) and fixed[0] >= minima[0] and sum(fixed) == 240
    assert sum(minima) - 237 == 1

    # Two five-unit rings surround a radius of at least 25. At equality
    # the inclusive rule fits and the strict one cannot fit.
    required = 2 * (25 + 5 + 5)
    assert [d for d in (68, 69, 70, 71) if d >= required] == [70, 71]
    assert [d for d in (68, 69, 70, 71) if d > required] == [71]
