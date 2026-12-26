"""The two checks of the nine cards that are described in PROTOCOL.md.

    python check.py data.csv rng_sequences.csv      https://osf.io/xwzup and https://osf.io/nyxqg"""
import csv
import json
import os
import sys

import numpy as np

from people import people

ROUND = 20


def rounds(P, cards):
    """For every round (a row of P) and every number in it: the place of its card. Every round starts with the cards in order."""
    r = np.zeros(P.shape, np.int8)
    for i, said in enumerate(P):
        row = list(range(1, cards + 1))
        for t, d in enumerate(said):
            r[i, t] = row.index(d) + 1
            row.remove(d)
            row.append(d)
    return r


def result(place, k):
    x = (place <= k).sum(1)
    return dict(rounds=len(x), ours=float(x.mean() / ROUND), won=int((2 * x > ROUND).sum()), even=int((2 * x == ROUND).sum()), lost=int((2 * x < ROUND).sum()))


def show(name, e):
    print(f"{name}: ours {e['ours']:.1%} of the numbers | rounds won {e['won']} of {e['rounds']} ({e['won'] / e['rounds']:.1%}), even {e['even']}, lost {e['lost']}")


if __name__ == "__main__":
    out = {}
    P = people(sys.argv[1])[:, :ROUND]
    place, order = rounds(P, 9), np.random.default_rng(2).permutation(len(P))
    one, two = order[:len(P) // 2], order[len(P) // 2:]
    print("1. the 835, choosing on one half")
    choice = {k: result(place[one], k) for k in (1, 2, 3, 4)}
    for k, e in choice.items():
        show(f"   {k} of 9 cards", e)
    k = max(choice, key=lambda k: choice[k]["won"])
    out["other half"] = dict(result(place[two], k), cards=k)
    show(f"   the other half with {k}", out["other half"])

    print("2. other people, 1 to 10")
    who = {}
    with open(sys.argv[2], encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r["range"] == "1-10":
                who.setdefault(r["participant"], []).append((int(r["position"]), int(r["number"])))
    who = {p: [n for _, n in sorted(v)] for p, v in who.items()}
    print("  ", len(who), "people, numbers per person:", sorted({len(v) for v in who.values()}))
    first = np.array([v[:ROUND] for v in who.values() if len(v) >= ROUND])
    every = np.array([v[i:i + ROUND] for v in who.values() for i in range(0, len(v) - ROUND + 1, ROUND)])
    out["ten cards, first round"], out["ten cards, all rounds"] = result(rounds(first, 10), 4), result(rounds(every, 10), 4)
    show("   first round of each person, 4 of 10 cards", out["ten cards, first round"])
    show("   all rounds", out["ten cards, all rounds"])
    r = rounds(first, 10)
    out["ten cards, places"] = [float((r == c).mean()) for c in range(1, 11)]
    print("   which card gets called, front to end, in %:", "  ".join(f"{100 * x:.1f}" for x in out["ten cards, places"]))
    os.makedirs("results", exist_ok=True)
    with open("results/check.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
