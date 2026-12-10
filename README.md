# hungarian-law

Hungarian law as Lean 4 data: the structure of each act (könyv, rész, cím, fejezet, alcím, §,
bekezdés, pont) and its cross-references. The Lean kernel then proves, per act, the exact
list of references that point at nothing.

> [!IMPORTANT]
> **This is not an official version of Hungarian law.** It is a research project and it can
> contain errors. For the authoritative text, use the Magyar Közlöny and the
> [Nemzeti Jogszabálytár](https://njt.jog.gov.hu).

**Status: pilot.** The Ptk. (2013. évi V. törvény) *as promulgated* in Magyar Közlöny
2013/31 is in: 8 könyv, 34 rész, 120 cím, 174 fejezet, 1,596 §, with their bekezdések and
pontok. 228 internal references were extracted and the kernel proves that **all 228 resolve**
(no dangling reference). See [Ptk. pilot](#ptk-pilot) for what that does and does not mean.

## Ptk. pilot

- Source: the official PDF of Magyar Közlöny 2013/31 (`tools/fetch.py`, SHA-256 checked),
  parsed by `tools/parse_ptk.py`. This is the text as enacted in 2013, not the consolidated
  text in force today.
- The enacted Ptk. almost never cites its own §§ by number: apart from the § headings, the
  form "6:8. §" does not occur in its body text. Its internal references are relative:
  "az (1) bekezdés", "a (2) bekezdés b) pontja", meaning a bekezdés or pont of the same §.
  All 228 found are of that kind, and all resolve.
- Not checked yet: "e §" (6 times), "az előző §" (1), "e bekezdés" and the like, and
  descriptive references ("a szerződésszegés általános szabályai").
- One false positive was found by hand and fixed: in 8:6. § "a Szerződés 54. cikke (3)
  bekezdésének g) pontja" cites an EU treaty article, not the Ptk.
- A clean result is the expected outcome for a freshly enacted code. Dangling references
  appear after amendments, which is why the consolidated text matters (see the roadmap).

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
| `HuLaw/D/A2013_5.lean` | Generated: the Ptk.'s structure as a balanced tree |
| `HuLaw/C/A2013_5.lean` | Generated: its internal references and the fault-list theorems |
| `tools/fetch.py`, `tools/parse_ptk.py`, `tools/generate.py` | Download, parse, write Lean |
| `results/ptk.json` | The parsed structure and references, for review |
| `docs/plan.md` | Sources, scope and conventions |

## Build

```
python3 -I tools/fetch.py                                    # needs magyarkozlony.hu
python3 -I tools/parse_ptk.py .cache/mk/2013-031.pdf results/ptk.json   # needs pdftotext
python3 -I tools/generate.py results/ptk.json A2013_5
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
