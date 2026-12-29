"""Embed the NCA-OpenUSD track (study guide v0.4 summary + 24 practice questions) into index.html.
Idempotent: removes earlier nca pages/modules before inserting. Run: python3 tools/build_nca.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "nca"))
import content_a, content_b, content_c, practice, generated

HTML = os.path.join(ROOT, "index.html")
s = open(HTML, encoding="utf8").read()
i = s.index("const DATA = ") + len("const DATA = ")
D, end = json.JSONDecoder().raw_decode(s, i)

def build_page(spec):
    en, ko, n = {}, {}, [0]
    def sid(e, k):
        n[0] += 1; key = "s%d" % n[0]; en[key] = e; ko[key] = k; return key
    def sents(pairs): return [sid(e, k) for e, k in pairs]
    bs = []
    for b in spec["blocks"]:
        t = b[0]
        if t in ("h1", "h2", "h3"):
            bs.append({"t": "h", "l": int(t[1]), "s": [sid(b[1], b[2])]})
        elif t == "p":
            bs.append({"t": "p", "s": sents(b[1])})
        elif t in ("ul", "ol"):
            bs.append({"t": t, "items": [{"s": [sid(e, k)], "b": []} for e, k in b[1]]})
        elif t == "note":
            bs.append({"t": "adm", "k": "note", "title": [], "b": [{"t": "p", "s": sents(b[1])}]})
        elif t == "code":
            bs.append({"t": "code", "lang": b[1], "code": b[2]})
        elif t == "table":
            head, rows = b[1], b[2]
            def cell(c):
                if len(c) == 1: c = (c[0], c[0])
                return [sid(c[0], c[1])]
            bs.append({"t": "table", "rows": [[cell(c) for c in head]] + [[cell(c) for c in r] for r in rows]})
        elif t == "check":
            _, code, qe, qk, ae, ak = b
            bs.append({"t": "adm", "k": "check", "title": [sid("Check " + code, "확인 문제 " + code)],
                       "b": [{"t": "p", "s": [sid(qe, qk)]},
                             {"t": "drop", "s": [sid("Expected answer", "모범 답안 보기")], "b": [{"t": "p", "s": [sid(ae, ak)]}]}]})
        else:
            raise ValueError(t)
    return {"id": spec["id"], "path": "nca/" + spec["id"], "url": spec["url"], "m": spec["m"], "b": bs, "en": en, "ko": ko, "o": []}

mods = content_a.MODULES + content_b.MODULES + content_c.MODULES
pages = content_a.PAGES + content_b.PAGES + content_c.PAGES
ids = [p["id"] for p in pages]
assert len(ids) == len(set(ids))
T = D["T"]
D["P"] = [p for p in D["P"] if not p["id"].startswith("n")] + [build_page(p) for p in pages]
M = [m for m in D["M"] if m.get("prod") != "nca"]
for m in mods:
    keys = [k for k in m["keys"] if k in T]
    M.append({"id": m["id"], "prod": "nca", "ko": m["ko"], "en": m["en"], "lvl": m["lvl"], "sum": m["sum"], "keys": keys,
              "quiz": [], "pages": [p["id"] for p in pages if p["m"] == m["id"]]})
D["M"] = M

# practice questions -> DATA.NQ ; related lesson page per question
REL = ["n101", "n102", "n103", "n104", "n202", "n204", "n206", "n207", "n205", "n304", "n303", "n307",
       "n403", "n402", "n406", "n407", "n501", "n405", "n105", "n102", "n502", "n106", "n503", "n404"]
NQ = []
for k, p in enumerate(practice.P):
    num = "P%02d" % (k + 1)
    NQ.append({"id": "nca:" + num, "n": num, "p": REL[k], "d": "nca", "fx": 1,
               "t": p["t"][1], "te": p["t"][0],
               "q": p["q"][1], "qe": p["q"][0],
               "o": [o[1] for o in p["o"]], "oe": [o[0] for o in p["o"]], "a": p["a"],
               "e": p["r"][p["a"]][1], "ee": p["r"][p["a"]][0],
               "r": [r[1] for r in p["r"]], "re": [r[0] for r in p["r"]],
               "rv": p["rev"][1], "rve": p["rev"][0]})
D["NQ"] = NQ

# app-authored extra questions -> DATA.NX
TP = {"S1": "n501", "S2": "n502", "S3": "n503"}
NX = []
for k, x in enumerate(generated.X):
    tk = x["task"]; pid = TP.get(tk) or "n%s0%s" % tuple(tk.split("."))
    assert pid in ids, pid
    NX.append({"id": "ncx:X%02d" % (k + 1), "n": "X%02d" % (k + 1), "tk": tk, "p": pid, "d": "ncx", "fx": 1, "g": 1,
               "t": x["t"][1], "te": x["t"][0], "q": x["q"][1], "qe": x["q"][0],
               "o": [o[1] for o in x["o"]], "oe": [o[0] for o in x["o"]], "a": x["a"],
               "e": x["r"][x["a"]][1], "ee": x["r"][x["a"]][0],
               "r": [r[1] for r in x["r"]], "re": [r[0] for r in x["r"]],
               "rv": "앱에서 추가 생성한 문제 · 과제 " + tk, "rve": "App-generated question · task " + tk})
D["NX"] = NX

out = s[:i] + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + s[end:]
open(HTML, "w", encoding="utf8").write(out)
print(len(pages), "NCA pages,", len(mods), "modules,", len(NQ), "practice +", len(NX), "generated questions embedded")
missing = [k for m in mods for k in m["keys"] if k not in T]
if missing: print("term keys not in glossary (dropped):", sorted(set(missing)))
