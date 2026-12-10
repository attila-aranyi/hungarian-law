# Plan

Full write-up: https://claude.ai/artifact/DQZQa7XMHvmWjSufjxtFX2 (project notes). Summary:

## Sources

- **Nemzeti Jogszabálytár** (njt.jog.gov.hu): consolidated texts with clean structural
  markup (ids such as `SZ6:8@BE2@POA` = 6:8. § (2) bek. a) pont). Its terms of use
  (jog.gov.hu/felhasznalasi-feltetelek) forbid bulk download, processing and database
  building. Not used without written permission from MKIFK Zrt.
- **Magyar Közlöny** (magyarkozlony.hu): the official gazette, the promulgated text. Used for
  the pilot. It is the text as enacted, not as amended. Reuse terms still to be checked.
- Legislation is not protected by copyright: 1999. évi LXXVI. törvény 1. § (4).

## Cross-references

NJT links appear only in footnotes and point at whole amending acts. In-text references
("a 6:8. § (2) bekezdése", "a … szóló 2013. évi V. törvény") are plain text and must be
extracted by a parser. Classes, never merged: internal; to another act; in footnotes
(amendment notes); unresolved by the parser.

## Conventions

- Library `HuLaw`, repo `hungarian-law`. Code and docs in English.
- Node kinds in Hungarian: könyv, rész, cím, fejezet, alcím, szakasz (§), cikk, melléklet;
  bekezdés, pont, alpont kept as compact text.
- Act ids in the NJT scheme: `2013-5-00-00` for the Ptk.
