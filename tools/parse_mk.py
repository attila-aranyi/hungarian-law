#!/usr/bin/env python3
"""Parse an act as promulgated in the Magyar Közlöny (official PDF) into structure + references.

  python3 -I tools/parse_mk.py ACT.json            # ACT.json: see acts/*.json

Needs `pdftotext` (poppler-utils). Output: results/<name>.json.

Structure: könyv, rész, cím, fejezet and § (szakasz), each § with its bekezdések, pontok and
alpontok (encoded "2", "2.a", "2.a.ab"). Markers are recognised only in sequence ((1), (2),
...; a), b), ...), so a wrapped line that starts with "a) pontja" is not taken for a pont.

References in the text of each § (a heuristic; every reported fault is checked by hand):
  - explicit to the same act: "12. §", "12/A. §", "12. § (2) bekezdés b) pont ba) alpont",
    "12–14. §", "12. és 13. §", "a 12. §-ban";
  - explicit to the Ptk.: "6:8. §" (book:number form) in an act other than the Ptk.;
  - relative: "(2) bekezdés", "(2) bekezdés a) pont" with no § before it: the citing § itself.
A § citation is taken to cite another act (and is skipped) when the words just before it
name one: "... törvény", "... rendelet", an abbreviation such as "Be." or "Vht.", "cikk".
§§ whose text amends another act ("helyébe ... lép", "kiegészül", "hatályát veszti") are
skipped entirely, as in lean-dutch-law: their references point into the amended act.
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORD = ("ELSŐ|MÁSODIK|HARMADIK|NEGYEDIK|ÖTÖDIK|HATODIK|HETEDIK|NYOLCADIK|KILENCEDIK|TIZEDIK|"
       "TIZENEGYEDIK|TIZENKETTEDIK|TIZENHARMADIK|TIZENNEGYEDIK|ÁLTALÁNOS|KÜLÖNÖS|ZÁRÓ")
FIX = str.maketrans({"õ": "ő", "û": "ű", "Õ": "Ő", "Û": "Ű", "\t": "    "})
NUM = r"(\d+(?::\d+)?(?:/[A-Z])?)"
SEC = re.compile(r"^ {0,3}" + NUM + r"\. §\s*(.*)$")
CONT = [("könyv", re.compile(r"^\s+(" + ORD + r") KÖNYV\s*$")),
        ("rész", re.compile(r"^\s+(" + ORD + r") RÉSZ\s*$")),
        ("cím", re.compile(r"^\s+([IVXLC]+)\. CÍM\s*$")),
        ("fejezet", re.compile(r"^\s+([IVXLC]+)\. FEJEZET\s*$", re.I))]
ORDER = [k for k, _ in CONT]
PAGEHDR = re.compile(r"M A G Y A R\s+K Ö Z L Ö N Y")
BEK = re.compile(r"^ {0,14}\((\d+)([a-z]?)\)\s+(.*)$")
PONT = re.compile(r"^ {0,22}([a-z])([a-z]?)\)\s+(.*)$")
NPONT = re.compile(r"^ {0,22}(\d+)\.\s+(?!§)(.*)$")
AMEND = re.compile(r"helyébe a következő|szövegrész lép|helyébe .{0,40}lép\b|kiegészül|hatályát veszti|"
                   r"hatályon kívül helyez|módosul|szöveg lép")
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def text_lines(pdf):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], check=True, capture_output=True,
                         text=True).stdout.translate(FIX)
    return [l.replace("\f", "") for l in txt.split("\n") if not PAGEHDR.search(l)]


def parse(pdf, title_marker):
    L = text_lines(pdf)
    start = next(i for i, l in enumerate(L) if title_marker in l)
    nodes, secs, cur, sec = [], [], {k: None for k in ORDER}, None

    def add_sub(key):
        nodes[sec["node"]]["subs"].append(key)

    def take_marker(l):
        """Handle a bekezdés/pont/alpont marker at the start of l; return the rest or None."""
        m = BEK.match(l)
        if m:
            n, suf = int(m.group(1)), m.group(2)
            if (suf and n == sec["bn"]) or (not suf and n == sec["bn"] + 1):
                sec["bn"], sec["bek"] = n, m.group(1) + suf
                sec["p"], sec["ap"], sec["np"] = None, None, 0
                add_sub(sec["bek"])
                return m.group(3)
        m = NPONT.match(l)
        if m and int(m.group(1)) == sec["np"] + 1 and (sec["np"] or sec["p"] is None):
            sec["np"] = int(m.group(1))
            sec["p"], sec["ap"] = None, None
            add_sub((sec["bek"] + "." if sec["bek"] else "") + m.group(1))
            return m.group(1) + ". " + m.group(2)
        m = PONT.match(l)
        if m:
            a, b = m.group(1), m.group(2)
            pre = sec["bek"] + "." if sec["bek"] else ""
            if sec["np"]:
                pre += str(sec["np"]) + "."
            if not b and a == LETTERS[LETTERS.index(sec["p"]) + 1 if sec["p"] else 0]:
                sec["p"], sec["ap"] = a, None
                add_sub(pre + a)
                return a + ") " + m.group(3)
            if b and sec["p"] == a and b == LETTERS[LETTERS.index(sec["ap"]) + 1 if sec["ap"] else 0]:
                sec["ap"] = b
                add_sub(pre + a + "." + a + b)
                return a + b + ") " + m.group(3)
        return None

    for l in L[start:]:
        if re.search(r"\bs\. k\.,", l):
            break
        if re.match(r"^\s*\* A törvényt", l):
            continue
        hit = False
        for kind, rx in CONT:
            m = rx.match(l)
            if m:
                i = ORDER.index(kind)
                parent = next((cur[k] for k in reversed(ORDER[:i]) if cur[k] is not None), None)
                nodes.append({"kind": kind, "nr": m.group(1).upper(), "parent": parent, "subs": []})
                cur[kind] = len(nodes) - 1
                for k in ORDER[i + 1:]:
                    cur[k] = None
                sec, hit = None, True
                break
        if hit:
            continue
        m = SEC.match(l)
        if m:
            parent = next((cur[k] for k in reversed(ORDER) if cur[k] is not None), None)
            nodes.append({"kind": "szakasz", "nr": m.group(1), "parent": parent, "subs": []})
            sec = {"node": len(nodes) - 1, "nr": m.group(1), "text": [], "bek": None, "bn": 0, "p": None, "ap": None, "np": 0}
            secs.append(sec)
            rest = re.sub(r"^\[[^\]]*\]?\s*", "", m.group(2))
            if rest.strip():
                r = take_marker(" " + rest.strip())
                sec["text"].append(r if r is not None else rest.strip())
            continue
        if sec is None or not l.strip():
            continue
        r = take_marker(l)
        if r is not None:
            sec["text"].append(r)
        elif not re.match(r"^\s*\[[^\]]*\]\s*$", l):
            sec["text"].append(l.strip())
    return nodes, secs


LIST = r"(?:,|\s+és|\s+vagy|\s+illetve)?\s*"
BEKS = r"((?:\s*\(\d+[a-z]?\)(?:\s*[–-]\s*\(\d+[a-z]?\))?" + LIST + r")+bekezdés\w*)?"
NPONTS = r"((?:\s*\d+\.(?:\s*[–-]\s*\d+\.)?" + LIST + r")+pont\w*)?"
PONTS = r"((?:\s*[a-z]\)(?:\s*[–-]\s*[a-z]\))?" + LIST + r")+pont\w*)?"
APS = r"((?:\s*[a-z]{1,2}\)(?:\s*[–-]\s*[a-z]{1,2}\))?" + LIST + r")+alpont\w*)?"
NUMNC = NUM.replace("(", "(?:", 1)
SECS = NUM + r"((?:\.?\s*(?:[–-]|,|\s+és|\s+vagy|\s+illetve)\s*" + NUMNC + r")*)\.\s*§(?:-\w+)?"
EXPL = re.compile(SECS + BEKS + NPONTS + PONTS + APS)
REL = re.compile(r"(?<![§\w)])\s*" + BEKS[:-1] + NPONTS + PONTS + APS)
OTHER_ACT = re.compile(r"(törvény\w*|rendelet\w*|irányelv\w*|cikk\w*|[A-ZÁÉÍÓÖŐÚÜŰ][\wáéíóöőúüű]{0,7}\.)\s*$")


def expand(first, rest):
    """'12', '–14' or ' és 13' tails -> list of § numbers."""
    out = [first]
    for sep, n in re.findall(r"([–-]|,|és|vagy|illetve)\s*" + NUM, rest or ""):
        if sep in "–-" and re.fullmatch(r"\d+", out[-1]) and re.fullmatch(r"\d+", n) and int(n) - int(out[-1]) < 50:
            out += [str(i) for i in range(int(out[-1]) + 1, int(n) + 1)]
        else:
            out.append(n)
    return out


def items(s, rx):
    out = []
    for a, b in re.findall(rx, s or ""):
        out.append((a, b))
    return out


def bek_list(s):
    out = []
    for a, b in re.findall(r"\((\d+[a-z]?)\)(?:\s*[–-]\s*\((\d+[a-z]?)\))?", s or ""):
        if b and a.isdigit() and b.isdigit():
            out += [str(i) for i in range(int(a), int(b) + 1)]
        else:
            out += [a] + ([b] if b else [])
    return out


def letter_list(s, w):
    out = []
    for a, b in re.findall(r"(?<![a-z])([a-z]{%d})\)(?:\s*[–-]\s*([a-z]{%d})\))?" % (w, w), s or ""):
        if b:
            out += [a[:-1] + c for c in LETTERS[LETTERS.index(a[-1]):LETTERS.index(b[-1]) + 1]]
        else:
            out.append(a)
    return out


def num_list(s):
    out = []
    for a, b in re.findall(r"(\d+)\.(?:\s*[–-]\s*(\d+)\.)?", s or ""):
        out += [str(i) for i in range(int(a), int(b) + 1)] if b else [a]
    return out


def subs_of(beks, nps, ponts, aps):
    if not beks:
        beks = [""]
    if nps:
        # "(1) bekezdés 11. pont b) alpont": numbered points, letters below them
        out = []
        for b in beks:
            pre = b + "." if b else ""
            for n in nps:
                if aps and len(nps) == 1:
                    out += [pre + n + "." + a for a in aps]
                else:
                    out.append(pre + n)
        return out
    out = []
    for b in beks:
        pre = b + "." if b else ""
        if ponts and len(beks) == 1:
            for p in ponts:
                if aps and len(ponts) == 1:
                    out += [pre + p + "." + ap for ap in aps]
                else:
                    out.append(pre + p)
        else:
            out.append(b)
    return out


def refs(secs, is_ptk):
    out, skipped_amend, external = [], 0, 0
    for s in secs:
        text = re.sub(r"\s+", " ", " ".join(s["text"]))
        if AMEND.search(text) and "törvény" in text:
            skipped_amend += 1
            continue
        spans = []   # (start, end, act, targets) of explicit citations
        for m in EXPL.finditer(text):
            before = text[max(0, m.start() - 30):m.start()]
            targets = expand(m.group(1), m.group(2))
            aps = letter_list(m.group(6), 1) if m.group(4) else letter_list(m.group(6), 2)
            subs = subs_of(bek_list(m.group(3)), num_list(m.group(4)), letter_list(m.group(5), 1), aps)
            span_targets = []
            for t in targets:
                ptk = ":" in t
                if OTHER_ACT.search(before) and not (ptk and re.search(r"Ptk\.\s*$", before)):
                    external += 1
                    continue
                act = "self" if (ptk == is_ptk) else ("ptk" if ptk else None)
                if act is None:
                    external += 1
                    continue
                span_targets.append((act, t))
                for sub in subs:
                    out.append({"site": s["nr"], "act": act, "target": t, "sub": sub, "text": m.group(0).strip()})
            spans.append((m.start(), m.end(), span_targets))
        for m in REL.finditer(text):
            if any(a <= m.start(1) < b for a, b, _ in spans) or not m.group(1):
                continue
            before = text[max(0, m.start() - 30):m.start()]
            if re.search(r"§(?:-\w+)?\s*$", before) or OTHER_ACT.search(before):
                continue
            # "a 109. § (2) bekezdés a) pontja és a (3) bekezdés b) pontja": the second part
            # continues the explicit citation just before it.
            act, target, kind = "self", s["nr"], "rel: "
            prev = [sp for sp in spans if sp[1] <= m.start(1)]
            if prev and re.fullmatch(r"\s*(,|és|vagy|illetve|továbbá|valamint)?\s*(a|az)?\s*", text[prev[-1][1]:m.start(1)]):
                if len(prev[-1][2]) != 1:
                    continue
                (act, target), kind = prev[-1][2][0], "cont: "
            aps = letter_list(m.group(4), 1) if m.group(2) else letter_list(m.group(4), 2)
            for sub in subs_of(bek_list(m.group(1)), num_list(m.group(2)), letter_list(m.group(3), 1), aps):
                out.append({"site": s["nr"], "act": act, "target": target, "sub": sub, "text": kind + m.group(0).strip()})
    return out, skipped_amend, external


def main(spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    pdf = os.path.join(ROOT, ".cache", "mk", spec["pdf"])
    nodes, secs = parse(pdf, spec["title_marker"])
    rs, amend, ext = refs(secs, spec["name"] == "A2013_5")
    dst = os.path.join(ROOT, "results", spec["name"] + ".json")
    json.dump({"act": spec["act"], "nodes": nodes, "refs": rs, "amending_sections_skipped": amend,
               "citations_of_other_acts": ext}, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{spec['name']}: {len(nodes)} nodes, {len(secs)} §, {len(rs)} references "
          f"({sum(r['act'] == 'ptk' for r in rs)} to the Ptk.), {amend} amending § skipped, {ext} citations of other acts")


if __name__ == "__main__":
    main(sys.argv[1])
