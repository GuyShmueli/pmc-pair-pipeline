"""Recalculate figure intervals, binary agreement and workflow rates from aggregates."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

if __package__:
    from .proportions import exact
else:
    from proportions import exact


# Counts in Yes, Borderline, No order for modality, anatomy, diagnosis and overall.
REVIEW = {
    "Image pairs": (163, ((151, 8, 4), (148, 9, 6), (156, 7, 0), (147, 6, 10))),
    "Image labels": (320, ((314, 2, 4), (307, 2, 11), (314, 1, 5), (299, 1, 20))),
}
# Integer counts consistent with the rounded single-run comparison. Each block
# has its own reference totals for the radiologist, Opus and Astra respectively.
# These totals are arithmetic deductions, independent of case identities.
WORKFLOWS = {
    150: ((148, 162, 180), [
        ("CHIPA released", 106, (91, 93, 99)),
        ("Full XML, low", 45, (36, 29, 32)),
        ("CHIPA inputs, low", 121, (100, 105, 117)),
        ("CHIPA inputs, high", 155, (119, 137, 148)),
        ("Captions, low", 98, (84, 92, 95)),
        ("Captions and citation intent, low", 105, (83, 90, 94)),
        ("CHIPA without citation intent", 97, (84, 84, 91)),
    ]),
    100: ((116, 136, 155), [
        ("CHIPA rerun", 76, (63, 66, 70)),
        ("Qwen 4", 152, (89, 100, 111)),
        ("Inkling-2-Mini", 164, (99, 122, 137)),
    ]),
}


def percent(k, n):
    return (Decimal(100 * k) / n).quantize(Decimal(".1"), rounding=ROUND_HALF_UP)


def agreement(n, first, second, equal):
    """Gwet's AC1 for binary rejection using two complete assessments per item."""
    if n <= 0 or not all(0 <= count <= n for count in (first, second, equal)):
        raise ValueError("Invalid marginal counts")
    twice_joint = first + second - (n - equal)
    if twice_joint % 2 or not max(0, first + second - n) <= twice_joint // 2 <= min(first, second):
        raise ValueError("Incompatible agreement and marginal counts")
    p = (first + second) / (2 * n)
    chance = 2 * p * (1 - p)
    return (equal / n - chance) / (1 - chance)


# Original and updated annotation runs. Each tuple gives the v1 population,
# sample size and number of sampled pairs rejected by exactly one or both readers.
RELEASE_STRATA = ((24424, 66, 8, 0), (61720, 106, 4, 1))


def weighted_counts(strata):
    """Estimate counts from (population, sample, one rejection, two rejections) by run."""
    mean = joint = 0.0
    for population, sampled, one, two in strata:
        if not 0 < sampled <= population or min(one, two) < 0 or one + two > sampled:
            raise ValueError("Inconsistent stratum")
        mean += population * (one + 2 * two) / (2 * sampled)
        joint += population * two / sampled
    return mean, joint


def _score_frequencies(n, one, both, joint):
    """Count ordered bootstrap samples by total score using polynomial multiplication."""
    outcomes = (n - both, both) if joint else (n - one - both, one, both)
    counts = [1]
    for _ in range(n):
        expanded = [0] * (len(counts) + len(outcomes) - 1)
        for score, ways in enumerate(counts):
            for increase, frequency in enumerate(outcomes):
                expanded[score + increase] += ways * frequency
        counts = expanded
    return {score: ways for score, ways in enumerate(counts) if ways}


def weighted_intervals(strata=RELEASE_STRATA, *, joint=False):
    """Return exact 2.5th and 97.5th percentiles of the empirical stratified bootstrap.

    This small-sample calculation pairs the readers on each draw. It uses the
    full discrete distribution, independent of a finite Monte Carlo seed.
    """
    strata = tuple(strata)
    if not strata or any(type(v) is not int for row in strata for v in row):
        raise ValueError("Expected integer population and sample counts")
    weighted_counts(strata)  # Validate counts and denominators before resampling.
    ways = {Fraction(0): 1}
    total = 1
    for population, sampled, one, both in strata:
        scale = Fraction(population, sampled if joint else 2 * sampled)
        frequencies = _score_frequencies(sampled, one, both, joint)
        combined = Counter()
        for score, count in frequencies.items():
            contribution = score * scale
            for previous, multiplicity in ways.items():
                combined[previous + contribution] += count * multiplicity
        ways = combined
        total *= sampled ** sampled
    if sum(ways.values()) != total:
        raise ArithmeticError("Bootstrap mass is incomplete")
    low = None
    cumulative = 0
    for estimate, count in sorted(ways.items()):
        cumulative += count
        if low is None and 40 * cumulative >= total:
            low = estimate
        if 40 * cumulative >= 39 * total:
            return float(low), float(estimate)
    raise ArithmeticError("Missing percentile")


def figure():
    for unit, (n, cells) in REVIEW.items():
        for field, counts in zip(("Modality", "Anatomy", "Diagnosis", "Overall"), cells, strict=True):
            if sum(counts) != n:
                raise ValueError("Review denominator changed")
            for grade, k in zip(("Yes", "Borderline", "No"), counts, strict=True):
                lo, hi = exact(k, n)
                yield unit, field, grade, k, n, percent(k, n), lo * 100, hi * 100


def workflows():
    for cases, (pools, rows) in WORKFLOWS.items():
        for method, n, hits in rows:
            if any(not 0 <= hit <= min(pool, n) for hit, pool in zip(hits, pools, strict=True)):
                raise ValueError("Invalid workflow total")
            precision = [percent(h, n) for h in hits]
            recall = [percent(h, k) for h, k in zip(hits, pools, strict=True)]
            yield cases, method, n, *precision, *recall


if __name__ == "__main__":
    print("Review unit, criterion, rating, count, denominator, percent, 95% interval")
    for unit, field, grade, k, n, rate, lo, hi in figure():
        print(f"{unit:12} {field:10} {grade:10} {k:3d}/{n:3d} {rate:5.1f} [{lo:.1f}, {hi:.1f}]")
    print(f"Rejection agreement for 172 released pairs   {percent(160, 172)}%   AC1 {agreement(172, 8, 6, 160):.4f}")
    total_population = sum(row[0] for row in RELEASE_STRATA)
    print("Weighted v1 estimates and full empirical bootstrap percentile limits")
    for rule, estimate in zip(("Mean", "Joint"), weighted_counts(RELEASE_STRATA), strict=True):
        lower, upper = weighted_intervals(joint=rule == "Joint")
        print(f"{rule}   {estimate:,.0f} [{lower:,.0f}, {upper:,.0f}]   "
              f"{100 * estimate / total_population:.1f}% "
              f"[{100 * lower / total_population:.1f}%, {100 * upper / total_population:.1f}%]")
    print("Case pairs, method, proposals, precision (%) and relative recall (%) in radiologist / Opus / Astra order")
    for cases, method, proposed, *rates in workflows():
        print(f"{cases}  {method:34} {proposed:3d}", *(f"{x:5.1f}" for x in rates))
