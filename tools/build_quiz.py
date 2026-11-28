"""Embed the quiz bank (quiz/*.json) into index.html as DATA.Q.

Usage: python3 tools/build_quiz.py
Question ids are "<file stem>-<index>", so append new questions at the end of a
file to keep learners' progress attached to existing ids.
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAINS = {"comp", "agg", "model", "pipe", "xchg", "debug", "viz", "custom", "robo", "sim", "lab", "ros"}

bank = []
for path in sorted(glob.glob(os.path.join(ROOT, "quiz", "*.json"))):
    stem = os.path.splitext(os.path.basename(path))[0]
    for i, q in enumerate(json.load(open(path, encoding="utf8"))):
        assert q["d"] in DOMAINS, (stem, i, q["d"])
        assert len(q["o"]) == 4 and 0 <= q["a"] < 4 and len(set(q["o"])) == 4, (stem, i)
        bank.append({"id": stem + "-" + str(i), "d": q["d"], "p": q.get("p", ""), "q": q["q"], "o": q["o"], "a": q["a"], "e": q["e"]})

html_path = os.path.join(ROOT, "index.html")
s = open(html_path, encoding="utf8").read()
key = "const DATA = "
start = s.index(key) + len(key)
data, end = json.JSONDecoder().raw_decode(s, start)
pages = {p["id"] for p in data["P"]}
missing = [q["id"] for q in bank if q["p"] and q["p"] not in pages]
assert not missing, missing
data["Q"] = bank
s = s[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + s[end:]
open(html_path, "w", encoding="utf8").write(s)
print(len(bank), "questions embedded")
