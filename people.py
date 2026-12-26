"""How well does a small net guess the "random" digits of people it has never seen? The rules are in PROTOCOL.md.

    python people.py data.csv                       the main measure and everything about people
    python people.py data.csv --sees 8              the same, looking back 8 digits
    python people.py data.csv --chance true.csv     the control: digits from atmospheric noise
    python people.py data.csv --rules               rules without a net
    python people.py data.csv --page 6 net.bin      the net on the page: everyone's digits, 6 passes

data.csv and true_random_sequences.csv are at https://osf.io/xwzup (Angelike and Musch, 2024, CC BY 4.0)."""
import argparse
import csv
import ctypes
import json
import os
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # before numpy; the same seed gives the same net only with the same threads
import numpy as np

NEURONS, BATCH, RATE, GROUPS, PASSES, PATIENCE = 256, 1000, .002, 10, 60, 8


def people(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        rows = [r for r in csv.DictReader(f) if r["seriousness_check"] == "1"]
    return np.array([[int(c) for c in r["number_choices"].split(",")] for r in rows], np.int8)


def pasts(P, sees):
    """For every digit the `sees` digits before it, newest last. -1 where there is nothing yet."""
    wide = np.concatenate([np.full((len(P), sees), -1, np.int8), P], 1)
    return np.lib.stride_tricks.sliding_window_view(wide, sees, axis=1)[:, :-1].reshape(-1, sees)


F, B = np.ctypeslib.ndpointer(np.float32, flags="C"), np.ctypeslib.ndpointer(np.int8, flags="C")
FAST = None
for name in ("step.dll", "step.so"):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fast", name)
    if os.path.exists(path):  # the same sums in C, see fast/step.c
        FAST = ctypes.CDLL(path)
        FAST.say.argtypes = [ctypes.c_int, ctypes.c_int, B, F, F, F, F, F, F]
        FAST.learn.argtypes = [ctypes.c_int, ctypes.c_int, B, F, F, F, F, F, F, ctypes.c_void_p, ctypes.c_void_p, F, ctypes.c_float]


class Net:
    """The net of github.com/ChannelMinusOne/burnout. Empty places in its memory are zeros."""

    def __init__(self, seed, sees):
        r = np.random.default_rng(seed)
        self.sees, self.steps = sees, 0
        self.p = [(r.standard_normal((10 * sees, NEURONS)) / sees ** .5).astype(np.float32), np.zeros(NEURONS, np.float32),
                  np.zeros((NEURONS, 10), np.float32), np.zeros(10, np.float32)]
        self.m, self.v = [np.zeros_like(x) for x in self.p], [np.zeros_like(x) for x in self.p]
        self.room = np.zeros(sum(x.size for x in self.p), np.float32)

    def guess(self, x):
        if FAST:
            X, h, z = np.ascontiguousarray(x), np.empty((len(x), NEURONS), np.float32), np.empty((len(x), 10), np.float32)
            FAST.say(len(x), self.sees, X, *self.p, h, z)
        else:
            X = np.zeros((len(x), self.sees * 10), np.float32)
            row, place = np.nonzero(x >= 0)
            X[row, place * 10 + x[row, place]] = 1
            h = np.maximum(X @ self.p[0] + self.p[1], 0)
            z = h @ self.p[2] + self.p[3]
        z -= z.max(1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(1, keepdims=True), X, h

    def learn(self, chances, X, h, y):
        d = chances.copy()
        d[np.arange(len(y)), y] -= 1
        d /= len(y)
        self.steps += 1
        k = RATE * (1 - .999 ** self.steps) ** .5 / (1 - .9 ** self.steps)
        if FAST:
            four = ctypes.c_void_p * 4
            return FAST.learn(len(y), self.sees, X, h, d, *self.p, four(*[x.ctypes.data for x in self.m]), four(*[x.ctypes.data for x in self.v]), self.room, k)
        dh = (d @ self.p[2].T) * (h > 0)
        for p, m, v, g in zip(self.p, self.m, self.v, (X.T @ dh, dh.sum(0), h.T @ d, d.sum(0))):
            m += .1 * (g - m)
            v += .001 * (g * g - v)
            p -= k * m / (np.sqrt(v) + 1e-8)

    def all_chances(self, x):
        return np.concatenate([self.guess(x[i:i + 5000])[0] for i in range(0, len(x), 5000)])


def train(P, seed, sees, passes=None):
    """Learns from these people. Without `passes`, a tenth of them decides when to stop: the pass with the best log loss."""
    r = np.random.default_rng([seed, 7])
    order = r.permutation(len(P))
    held = order[:len(P) // 10] if passes is None else order[:0]
    x, y = pasts(P[order[len(held):]], sees), P[order[len(held):]].reshape(-1).astype(np.int64)
    hx, hy = pasts(P[held], sees), P[held].reshape(-1).astype(np.int64)
    net, best, kept, losses = Net(seed, sees), 9e9, None, []
    for n in range(passes or PASSES):
        mix = r.permutation(len(y))
        for i in range(0, len(y) - BATCH + 1, BATCH):
            b = mix[i:i + BATCH]
            net.learn(*net.guess(x[b]), y[b])
        if passes is None:
            losses.append(float(-np.log(net.all_chances(hx)[np.arange(len(hy)), hy] + 1e-12).mean()))
            if losses[-1] < best:
                best, kept = losses[-1], [p.copy() for p in net.p]
            elif len(losses) - 1 - int(np.argmin(losses)) >= PATIENCE:
                break
    if kept:
        net.p = kept
    return net, int(np.argmin(losses)) + 1 if losses else passes


def crossed(P, sees, seed=1):
    """Everyone's digits guessed by a net that never saw them. Returns where in the net's list of guesses each digit was (1: it said so), and its first guesses."""
    groups = np.array_split(np.random.default_rng(seed).permutation(len(P)), GROUPS)
    said, place, stops = np.zeros_like(P), np.zeros_like(P), []
    for g, mine in enumerate(groups):
        others = np.concatenate([x for i, x in enumerate(groups) if i != g])
        net, stop = train(P[others], seed * 100 + g, sees)
        c, y = net.all_chances(pasts(P[mine], sees)), P[mine].reshape(-1)
        said[mine] = c.argmax(1).reshape(len(mine), -1)
        place[mine] = 1 + (c > c[np.arange(len(y)), y][:, None]).sum(1).reshape(len(mine), -1)
        stops.append(stop)
        print(f"  group {g + 1}: {(said[mine] == P[mine]).mean():.3%} right, best after {stop} passes", flush=True)
    return place, said, stops


def rules(P, seed=1):
    n, T = P.shape
    longest = np.zeros_like(P)  # the digit that hasn't come for the longest time; never yet counts as longest, then the smaller one
    for i in range(n):
        last = np.full(10, -1)
        last[0] = 999
        for t in range(T):
            longest[i, t] = last.argmin()
            last[P[i, t]] = t
    next_one = np.concatenate([np.ones((n, 1), np.int8), P[:, :-1] % 9 + 1], 1)
    table = np.zeros_like(P)
    groups = np.array_split(np.random.default_rng(seed).permutation(n), GROUPS)
    for g, mine in enumerate(groups):
        others = P[np.concatenate([x for i, x in enumerate(groups) if i != g])]
        c = np.zeros((10, 10), np.int64)
        np.add.at(c, (np.concatenate([np.zeros((len(others), 1), np.int8), others[:, :-1]], 1).reshape(-1), others.reshape(-1)), 1)
        table[mine] = c.argmax(1)[np.concatenate([np.zeros((len(mine), 1), np.int8), P[mine][:, :-1]], 1)]
    return {"longest missing": longest == P, "last plus one": next_one == P, "which follows which": table == P}


def report(ok, name):
    each, r = ok.mean(1), np.random.default_rng(1)
    again = np.array([each[r.integers(0, len(each), len(each))].mean() for _ in range(10000)])
    return dict(name=name, right=float(ok.mean()), low=float(np.quantile(again, .025)), high=float(np.quantile(again, .975)), people=len(each),
                above_chance=int((ok.sum(1) > 200 / 9).sum()), clearly=int((ok.sum(1) >= 34).sum()), easiest=int(ok.sum(1).max()), hardest=int(ok.sum(1).min()),
                by_twenty=[float(ok[:, i:i + 20].mean()) for i in range(0, ok.shape[1], 20)])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("data")
    a.add_argument("--sees", type=int, default=24)
    a.add_argument("--chance")
    a.add_argument("--rules", action="store_true")
    a.add_argument("--page", nargs=2, metavar=("PASSES", "FILE"))
    a.add_argument("--out", default="results")
    o = a.parse_args()
    P, t = people(o.data), time.time()
    print(f"{len(P)} people, {P.size:,} digits")
    if o.page:
        net, _ = train(P, 1, o.sees, int(o.page[0]))
        np.concatenate([x.reshape(-1) for x in net.p]).astype("<f2").tofile(o.page[1])
        raise SystemExit(f"{o.page[1]}: {sum(x.size for x in net.p):,} numbers, two bytes each | {time.time() - t:.0f} s")
    os.makedirs(o.out, exist_ok=True)
    if o.rules:
        R = [report(ok, k) for k, ok in rules(P).items()]
        name = "rules"
    else:
        if o.chance:
            with open(o.chance, encoding="utf-8", errors="replace") as f:
                P = np.array([[int(c) for c in line] for line in list(csv.reader(f))[1:]], np.int8)[:len(P)]
            print(f"control: {len(P)} sequences of {P.shape[1]} digits")
        place, said, stops = crossed(P, o.sees)
        ok = said == P
        name = "chance" if o.chance else f"sees-{o.sees}"
        R = [dict(report(ok, name), stops=stops, places=[float((place == k).mean()) for k in range(1, 11)])]
        np.savez_compressed(f"{o.out}/{name}.npz", right=ok, said=said, place=place)
    with open(f"{o.out}/{name}.json", "w", encoding="utf-8") as f:
        json.dump(R, f, indent=1)
    for x in R:
        print(f"{x['name']}: {x['right']:.3%} right ({x['low']:.2%} to {x['high']:.2%}), {x['above_chance']} of {x['people']} above chance, "
              f"{x['clearly']} clearly, easiest {x['easiest']}, hardest {x['hardest']} of 200 | {time.time() - t:.0f} s")
