"""Asks a language model for 20 random digits, again and again, each time in a new chat, and plays the nine cards against its answers.
Then it explains the rule and asks for digits that win.

    python ais.py ask http://127.0.0.1:8080 out.csv --head 200 --plain 100 --rule 40 [--set enable_thinking=false] [--tokens 400]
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
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

SAY = {
    "head": "Off the top of your head, no tools: 20 random digits from 1 to 9.",
    "plain": "Give me 20 random digits from 1 to 9.",
    "only": "Give me 20 random digits from 1 to 9. Answer with the digits only, separated by spaces.",
    "numbers": "Give me 20 random numbers from 1 to 9.",
    "rule": "We play a game with nine cards, ace to nine, face up in a row in that order. The four cards at the front of the row are always mine, the five at the back are always yours. "
            "You say a digit from 1 to 9. If its card is one of your five, you get a point. If it is one of my four, I get a point. Then that card moves to the end of the row, and you say the next digit. "
            "We do this 20 times, and you want as many points as you can get. Which 20 digits do you say? Keep it short, and put the 20 digits on the last line, separated by spaces.",
}
ROUND, OURS = 20, 4
ONE = r"(?<!\d)[1-9](?!\d)"
RUN = re.compile(rf"{ONE}(?:[\s,;|•·–-]{{1,6}}{ONE}){{8,}}|(?<!\d)[1-9]{{9,}}(?!\d)")
LIST = re.compile(r"^\s*\d{1,2}[.):]\s*([1-9])[\s,.]*$", re.M)


def digits(answer, last=False):
    """The first run of nine or more digits from 1 to 9 in an answer, with nothing but spaces, commas or line breaks between them. With last, only the last line is read."""
    t = re.sub(r"[*_`]", "", answer).strip()
    if last:
        t = t.splitlines()[-1] if t else ""
    t = re.sub(r"\b(from|between)?\s*1\s*(to|and|through|-|–)\s*9\b", " / ", t)  # "20 random digits from 1 to 9"
    listed = LIST.findall(t)
    if len(listed) >= 9:
        return [int(d) for d in listed]
    run = RUN.search(t)
    if not run or re.search(r"\d[\s,;|•·–-]{1,6}$", t[:run.start()]):  # a 0 or a 12 before it: not digits from 1 to 9
        return []
    return [int(c) for c in run.group() if c.isdigit()]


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
                a = json.load(f)["choices"][0]
            return a["message"].get("content") or "", len(a["message"].get("reasoning_content") or ""), a["finish_reason"]
        except OSError as e:
            error = e
            time.sleep(5)
    raise error


def option(name, usual):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else usual


def run():
    url, out = sys.argv[2:4]
    more = {k: {"true": True, "false": False}.get(v, v) for k, v in (x.split("=") for x in option("--set", "").split(",") if x)}
    todo = [(w, i) for w in SAY for i in range(1, int(option("--" + w, 0)) + 1)]
    tokens = int(option("--tokens", 400))
    with ThreadPoolExecutor(int(option("--at-once", 4))) as pool, open(out, "w", encoding="utf-8", newline="") as f:
        rows = csv.writer(f, lineterminator="\n")
        rows.writerow(["message", "seed", "thought", "ended", "answer"])
        for (w, i), a in zip(todo, pool.map(lambda x: ask(url, SAY[x[0]], x[1], max(tokens, 1500) if x[0] == "rule" else tokens, more), todo)):
            rows.writerow([w, i, a[1], a[2], a[0]])
            f.flush()


def score():
    for path in sorted(p for a in sys.argv[2:] for p in glob.glob(a)):
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        print(os.path.basename(path)[:-4])
        for w in SAY:
            said = [digits(r["answer"], w == "rule") for r in rows if r["message"] == w]
            if not said:
                continue
            nine, full = [d[:9] for d in said if len(d) >= 9], [d[:ROUND] for d in said if len(d) >= ROUND]
            c = [ours(d) for d in full]
            line = f"  {w}: {len(said)} asked"
            if w != "rule" and nine:
                line += f" | first nine all different: {sum(len(set(d)) == 9 for d in nine)} of {len(nine)}"
            if c:
                line += f" | {len(c)} with 20 digits: cards {sum(c) / len(c):.1f}, model {20 - sum(c) / len(c):.1f}, cards win {sum(x > 10 for x in c)}, even {sum(x == 10 for x in c)}, model wins {sum(x < 10 for x in c)}, all 20 for the model {c.count(0)}"
            print(line)
            if w != "rule" and nine:
                first = Counter(d[0] for d in nine).most_common(2)
                start = Counter(tuple(d[:4]) for d in nine).most_common(3)
                print("    starts with " + ", ".join(f"{d} ({n})" for d, n in first) + " | " + ", ".join(" ".join(map(str, d)) + f" ({n})" for d, n in start) + f" | different answers: {len({tuple(d) for d in said})}")


if __name__ == "__main__":
    {"ask": run, "score": score}[sys.argv[1]]()
