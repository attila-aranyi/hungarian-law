# Citations of the Btk. in the Magyar Közlöny, 2012–2026

Every "Btk. N. § ..." citation in 274 Magyar Közlöny issues (2012-07-13 to 2026-12-10) where
"Btk." is defined as the 2012. évi C. törvény, checked against the Btk.'s structure as it stood
at that date: the enacted text plus every §, bekezdés and pont added by amendments published
up to then (`tools/btk_citations.py`; issue list in `btk-issues.json`).

- 2,842 citations checked. Citations inside quoted text („…”) are skipped (2,198): there
  "Btk." follows the definition of the act being amended, which may be the old Btk.
- 71 candidate faults. Each was checked by hand against the Magyar Közlöny text and the
  current Btk. on njt.jog.gov.hu (viewed, not downloaded).

## Confirmed: citations of provisions that do not exist

| Where | Citation | Problem | Probably meant |
|---|---|---|---|
| 2020. évi LXXXVI. törvény (egyes közlekedési tárgyú törvények módosításáról), MK 2020/168, twice | "szökés (Btk. 434. § a) és d) pont)" | Btk. 434. § has pontok a)–e) only in its (2) bekezdés, in the enacted text and today | 434. § (2) bekezdés a) és d) pont |
| Kúria 17/2024. JEH határozat, MK 2025/2, [86] | "a Btk. 615. § (3) bekezdés b) pontja" | The Btk. ends at 465. §; the passage is about third-instance review in criminal procedure | Be. (2017. évi XC. törvény) 615. § (3) bekezdés b) pont |
| 13/2026. (XI. 16.) AB határozat, MK 2026/172 | "rongálás vétségében [Btk. 371. § (1) bekezdés a) pont]" | Btk. 371. § (1) has no pontok (enacted text and today); 137,655 Ft damage is "kisebb kár" | 371. § (2) bekezdés a) pont |

The second and third are in court decisions published in the Közlöny, not in legislation.

## Not faults (checker coverage gaps)

The rest are provisions added by Btk. amendments the Közlöny search did not return, so the
checker did not know them yet: 184/A, 185/A, 204/A, 318/A, 353/A, and bekezdések/pontok of
6., 104., 187. and 226. §. All exist on njt.jog.gov.hu. Plus citations of the old Btk.
(1978. évi IV. törvény) in Alkotmánybíróság reasoning (286/A).

## Limits

- Only citations of provisions that never existed are found. Citations of repealed
  provisions are not, because repeals are not applied.
- The issue list comes from Magyar Közlöny full-text search and misses some Btk. amendments
  (see above), which causes false candidates, not missed ones; it can also miss citing acts.
- The Lean kernel does not check this layer yet: these are Python results, hand-checked.
