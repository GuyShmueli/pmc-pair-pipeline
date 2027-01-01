"""Recalculate two-sided exact binomial intervals from the published aggregate counts."""
from math import comb, fsum
from decimal import Decimal, ROUND_HALF_UP

COUNTS = {
    "Citation intent, same condition": (78, 100),
    "Image pair, yes": (147, 163), "Image pair, borderline": (6, 163), "Image pair, no": (10, 163),
    "Image labels, yes": (299, 320), "Image labels, borderline": (1, 320), "Image labels, no": (20, 320),
    "Veterinary screen, precision": (74, 100),
}


def exact(k, n):
    """Invert both binomial tails for the sample sizes in the manual validation table."""
    if not 0 <= k <= n or n == 0:
        raise ValueError("Expected 0 <= k <= n with n positive")

    def invert(cutoff, target):
        coefficients = [comb(n, j) for j in range(cutoff + 1)]
        lo, hi = 0., 1.
        for _ in range(60):
            mid = (lo + hi) / 2
            cdf = fsum(b * mid**j * (1 - mid)**(n - j) for j, b in enumerate(coefficients))
            if cdf > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    return (0 if k == 0 else invert(k - 1, .975), 1 if k == n else invert(k, .025))


if __name__ == "__main__":
    for label, (k, n) in COUNTS.items():
        low, high = exact(k, n)
        percent = (Decimal(100 * k) / n).quantize(Decimal(".1"), rounding=ROUND_HALF_UP)
        print(f"{label:34} {k:3d}/{n:3d}   {percent:5.1f}%    [{100*low:.1f}, {100*high:.1f}]")
