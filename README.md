# hungarian-law

Hungarian law as Lean 4 data: the structure of each act (könyv, rész, cím, fejezet, alcím, §,
bekezdés, pont) and its cross-references. The Lean kernel then proves, per act, the exact
list of references that point at nothing.

> [!IMPORTANT]
> **This is not an official version of Hungarian law.** It is a research project and it can
> contain errors. For the authoritative text, use the Magyar Közlöny and the
> [Nemzeti Jogszabálytár](https://njt.jog.gov.hu).

**Status: pilot, three codes as enacted.** Each is parsed from the official Magyar Közlöny
PDF, *as promulgated* (not the consolidated text in force today):

| Act | § | References checked | Dangling |
|---|---:|---:|---:|
| Ptk. (2013. évi V. törvény), MK 2013/31 | 1,596 | 235 internal | **0** |
| Btk. (2012. évi C. törvény), MK 2012/92 | 465 | 875 internal | **0** |
| Pp. (2016. évi CXXX. törvény), MK 2016/190 | 633 | 731 internal + 15 to the Ptk. | **0** |

The Lean kernel proves each fault list (`decide +kernel`). A reference counts as resolving
when its §, and the bekezdés, pont or alpont it names, exist.

### First real findings

Checking every citation of the Btk. in the Magyar Közlöny since 2012 (2,842 citations, 274
issues) turned up three citations of Btk. provisions that do not exist: one in an act of
Parliament (2020. évi LXXXVI. törvény) and two in published court decisions. Details and
limits: [results/btk-citations.md](results/btk-citations.md).

### Reading the zeros

- Codes are checked carefully before promulgation, so an enacted text with no dangling
  internal reference is the expected result. Dangling references come from **later
  amendments** (a § repealed or renumbered while citations of it stay). Finding those needs
  the consolidated text, which the Nemzeti Jogszabálytár holds and whose terms forbid bulk
  processing without MKIFK Zrt.'s permission (see docs/plan.md).
- The Pp. → Ptk. references are checked against the Ptk. *as enacted in 2013*, not as it
  stood in 2016.
- The enacted Ptk. barely cites its own §§ by number; its references are mostly relative
  ("az (1) bekezdés").
- References are found by a pattern parser (`tools/parse_mk.py`); prose such as "e §",
  "az előző §" or "a szerződésszegés általános szabályai" is not checked. Two false
  positives were found by hand and fixed: an EU treaty article ("54. cikke (3) bekezdése",
  Ptk. 8:6. §) and a continued citation ("a 109. § (2) bekezdés a) pontja és a (3) bekezdés
  b) pontja", Btk. 123. §).

## What it proves, and what it does not

It checks that a reference such as "a 6:8. § (2) bekezdése" points at a part of the act that
exists. It does **not** interpret law: Lean sees numbers and names, not meaning. A reference
that resolves to the wrong § passes.

Hungarian sources do not tag cross-references in the law text (the Dutch official data
does). References are therefore extracted from the text by a parser in `tools/`. The kernel
proves the fault list exactly for the references the parser found; how many real references
it finds, and how many of its findings are real, is measured by hand on samples.

## Layout

| Path | Contents |
|---|---|
| `HuLaw/Basic.lean` | Hand-written types and checks (tree, nodes, references, fault lists) |
| `HuLaw/Example/Toy.lean` | A toy act with made-up references, one dangling on purpose |
| `acts/*.json` | Which Magyar Közlöny issue each act comes from |
| `HuLaw/D/*.lean` | Generated: each act's structure as a balanced tree |
| `HuLaw/C/*.lean` | Generated: its references and the fault-list theorems |
| `tools/fetch.py`, `tools/parse_mk.py`, `tools/generate.py` | Download, parse, write Lean |
| `results/*.json` | The parsed structure and every reference with its source text, for review |
| `docs/plan.md` | Sources, scope and conventions |

## Build

```
python3 -I tools/fetch.py                                    # needs magyarkozlony.hu
for a in A2013_5 A2012_100 A2016_130; do python3 -I tools/parse_mk.py acts/$a.json; done  # pdftotext
python3 -I tools/generate.py A2013_5 A2012_100 A2016_130
python3 -I tools/check_lean_source.py
lake build
```

Lean `v4.36.0` (pinned in `lean-toolchain`), core Lean only: no Mathlib, no `native_decide`,
no `sorry`, no axioms. CI checks this on every push.

## Related work

- [degrootruben/lean-dutch-law](https://github.com/degrootruben/lean-dutch-law): the model
  for this repository; the same method for all Dutch national law.
- [richardsondx/lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) and
  [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law), where the method comes from.

## Magyarul röviden

A projekt a magyar jogszabályok szerkezetét és belső hivatkozásait Lean 4 adatként írja le,
és a Lean kernel bizonyítja, mely hivatkozások mutatnak nem létező rendelkezésre. Nem
hivatalos jogszabályszöveg, és nem értelmezi a jogot.

## Licence

Code: MIT, see [LICENSE](LICENSE). The law and data derived from it are not covered by the
MIT licence; details in [LICENSE](LICENSE).
