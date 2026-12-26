"""Nine cards in a row, ace to nine. Whatever digit someone says, its card goes to the end of the row. So the front card is always the digit
that hasn't come for the longest. How often do people say one of the first cards?

    python cards.py data.csv true_random_sequences.csv"""
import csv
import json
import os
import sys

import numpy as np

from people import people


def places(P):
    """Where in the row each digit's card lay when it was said, 1 is the front. Moved around exactly as on a table."""
    r = np.zeros(P.shape, np.int8)
    for i, digits in enumerate(P):
        row = list(range(1, 10))
        for t, d in enumerate(digits):
            r[i, t] = row.index(d) + 1
            row.remove(d)
            row.append(d)
    return r


def sequences(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return np.array([[int(c) for c in line] for line in list(csv.reader(f))[1:]], np.int8)


if __name__ == "__main__":
    P, T = people(sys.argv[1]), sequences(sys.argv[2])
    a, b = places(P), places(T)
    out = {"people": len(P), "random_sequences": len(T), "places": {}, "rounds": []}
    print(f"{len(P)} people and {len(T)} sequences of true random digits, {P.shape[1]} digits each\n\nwhich card gets called, front to end, in %")
    for name, r in (("people", a), ("random", b)):
        out["places"][name] = [float((r == k).mean()) for k in range(1, 10)]
        print(f"  {name}: " + "  ".join(f"{100 * x:4.1f}" for x in out["places"][name]))
    print("\nyou take the first cards, they keep the rest. How often it's one of yours, and how many rounds you win (more than half the digits)")
    for k in (1, 2, 3, 4):
        for n in (20, 30, 50, 100, 200):
            x, y = (a[:, :n] <= k).sum(1), (b[:, :n] <= k).sum(1)
            e = dict(cards=k, digits=n, people=float(x.mean() / n), random=float(y.mean() / n), won_people=float((2 * x > n).mean()), won_random=float((2 * y > n).mean()),
                     even_people=float((2 * x == n).mean()), better_than_luck=float((9 * x > n * k).mean()))
            out["rounds"].append(e)
            print(f"  {k} card{'s' if k > 1 else ' '}, {n:3d} digits: people {e['people']:.1%}, random {e['random']:.1%} | rounds won: people {e['won_people']:.1%} (even {e['even_people']:.1%}), random {e['won_random']:.1%} | better than luck: {e['better_than_luck']:.1%}")
    out["first_20"] = np.bincount((a[:, :20] <= 4).sum(1), minlength=21).tolist()  # the page's crowd
    print("\nhow many of their first 20 digits were on the first four cards, from 0 to 20:", out["first_20"])
    os.makedirs("results", exist_ok=True)
    with open("results/cards.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
