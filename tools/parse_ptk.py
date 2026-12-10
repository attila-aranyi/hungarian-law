#!/usr/bin/env python3
"""Parse the Ptk. (2013. évi V. törvény) as promulgated in Magyar Közlöny 2013/31.

  python3 -I tools/parse_ptk.py .cache/mk/2013-031.pdf results/ptk.json

Input: the official PDF (see tools/fetch.py). Needs `pdftotext` (poppler-utils).
Output: JSON with the structure (könyv, rész, cím, fejezet, §, with each §'s bekezdések and
pontok) and the internal references found in the text of each §.

The PDF's fonts encode ő/ű as õ/û; they are mapped back. Page headers, page numbers and the
footnote under the title are dropped.

References (a heuristic, not a proof; precision is measured separately):
  - explicit:  "6:8. §", "6:8. § (2) bekezdés", "6:8. § (2) bekezdés a) pont",
               "6:8. § (1) és (2) bekezdés", ranges "6:1–6:3. §" (both ends are checked);
  - relative:  "(2) bekezdés", "(2) bekezdés a) pont" not preceded by a § citation,
               meaning a bekezdés of the citing § itself.
The book-number form "6:8" is used only by the Ptk., so a § cited that way is internal.
Citations of other acts ("a ... szóló 2012. évi C. törvény 5. §") and of EU treaty articles
("54. cikke (3) bekezdése") are not internal and are skipped.
"""
import json, re, subprocess, sys

BOOKS = ["ELSŐ", "MÁSODIK", "HARMADIK", "NEGYEDIK", "ÖTÖDIK", "HATODIK", "HETEDIK", "NYOLCADIK"]
ORD = "ELSŐ|MÁSODIK|HARMADIK|NEGYEDIK|ÖTÖDIK|HATODIK|HETEDIK|NYOLCADIK|KILENCEDIK|TIZEDIK|TIZENEGYEDIK|TIZENKETTEDIK"
FIX = str.maketrans({"õ": "ő", "û": "ű", "Õ": "Ő", "Û": "Ű"})

SEC = re.compile(r"^(\d:\d+(?:/[A-Z])?)\. §\s*(.*)$")
KONYV = re.compile(r"^\s+(" + "|".join(BOOKS) + r") KÖNYV\s*$")
RESZ = re.compile(r"^\s+(" + ORD + r") RÉSZ\s*$")
CIM = re.compile(r"^\s+([IVXLC]+)\. CÍM\s*$")
FEJ = re.compile(r"^\s+([IVXLC]+)\. Fejezet\s*$", re.I)
BEK = re.compile(r"^ {0,12}\((\d+[a-z]?)\)\s+(.*)$")
PONT = re.compile(r"^ {9,17}([a-z]{1,2})\)\s{3,}(.*)$")
PAGEHDR = re.compile(r"M A G Y A R\s+K Ö Z L Ö N Y")


def lines(pdf):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], check=True, capture_output=True,
                         text=True).stdout.translate(FIX)
    out = []
    for l in txt.split("\n"):
        if PAGEHDR.search(l) or "\f" in l and PAGEHDR.search(l):
            continue
        out.append(l.replace("\f", ""))
    return out


def parse(pdf):
    L = lines(pdf)
    start = next(i for i, l in enumerate(L) if KONYV.match(l))
    nodes, secs = [], []          # nodes: dicts in document order
    cur = {"könyv": None, "rész": None, "cím": None, "fejezet": None}
    order = ["könyv", "rész", "cím", "fejezet"]
    sec = None

    def open_container(kind, nr):
        i = order.index(kind)
        parent = None
        for k in reversed(order[:i]):
            if cur[k] is not None:
                parent = cur[k]; break
        nodes.append({"kind": kind, "nr": nr, "parent": parent, "subs": []})
        cur[kind] = len(nodes) - 1
        for k in order[i + 1:]:
            cur[k] = None

    for l in L[start:]:
        if l.lstrip().startswith("* A törvényt"):
            continue
        if " s. k.," in l:
            break
        m = KONYV.match(l) or None
        if m:
            open_container("könyv", m.group(1)); sec = None; continue
        for kind, rx in (("rész", RESZ), ("cím", CIM), ("fejezet", FEJ)):
            m = rx.match(l)
            if m:
                open_container(kind, m.group(1).upper()); sec = None; break
        else:
            m = SEC.match(l)
            if m:
                parent = next((cur[k] for k in reversed(order) if cur[k] is not None), None)
                nodes.append({"kind": "szakasz", "nr": m.group(1), "parent": parent, "subs": []})
                sec = {"node": len(nodes) - 1, "nr": m.group(1), "text": [], "bek": None}
                secs.append(sec)
                rest = m.group(2)
                t = re.match(r"\[([^\]]*)\]?\s*(.*)$", rest)
                if t:
                    rest = t.group(2)
                if rest.strip():
                    mb = re.match(r"\((\d+[a-z]?)\)\s+(.*)$", rest.strip())
                    if mb:
                        sec["bek"] = mb.group(1); nodes[-1]["subs"].append(mb.group(1)); rest = mb.group(2)
                    sec["text"].append(rest)
                continue
            if sec is None:
                continue
            mb = BEK.match(l)
            if mb:
                sec["bek"] = mb.group(1)
                nodes[sec["node"]]["subs"].append(mb.group(1))
                sec["text"].append(mb.group(2)); continue
            mp = PONT.match(l)
            if mp:
                key = (sec["bek"] + "." if sec["bek"] else "") + mp.group(1)
                nodes[sec["node"]]["subs"].append(key)
                sec["text"].append(mp.group(1) + ") " + mp.group(2)); continue
            if l.strip() and not l.strip().startswith("["):
                sec["text"].append(l.strip())
    return nodes, secs


SECREF = r"(\d:\d+(?:/[A-Z])?)"
EXPL = re.compile(SECREF + r"(?:\.?\s*[–-]\s*" + SECREF + r")?\.\s*§(?:-\w+)?"
                  r"((?:\s*(?:\(\d+[a-z]?\)(?:\s*[–-]\s*\(\d+[a-z]?\))?(?:,|\s+és|\s+vagy)?\s*)+bekezdés\w*)?)"
                  r"((?:\s*(?:[a-z]\)(?:,|\s+és|\s+vagy)?\s*)+pont\w*)?)")
REL = re.compile(r"(?<![§\w)])\s*((?:\(\d+[a-z]?\)(?:\s*[–-]\s*\(\d+[a-z]?\))?(?:,|\s+és|\s+vagy)?\s*)+)bekezdés\w*"
                 r"((?:\s*(?:[a-z]\)(?:,|\s+és|\s+vagy)?\s*)+pont\w*)?)")
OTHER_ACT = re.compile(r"\d{4}\. évi [IVXLCDM]+\. törvény")


def bek_list(s):
    out = []
    for a, b in re.findall(r"\((\d+)[a-z]?\)(?:\s*[–-]\s*\((\d+)[a-z]?\))?", s or ""):
        if b:
            out += [str(i) for i in range(int(a), int(b) + 1)]
        else:
            out.append(a)
    # keep letter-suffixed bekezdés designations as written
    return out


def pont_list(s):
    return re.findall(r"([a-z])\)", s or "")


def refs(secs):
    out, other = [], 0
    for s in secs:
        text = " ".join(s["text"])
        text = re.sub(r"\s+", " ", text)
        other += len(OTHER_ACT.findall(text))
        spans = []
        for m in EXPL.finditer(text):
            spans.append(m.span())
            # skip a citation directly governed by another act's name ("... törvény 6:8. §" never occurs,
            # but "Ptk." prefix does not occur in the Ptk. itself either)
            tgts = [m.group(1)] + ([m.group(2)] if m.group(2) else [])
            beks, ponts = bek_list(m.group(3)), pont_list(m.group(4))
            for t in tgts:
                if not beks:
                    out.append((s["nr"], t, "", m.group(0)))
                for b in beks:
                    if ponts and len(beks) == 1:
                        for p in ponts:
                            out.append((s["nr"], t, b + "." + p, m.group(0)))
                    else:
                        out.append((s["nr"], t, b, m.group(0)))
        for m in REL.finditer(text):
            if any(a <= m.start(1) < b for a, b in spans):
                continue
            before = text[max(0, m.start() - 40):m.start()]
            if re.search(r"(§(?:-\w+)?|cikk\w*)\s*$", before) or OTHER_ACT.search(before):
                continue
            beks, ponts = bek_list(m.group(1)), pont_list(m.group(2))
            for b in beks:
                if ponts and len(beks) == 1:
                    for p in ponts:
                        out.append((s["nr"], s["nr"], b + "." + p, "rel: " + m.group(0).strip()))
                else:
                    out.append((s["nr"], s["nr"], b, "rel: " + m.group(0).strip()))
    return out, other


def main(pdf, dst):
    nodes, secs = parse(pdf)
    rs, other = refs(secs)
    json.dump({"act": {"id": "2013-5-00-00", "kind": "törvény", "title": "2013. évi V. törvény a Polgári Törvénykönyvről",
                       "state": "as promulgated, Magyar Közlöny 2013/31 (2013-02-26)"},
               "nodes": nodes, "refs": [{"site": a, "target": b, "sub": c, "text": d} for a, b, c, d in rs],
               "other_act_citations": other},
              open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{len(nodes)} nodes, {len(secs)} §, {len(rs)} internal references, {other} citations of other acts")


if __name__ == "__main__":
    main(*sys.argv[1:3])
