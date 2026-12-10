# hungarian-law

Hungarian law as Lean 4 data: the structure of each act (könyv, rész, cím, fejezet, alcím, §,
bekezdés, pont) and its cross-references. The Lean kernel then proves, per act, the exact
list of references that point at nothing.

> [!IMPORTANT]
> **This is not an official version of Hungarian law.** It is a research project and it can
> contain errors. For the authoritative text, use the Magyar Közlöny and the
> [Nemzeti Jogszabálytár](https://njt.jog.gov.hu).

**Status: scaffold.** The library and one toy example build; no real law is in the
repository yet. See [docs/plan.md](docs/plan.md) and [ROADMAP.md](ROADMAP.md).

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
| `HuLaw/D/`, `HuLaw/C/` | (planned) generated structure and check modules |
| `tools/` | Python: source check now; fetch, generate, reference extraction planned |
| `docs/plan.md` | Sources, scope and conventions |

## Build

```
lake build
python3 -I tools/check_lean_source.py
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
