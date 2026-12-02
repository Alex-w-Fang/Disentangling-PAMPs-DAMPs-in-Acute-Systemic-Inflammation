# Pilot series selection (protocol §6.4)

**Fixed:** 2026-12-02, before any GEO/ArrayExpress series page or sample record of these series was opened.
**Protocol version:** commit 45c3a32 (audit_protocol.md v0.1 DRAFT). **Selector:** AI second screener (Claude), on the owner's request.
**Status of these series:** pilot cohorts. Per §6.4 consequence 1 they can **never be validation-locked**.

## How the slots were filled

1. **Source lists.** The cohort tables and text of the three prior-art papers, read from PubMed Central:
   - Sweeney 2015, *Sci Transl Med* 7:287ra71 (PMID 25972003, PMC4734362), Tables 1, 5, 6, 7.
   - Sweeney 2016, *Sci Transl Med* 8:346ra91 (PMID 27384347, PMC5348917), Table 1. The coordinator's brief names this paper; the protocol's [9] is Sweeney 2018 (below). Both were used.
   - Sweeney 2018, *Nat Commun* 9:694 (PMID 29449546, PMC5814463), Table 1.
2. **Rule.** For each slot in order P1→P10, take the first cohort, in reading order (2015 tables, then 2016, then 2018), whose *paper-level description* matches the slot and that no earlier slot took. Only the papers' own descriptions were used to match.
3. **Fallback for slots no prior-art cohort can fill.** All three papers predate COVID-19 and none lists a fungal or malaria cohort, so P3, P6 and P9 cannot be filled by the §6.4 rule. Fallback, fixed before any hit was opened: one GEO DataSets search per slot (E-utilities `esearch`, db=gds, run 2026-12-02 18:1x UTC), take the **lowest GSE number** among the hits. Deterministic, not chosen for convenience; the hit may well fail eligibility, which is itself a test of the exclusion path.
   - P3: `("SARS-CoV-2" OR "COVID-19") AND "Homo sapiens"[Organism] AND gse[Entry Type] AND "whole blood"` → 151 hits
   - P6: `(candidemia OR candidaemia OR "invasive fungal" OR "invasive aspergillosis") AND "Homo sapiens"[Organism] AND gse[Entry Type] AND blood` → 9 hits
   - P9: `malaria AND "Homo sapiens"[Organism] AND gse[Entry Type] AND "whole blood"` → 56 hits

## Selected series

| Slot | Exercises | Series | Source and paper-level description used to match |
|---|---|---|---|
| P1 | Same-cohort infected + sterile (§1.7, §6.2) | **GSE28750** | 2015 Table 1, first accessioned row: "24 hours post-'major surgery'" vs "Community-acquired sepsis", whole blood (Sutherland) |
| P2 | Same-cohort bacterial + viral (§2.0–2.2) | **GSE20346** | 2015 Table 6: "Bacterial pneumonia and severe influenza", whole blood (Parnell) |
| P3 | SARS-CoV-2 (§2.2 cap) | **GSE151161** | Fallback search, lowest GSE |
| P4 | Trauma with injury scores (§3.1) | **Glue Grant trauma buffy coat** → accession to be confirmed from Xiao 2011 (protocol ref [10]); expected GSE36809 | 2015 Table 1: "Glue Grant–Trauma–Buffy Coat", trauma patients ± infection |
| P5 | Surgery or bypass (§2.4 insult site) | **E-MTAB-1548** | 2015 Table 7: "Postsurgery (average 2 days)" vs "Sepsis after surgery", whole blood (Almansa). ArrayExpress, so it also tests the non-GEO route |
| P6 | Fungal (§2.3) | **GSE6965** | Fallback search, lowest GSE |
| P7 | Pediatric (§1.3) | **GSE66099** | 2015 Table 1 "GPSSSI unique": "Pediatric ICU-SIRS" vs "Sepsis and septic shock" (Wong) |
| P8 | PBMC or targeted panel (§1.2a) | **GSE9960** | 2015 text: "PBMCs [GSE9960]" (Table 7 says "Monocytes"; the inconsistency is noted, not resolved, here) |
| P9 | Malaria (§2.6) | **GSE1124** | Fallback search, lowest GSE |
| P10 | Series-level labels only (§1.2a, §1.10) | **GSE11755** | 2015 Table 6, first unused row: "Children with meningococcal sepsis" vs "Healthy children" (Emonts). Picked as a single-condition series; whether labels are series-level is unknown until screening |

## Deviations from §6.4, stated up front

- P3, P6, P9 are **not** prior-art cohorts (fallback rule above).
- P4's accession is a mapping from a named cohort, not an accession printed in the source paper.
- P10 cannot be matched to its rule path in advance: "series-level labels only" is only knowable after reading the metadata.
- Several picks fall into more than one slot's path (e.g. P10 is also pediatric). Not corrected, because re-picking would be choosing by content.
