# Pilot report: Paper 1 cohort audit protocol (§6.4)

**Run:** 2026-12-02 · **Protocol:** commit 45c3a32 (v0.1 DRAFT) · **Screener:** AI second screener only. The owner's blinded log is not done yet, so owner–AI κ is **pending**.
**Model identifier:** stated in the project thread for this run; copy it here and into `screening_log_ai_pilot.csv` (§1.8 rule 3). It is deliberately not written into the repo by the AI.
**Phase / step:** Paper 1, Step 2 (audit), pre-freeze pilot. **Next step:** owner screens the same 10 series blind (see `../pilot_selection.md`), then κ, adjudication, and the amendments in §6 below.

> **Blinding.** This folder holds the AI's calls. Owner: do not open it until your own pilot log is finished (§1.8 rule 1).

## Bottom line

The process mostly works: all 10 series could be screened from repository metadata plus the linked paper (E-MTAB-1548 only after `ftp.ebi.ac.uk` was allowed), every decision has a verbatim quote, and the AI took about 2 minutes per series. The rules do not: the pilot found **18 ambiguous or missing rules** (§3), and two of them decide whether a cohort counts at all (specimen strata for buffy-coat leukocytes, and label tiers for sterile insults with unrecorded infection status).

The finding that matters most is not about wording. **None of the ten series carries a sample-level damage anchor in public metadata, and only one carries a partial severity anchor** (E-MTAB-1548: septic shock and survival for 39 of 82 post-operative sepsis samples, in an arm that is a mixed state, not a pure class). That includes the protocol's own type case for the damage axis (Glue Grant trauma, GSE36809), whose ISS sits behind IRB and consortium approval. The damage axis, which is the paper's novelty claim, therefore depends on author or consortium data access, not on GEO. This is a feasibility fact §6.4 rule 3 allows the owner to act on. It is reported here; no threshold was changed.

## 1. What was run

- **Selection** (committed before any series was opened, `../pilot_selection.md`, commit 4716e2f): 7 slots from the Sweeney cohort tables; P3, P6, P9 by a pre-declared fallback (lowest GSE from a fixed GEO search), because the prior-art papers contain no SARS-CoV-2, fungal or malaria cohort.
- **Read:** GEO series and sample records in the `brief` text view (no data tables), the BioStudies study record for E-MTAB-1548, and linked papers via PMC OAI and PubMed. **No expression data was downloaded** (§1.9).
- **Outputs (this folder):** `cohort_register_pilot_ai.csv` (18 cohort × class rows, template columns unchanged), `screening_log_ai_pilot.csv` (48 decisions, each with quote and location), `deficiency_log_pilot_ai.csv` (35 rows). E-MTAB-1548 was added in a second pass the same day, once `ftp.ebi.ac.uk` was allowed.

| Slot | Series | AI outcome (one line) |
|---|---|---|
| P1 | GSE28750 | Eligible; bacterial (B) + sterile post-surgery (A); same-cohort contrast; sterile stratum `possible_PAMP` |
| P2 | GSE20346 | `LIMITED_USE` (timing not reported); 6 bacterial vs 4 influenza; vaccinees as mechanistic reference |
| P3 | GSE151161 | `EXCLUDED`: rheumatoid arthritis on abatacept, no COVID-19 samples |
| P4 | GSE36809 | Specimen stratum ambiguous; sterile tier ambiguous; ISS not public; duplicates GSE11375 |
| P5 | E-MTAB-1548 | `LIMITED_USE` (no per-sample timing); 58 post-op SIRS (sterile) vs 82 post-op sepsis (MIXED, §4); patient IDs not unique across sub-experiments |
| P6 | GSE6965 | `LIMITED_USE`: in vitro dendritic cells, n=4; use type ambiguous |
| P7 | GSE66099 | Eligible (pediatric stratum); infection unspecified + sterile SIRS; third-party aggregate of 6 GSEs |
| P8 | GSE9960 | `LIMITED_USE` (PBMC, timing); counts in GEO contradict the paper |
| P9 | GSE1124 | `LIMITED_USE`: RNA pooled from 4 children per array |
| P10 | GSE11755 | `LIMITED_USE`: class only in series summary (Tier C), 3 whole-blood patients |

## 2. Time per cohort

| Stage | AI wall-clock (10 series) |
|---|---|
| Selection from 3 papers + fallback searches | ~3 min |
| Metadata retrieval and first read | ~4 min (≤30 s per series) |
| Linked papers: retrieval and targeted reading | ~8 min |
| Writing register, log, deficiency rows | ~10 min |
| **Per series** | **~2–3 min** |

These are AI times, not a forecast of the owner's. The owner should log their own minutes per series; that number, not this one, sizes the full audit. The slow cases were the ones where metadata and paper disagreed (P4, P8) or where the paper was a full-text hunt (P1, P2).

## 3. Ambiguous or missing rules found

Each item names the series that exposed it and a proposed wording fix. Under §6.4 rule 2 these are wording, field, code or prompt changes; none touches a threshold or a §8 default.

| # | Rule | What broke | Series | Proposed fix (owner decides) |
|---|---|---|---|---|
| R1 | §1.2 rule 2 specimen strata | "Total blood leukocytes" (buffy coat + RBC lysis) is neither whole blood nor a "subset" | P4 | Add `total_leukocytes` as its own stratum, never pooled with PAXgene whole blood |
| R2 | §1.4 / §2.4 sterile tiers | Insult is certain but infection status at sampling is not recorded. Not A, not B ("labeled non-infectious" absent), not C (not inferred from a title) | P4 | Add an explicit rule, e.g. "sterile insult documented, sampled ≤24 h after it, infection status unreported → Tier B with flag `infection_status_unreported`", or rule that such samples are Tier C |
| R3 | §1.4 Tier A, §2.1 | Does "Positive Microbiological Culture" with no organism or site meet Tier A? Does a cohort-level sentence in the paper ("confirmed by microbiological cultures") count as sample-level evidence? | P1, P2 | Tier A needs the organism named per sample or per patient (metadata or supplement); otherwise Tier B |
| R4 | §2.1 vs §2.2 Tier A | Bacterial Tier A allows "viral workup not reported"; viral Tier A needs "bacterial testing negative". Asymmetric | P2 | State whether the asymmetry is intended, and why |
| R5 | §1.3 window "from presentation" | ICU cohorts time from ICU admission or from meeting septic-shock criteria, not from presentation | P1, P2, P7 | Add a `time_anchor` field (ED presentation / hospital admission / ICU admission / criteria met / insult) and define which anchors satisfy the 48 h window |
| R6 | §6.2 hard gate | No minimum size for a same-cohort contrast cohort: a 6-vs-4 cohort would satisfy the bacterial-vs-viral gate | P2 | Require ≥10 Tier A/B cases per class inside each contrast cohort |
| R7 | §3.2 `CLASS_SEVERITY_CONFOUNDED` | Wording ("entirely ICU vs entirely ward or elective") misses post-operative ICU vs medical ICU (P1) and septic shock vs non-shock SIRS within one PICU (P7) | P1, P7 | Define the flag on a measurable gap (e.g. vasopressor or shock fraction differs by >50 points), not on ward labels |
| R8 | §1.2 rule 4 | Pooled RNA (several patients per array) has no rule | P9 | Pooled samples fail rule 4 → `LIMITED_USE` `DIRECTION_CHECK` |
| R9 | §1.2a | When several rules fail, which limited use applies? | P6, P8, P9 | Allowed uses = the intersection of uses permitted by each failed rule; empty intersection → `EXCLUDED` |
| R10 | §1.2a row "human, not clinical" | Names ex vivo whole blood only; cultured cells (monocyte-derived dendritic cells) are not covered | P6 | Either extend to "primary human cells stimulated ex vivo" or route cultured/differentiated cells to `EXCLUDED` |
| R11 | §1.6 duplicates | Covers SuperSeries and re-deposits, not third-party aggregates that re-normalize several parent series | P7 | Treat an aggregate and its parents as one cohort; screen from the parents' sample records |
| R12 | §1.7 same-cohort flag | Is an aggregate of six deposits on one platform "the same protocol"? | P7 | Same protocol = one enrolment protocol and one processing lab, stated by the authors |
| R13 | §2.6 / §2.0 rule 2 | Asymptomatic parasitaemia has no rule | P9 | Treat like colonization: not a case; reference only |
| R14 | §1.7 / §6.2 vs §4 | Post-operative sepsis is a **mixed** state, so a "post-surgery vs post-surgical sepsis" cohort is sterile-vs-mixed, not sterile-vs-infection | P5 | State that mixed-state arms never satisfy the infection-vs-sterile gate |
| R15 | §0 exclusion codes | `EXCLUDED` needs "a reason code" but no code list exists | P3 | Add a code list (e.g. `NOT_ACUTE`, `NOT_HUMAN`, `IN_VITRO_ONLY`, `OFF_TARGET_SEARCH_HIT`, `DUPLICATE`) |
| R16 | §2.0 rule 5 | Prior antimicrobials are recorded for infection classes only; sterile post-surgical controls were all on broad-spectrum prophylaxis | P1 | Record antimicrobial exposure for every class |
| R17 | §6.1 "research groups" | P1, P2 and P8 share investigators (Tang, McLean, Nepean/Sydney), and P1 is a multicentre sponsor trial | P1, P2, P8 | Define a research group (e.g. shared senior or corresponding author, or shared enrolment site) |
| R18 | §1.6 patient identity | Sample-sheet IDs are reused across sub-experiments with different age and sex, so an ID is not a patient | P5 | Never treat a deposited ID as a patient key across batches; rely on the label-blind duplicate check |

## 4. Form fields that could not be filled

Counted over the 10 series:

| Field(s) | Filled from public metadata or paper | Consequence |
|---|---|---|
| `damage_anchor` at sample level | **0 / 10** | §3.1 axis rests on author or consortium data (Tier 3 / 4 access) |
| `severity_anchor` at sample level | **1 / 10, partial** (P5: shock and survival in the sepsis arm only; group means in 2 other papers) | §3.2 axis rests on author data too |
| `pretreatment_hours`, `pathogen_load` (sample level) | 0 / 10 | S8 and S9 secondaries likely infeasible from public data |
| `draw_route`, `time_to_stabilization` | 1 / 10, 0 / 10 | Pre-analytical covariates will be mostly missing |
| `acquisition` (community vs hospital) | 0 / 10 (P5 is hospital-acquired by design, not per sample) | |
| `known_variants_reported`, `genotype_available` | 0 / 10 | As expected (§1.5) |
| Sample-level age and sex | 3 / 10 (P3, P4, P5) | Most age/sex covariates are cohort-level only |

**Form changes proposed (fields and codes only):** a missing-value convention (`NR` not reported vs `NA` not applicable; the template has none); a `time_anchor` column (R5); a `sample_unit` column (individual / pooled / chip-level GSM, because P9 has 47 GSMs for 25 pools); an `rna_qc_flag` column (P4 has 36 GSMs flagged low quality by the submitter); `total_leukocytes` in the specimen codes (R1).

**Screener prompt (`ai_screener_prompt.md`):** its decision list (`eligibility`, `class`, `label_tier`, `role`, `limited_use_type`) omits §1.8a steps 5 and 6 (strata, same-cohort flag, confounding flag, damage and severity anchor tiers). Without them κ cannot be computed for the flags that decide validation. Add those decision types.

## 5. Problems with the selection rule itself

1. **The prior-art pool cannot fill 3 of 10 slots** (no SARS-CoV-2, fungal or malaria cohort). The fallback worked mechanically but **all three fallback picks were off-target** (RA on abatacept; in vitro dendritic cells; pooled RNA). That is a useful negative result: a keyword search arm returns a lot of noise, and the fungal search returned only 9 hits in total, which is an early warning for the fungal class, not a reason to touch its threshold.
2. **The pilot spends scarce validation candidates.** P1 and P7 are same-cohort infected-vs-sterile cohorts, the first pick for validation under §6.3, and §6.4 rule 1 now bars them from validation forever. Proposed amendment: in future pilots, prefer prior-art cohorts that are *not* same-cohort contrasts, or accept the loss explicitly. (P1 is also a sponsor development cohort for a commercial test, which already weakens it as an independent validation set.)
3. **P10 cannot be matched in advance** ("series-level labels only" is only visible after reading). It matched by luck.
4. **Reference mismatch in the protocol:** the brief cites "Sweeney 2015/2016"; the protocol's [9] is the 2018 *Nature Communications* mortality paper. The 2016 bacterial-vs-viral paper [3] is the relevant prior art for the bacterial/viral axis and is missing from the protocol's source list.

## 6. Environment and access

- ArrayExpress serves its sample sheets (SDRF) only from `ftp.ebi.ac.uk`. It was blocked at first and added to the Research environment on 2026-12-02 (owner-approved); only the SDRF was fetched, no data files.
- `pmc.ncbi.nlm.nih.gov` article pages return a reCAPTCHA to scripts; the PMC OAI service on `www.ncbi.nlm.nih.gov` works.
- E-utilities (`eutils.ncbi.nlm.nih.gov`) worked during this run.

## 7. Not changed

No threshold in `audit_thresholds.yaml` and no §8 default (D-A1 to D-A6) was edited because of pilot counts. The pilot series stay barred from validation (§6.4 rule 1).

## Sources

1. Sweeney, Timothy E., et al. "A Comprehensive Time-Course–Based Multicohort Analysis of Sepsis and Sterile Inflammation Reveals a Robust Diagnostic Gene Set." *Science Translational Medicine*, vol. 7, no. 287, 2015, 287ra71, doi:10.1126/scitranslmed.aaa5993.
2. Sweeney, Timothy E., et al. "A Community Approach to Mortality Prediction in Sepsis via Gene Expression Analysis." *Nature Communications*, vol. 9, 2018, p. 694, doi:10.1038/s41467-018-03078-2.
3. Sweeney, Timothy E., et al. "Robust Classification of Bacterial and Viral Infections via Integrated Host Gene Expression Diagnostics." *Science Translational Medicine*, vol. 8, no. 346, 2016, 346ra91, doi:10.1126/scitranslmed.aaf7165.
4. Sutherland, Allison, et al. "Development and Validation of a Novel Molecular Biomarker Diagnostic Test for the Early Detection of Sepsis." *Critical Care*, vol. 15, no. 3, 2011, R149, doi:10.1186/cc10274.
5. Parnell, Grant, et al. "Aberrant Cell Cycle and Apoptotic Changes Characterise Severe Influenza A Infection—A Meta-Analysis of Genomic Signatures in Circulating Leukocytes." *PLoS ONE*, vol. 6, no. 3, 2011, e17186, doi:10.1371/journal.pone.0017186.
6. Xiao, Wenzhong, et al. "A Genomic Storm in Critically Injured Humans." *Journal of Experimental Medicine*, vol. 208, no. 13, 2011, pp. 2581–90, doi:10.1084/jem.20111354.
7. Tang, Benjamin M. P., et al. "Gene-Expression Profiling of Peripheral Blood Mononuclear Cells in Sepsis." *Critical Care Medicine*, vol. 37, no. 3, 2009, pp. 882–88, doi:10.1097/CCM.0b013e31819b52fd.
8. Alder, Matthew N., et al. "Olfactomedin-4 Is a Candidate Marker for a Pathogenic Neutrophil Subset in Septic Shock." *Critical Care Medicine*, vol. 45, no. 4, 2017, pp. e426–32, doi:10.1097/CCM.0000000000002102.
9. Boldt, Angelica B. W., et al. "The Blood Transcriptome of Childhood Malaria." *EBioMedicine*, vol. 40, 2019, pp. 614–25, doi:10.1016/j.ebiom.2018.12.055.
10. Almansa, Raquel, et al. "Transcriptomic Evidence of Impaired Immunoglobulin G Production in Fatal Septic Shock." *Journal of Critical Care*, vol. 29, no. 2, 2014, pp. 307–09, doi:10.1016/j.jcrc.2013.11.020.

Series records cited by accession: GEO GSE28750, GSE20346, GSE151161, GSE36809, GSE11375, GSE6965, GSE66099, GSE9960, GSE1124, GSE11755; ArrayExpress/BioStudies E-MTAB-1548. All read 2026-12-02. PubMed and PMC were the source for papers 1–10.
