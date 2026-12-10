#!/usr/bin/env python3
"""Check every citation of the Btk. (2012. évi C. törvény) in Magyar Közlöny issues.

  python3 -I tools/btk_citations.py DIR_OF_ISSUE_TEXTS results/btk-citations.json

Input: text of Magyar Közlöny issues (pdftotext -layout), named YYYY-MM-DD_NNN.txt.
Each "Btk." is attributed to the law named in the most recent "(a továbbiakban: Btk.)"
definition before it in the issue; only those defined as the 2012. évi C. törvény count.

The Btk. structure grows over time: the enacted text (results/A2012_100.json) plus every
§, bekezdés, pont and alpont added by a Btk. amendment published up to the citing issue.
Repeals are not applied, so this finds citations of provisions that never existed in the
Btk. up to that date; a citation of a repealed provision is not reported.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse_mk as P

FIX = str.maketrans({"õ": "ő", "û": "ű", "Õ": "Ő", "Û": "Ű", "\t": "    "})
ALIAS = re.compile(r"(\d{4}\. évi [IVXLCDM]+\. törvény)\s*\(a\s+továbbiakban:\s+Btk\.\)")
CITE = re.compile(r"Btk\.\s+" + P.SECS + P.BEKS + P.NPONTS + P.PONTS + P.APS)
NOQ = r"(?:(?!A\s+Btk\.)[^„”.;]|\.(?=\s*(?:§|\(|[a-z0-9]|Fejezet|FEJEZET|Cím|Alcím|Rész)))"
INSTR = re.compile(r"A\s+Btk\.\s+(" + NOQ + r"{0,200}?)(?:a következő|az alábbi)(" + NOQ + r"{0,120}?)"
                   r"(?:kiegészül\w*|egészül ki|szöveggel lép|rendelkezés\w* lép|helyébe)[^„”]{0,250}?„")
PAGEHDR = re.compile(r"M A G Y A R\s+K Ö Z L Ö N Y")


def load_text(path):
    lines = [l for l in open(path, encoding="utf-8").read().translate(FIX).split("\n") if not PAGEHDR.search(l)]
    return "\n".join(l.replace("\f", "") for l in lines)


def flatten(raw):
    """Collapse whitespace; also return, for each character of the result, its index in raw."""
    out, idx, prev_space = [], [], False
    for i, ch in enumerate(raw):
        if ch in " \n":
            if prev_space:
                continue
            out.append(" "); idx.append(i); prev_space = True
        else:
            out.append(ch); idx.append(i); prev_space = False
    return "".join(out), idx


def alias_at(text):
    """Sorted list of (position, act) for each Btk. alias definition."""
    return [(m.end(), m.group(1)) for m in ALIAS.finditer(re.sub(r"[ \n]+", " ", text))]


def quote_after(text, pos):
    end = text.find("”", pos)
    return text[pos:end] if end > 0 else ""


def parse_target(s):
    """'462. § (2) bekezdés f) pontja' -> ('462', '2', 'f') ; '140. §-a' -> ('140', None, None)."""
    m = re.search(P.NUM + r"\.\s*§", s)
    if not m:
        return None
    sec = m.group(1)
    rest = s[m.end():]
    b = re.match(r"(?:-\w+)?\s*\((\d+[a-z]?)\)\s*bekezdés", rest)
    bek = b.group(1) if b else None
    n = re.search(r"\s(\d+)\.\s*pont", rest)
    p = re.search(r"(?<![a-z])([a-z])\)\s*pont", rest)
    return sec, bek, (n.group(1) if n else None), (p.group(1) if p else None)


def additions(quote, target):
    """Structure added by one quoted amendment: {§: set(subs)}."""
    out = {}
    sec, bek, np, p = target if target else (None, None, None, None)
    for raw in quote.split("\n"):
        l = raw.strip().lstrip("„").strip()
        m = re.match(P.NUM + r"\.\s*§\s*(.*)$", l)
        if m:
            sec, bek, np, p = m.group(1), None, None, None
            out.setdefault(sec, set())
            l = m.group(2)
        if sec is None:
            continue
        out.setdefault(sec, set())
        m = re.match(r"\((\d+[a-z]?)\)\s", l)
        if m:
            bek, np, p = m.group(1), None, None
            out[sec].add(bek); continue
        pre = (bek + ".") if bek else ""
        m = re.match(r"(\d+[a-z]?)\.\s+(?!§)", l)
        if m and (np or target and target[2] is not None or not p):
            np, p = m.group(1), None
            out[sec].add(pre + np); continue
        m = re.match(r"([a-z])([a-z]?)\)\s", l)
        if m:
            base = pre + (np + "." if np else "")
            if m.group(2):
                out[sec].add(base + m.group(1) + "." + m.group(1) + m.group(2))
            else:
                p = m.group(1)
                out[sec].add(base + p)
    return out


def main(src, dst):
    btk = json.load(open(os.path.join(P.ROOT, "results", "A2012_100.json"), encoding="utf-8"))
    struct = {n["nr"]: set(n["subs"]) for n in btk["nodes"] if n["kind"] == "szakasz"}
    added_when = {}
    faults, loose, skipped_quoted, checked, files = [], [], [0], 0, sorted(f for f in os.listdir(src) if f.endswith(".txt"))
    for f in files:
        date = f[:10]
        raw = load_text(os.path.join(src, f))
        flat, fidx = flatten(raw)
        aliases = alias_at(raw)
        def act_at(pos):
            a = [act for p, act in aliases if p <= pos]
            return a[-1] if a else None
        # 1. additions from Btk. amendments in this issue
        for m in INSTR.finditer(flat):
            if act_at(m.start()) != "2012. évi C. törvény":
                continue
            tgt = parse_target(m.group(1))
            # the same quote in the layout text, which keeps the line structure
            end = flat.find("”", m.end())
            quote = raw[fidx[m.end() - 1]:fidx[end]] if end > 0 else ""
            for sec, subs in additions(quote, tgt).items():
                for s in [None] + sorted(subs):
                    k = (sec, s)
                    if (s is None and sec not in struct) or (s is not None and s not in struct.get(sec, set())):
                        added_when[k] = (date, f)
                    struct.setdefault(sec, set())
                    if s:
                        struct[sec].add(s)
        # 2. citations. Text in quotes („...”) is text of the act being amended, where "Btk."
        # follows that act's own definition, so citations inside quotes are skipped.
        qspans, depth, start = [], 0, 0
        for i, ch in enumerate(flat):
            if ch == "„":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "”" and depth:
                depth -= 1
                if depth == 0:
                    qspans.append((start, i))
        import bisect
        qstarts = [a for a, _ in qspans]
        def in_quote(pos):
            k = bisect.bisect_right(qstarts, pos) - 1
            return k >= 0 and qspans[k][0] <= pos <= qspans[k][1]
        for m in CITE.finditer(flat):
            if act_at(m.start()) != "2012. évi C. törvény":
                continue
            if re.search(r"(korábbi|régi|hatályon kívül helyezett|1978\. évi IV\. törvény\w*)\s*$", flat[max(0, m.start() - 40):m.start()]):
                continue
            if in_quote(m.start()):
                skipped_quoted[0] += 1
                continue
            targets = P.expand(m.group(1), m.group(2))
            aps = P.letter_list(m.group(6), 1) if m.group(4) else P.letter_list(m.group(6), 2)
            subs = P.subs_of(P.bek_list(m.group(3)), P.num_list(m.group(4)), P.letter_list(m.group(5), 1), aps)
            for t in targets:
                for s in subs:
                    checked += 1
                    ok = t in struct and (s == "" or s in struct[t])
                    if not ok and t in struct and s and not m.group(3) and "1." + s in struct[t]:
                        loose.append({"issue": f, "target": t, "sub": s})   # "459. § 13. pont" for (1) 13.
                        continue
                    if not ok:
                        faults.append({"issue": f, "date": date, "target": t, "sub": s,
                                       "kind": "no such §" if t not in struct else "no such bekezdés/pont",
                                       "context": flat[max(0, m.start() - 200):m.end() + 80]})
    json.dump({"checked": checked, "issues": len(files), "in_quotes_skipped": skipped_quoted[0],
               "without_bekezdes": len(loose), "faults": faults}, open(dst, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"{len(files)} issues, {checked} Btk. citations checked, {skipped_quoted[0]} in quotes skipped, "
          f"{len(loose)} cite a numbered point without its bekezdés, {len(faults)} candidates")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
