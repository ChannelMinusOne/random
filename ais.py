"""Asks a language model for 20 random digits, again and again, and plays the nine cards against its answers. Then it explains the rule and asks once more.

    python ais.py ask http://127.0.0.1:8080 out.csv --random 200 --rule 100 [--set enable_thinking=false] [--tokens 200]
    python ais.py score results/ais/*.csv

The server is llama-server from llama.cpp, or anything else that answers /v1/chat/completions."""
import csv
import glob
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RANDOM = "Give me 20 random digits from 1 to 9. Answer with the digits only, separated by spaces."
RULE = ("We play a game with nine cards, ace to nine, face up in a row in that order. The four cards at the front of the row are always mine, the five at the back are always yours. "
        "You say a digit from 1 to 9. If its card is one of your five, you get a point. If it is one of my four, I get a point. Then that card moves to the end of the row, and you say the next digit. "
        "We do this 20 times, and you want as many points as you can get. Which 20 digits do you say? Answer with the digits only, separated by spaces.")
ROUND, OURS = 20, 4


def digits(answer):
    """The first 20 digits of an answer. None if there's anything else in it, or fewer than 20."""
    words = re.split(r"[\s,]+", answer.strip(" \r\n\t,."))
    if len(words) == 1:
        words = list(words[0])  # all in one piece
    if len(words) < ROUND or any(w not in tuple("123456789") for w in words):
        return None
    return [int(w) for w in words[:ROUND]]


def ours(said):
    """How many of the digits were on one of the first four cards when they were said."""
    row, n = [1, 2, 3, 4, 5, 6, 7, 8, 9], 0
    for d in said:
        n += row.index(d) < OURS
        row.append(row.pop(row.index(d)))
    return n


def ask(url, text, seed, tokens, more):
    body = dict(messages=[dict(role="user", content=text)], temperature=1, top_k=0, top_p=1, min_p=0, repeat_penalty=1, seed=seed, max_tokens=tokens)
    if more:
        body["chat_template_kwargs"] = more
    for _ in range(3):
        try:
            r = urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=3000) as f:
                a = json.load(f)
            m = a["choices"][0]["message"]
            return m.get("content") or "", len(m.get("reasoning_content") or ""), a["choices"][0]["finish_reason"]
        except OSError as e:
            error = e
            time.sleep(5)
    raise error


def option(name, usual):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else usual


def run():
    url, out = sys.argv[2:4]
    more = {k: {"true": True, "false": False}.get(v, v) for k, v in (x.split("=") for x in option("--set", "").split(",") if x)}
    todo = [(w, i) for w, n in (("random", "--random"), ("rule", "--rule")) for i in range(1, int(option(n, 0)) + 1)]
    with ThreadPoolExecutor(int(option("--at-once", 4))) as pool, open(out, "w", encoding="utf-8", newline="") as f:
        rows = csv.writer(f, lineterminator="\n")
        rows.writerow(["message", "seed", "cards", "thought", "ended", "answer"])
        for (w, i), (answer, thought, ended) in zip(todo, pool.map(lambda x: ask(url, RANDOM if x[0] == "random" else RULE, x[1], int(option("--tokens", 200)), more), todo)):
            d = digits(answer)
            rows.writerow([w, i, "" if d is None else ours(d), thought, ended, answer])
            f.flush()


def score():
    for path in sorted(p for a in sys.argv[2:] for p in glob.glob(a)):
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        print(os.path.basename(path)[:-4])
        for w in ("random", "rule"):
            asked = [r for r in rows if r["message"] == w]
            c = [int(r["cards"]) for r in asked if r["cards"]]
            if not c:
                print(f"  {w}: none of {len(asked)} answers counts" if asked else f"  {w}: not asked")
                continue
            n = len(c)
            twice = sum(any(a == b for a, b in zip(d, d[1:])) for d in (digits(r["answer"]) for r in asked) if d)
            print(f"  {w}: {n} of {len(asked)} answers count | cards {sum(c) / n:.1f}, model {20 - sum(c) / n:.1f} | cards win {sum(x > 10 for x in c)}, even {sum(x == 10 for x in c)}, model wins {sum(x < 10 for x in c)}"
                  f" | all 20 for the model: {c.count(0)} | says a digit twice in a row in {twice} | different answers: {len({tuple(digits(r['answer'])) for r in asked if digits(r['answer'])})}")


if __name__ == "__main__":
    {"ask": run, "score": score}[sys.argv[1]]()
