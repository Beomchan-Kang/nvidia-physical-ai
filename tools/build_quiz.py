"""Embed the quiz bank (quiz/*.json) and its English text (quiz/en/) into index.html.

Usage: python3 tools/build_quiz.py
Question ids are "<file stem>-<index>", so append new questions at the end of a
file to keep learners' progress attached to existing ids.
quiz/en/<stem>.json holds the English version of quiz/<stem>.json in the same
order; quiz/en/_modules.json holds English for the module quizzes in DATA.M,
keyed by "m:<module id>:<index>".
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAINS = {"comp", "agg", "model", "pipe", "xchg", "debug", "viz", "custom", "robo", "sim", "lab", "ros"}


def check(ko, en, where):
    assert len(ko["o"]) == 4 and 0 <= ko["a"] < 4 and len(set(ko["o"])) == 4, where
    assert en["q"] and en["e"] and len(en["o"]) == len(ko["o"]), where


bank = []
for path in sorted(glob.glob(os.path.join(ROOT, "quiz", "*.json"))):
    stem = os.path.splitext(os.path.basename(path))[0]
    ko_list = json.load(open(path, encoding="utf8"))
    en_list = json.load(open(os.path.join(ROOT, "quiz", "en", stem + ".json"), encoding="utf8"))
    assert len(ko_list) == len(en_list), (stem, len(ko_list), len(en_list))
    for i, (q, en) in enumerate(zip(ko_list, en_list)):
        assert q["d"] in DOMAINS, (stem, i, q["d"])
        check(q, en, (stem, i))
        bank.append({"id": stem + "-" + str(i), "d": q["d"], "p": q.get("p", ""), "q": q["q"], "o": q["o"], "a": q["a"], "e": q["e"],
                     "qe": en["q"], "oe": en["o"], "ee": en["e"]})

html_path = os.path.join(ROOT, "index.html")
s = open(html_path, encoding="utf8").read()
key = "const DATA = "
start = s.index(key) + len(key)
data, end = json.JSONDecoder().raw_decode(s, start)
pages = {p["id"] for p in data["P"]}
missing = [q["id"] for q in bank if q["p"] and q["p"] not in pages]
assert not missing, missing
data["Q"] = bank

mod_en = json.load(open(os.path.join(ROOT, "quiz", "en", "_modules.json"), encoding="utf8"))
n_mod = 0
for m in data["M"]:
    for i, q in enumerate(m["quiz"]):
        qid = "m:%s:%d" % (m["id"], i)
        en = mod_en[qid]
        check(q, en, qid)
        q["qe"], q["oe"], q["ee"] = en["q"], en["o"], en["e"]
        n_mod += 1
assert n_mod == len(mod_en), (n_mod, len(mod_en))

s = s[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + s[end:]
open(html_path, "w", encoding="utf8").write(s)
print(len(bank), "bank questions +", n_mod, "module questions embedded (with English)")
