# Paper 1 Dataset Feasibility Audit Protocol

**Version:** 0.1 DRAFT (2026-11-29). Owner edits are expected.
**Phase / step:** Paper 1, Step 2 (internal phases 1–2: dataset curation and confounder assessment)
**Machine-readable thresholds:** `audit_thresholds.yaml`. If this file and the YAML disagree, the YAML wins.
**Extraction form:** `cohort_extraction_template.csv`

## Bottom line

This protocol fixes, **before any cohort is counted**, what counts as each class, which evidence makes a label trustworthy, and how many independent cohorts each class or axis needs to be a primary analysis, a secondary one, or dropped. It also fixes the rule for locking validation cohorts away before any expression data is downloaded. The two hardest gates are the **measured tissue-damage anchor** (without one, the damage axis is circular) and **same-cohort infected-versus-sterile contrasts** (without them, the model learns batch, not biology).

---

## 0. What the audit decides

| Unit | Possible verdicts |
|---|---|
| Each class (bacterial, viral, fungal, sterile) | `PRIMARY`, `SECONDARY`, or `NO_GO` |
| Each axis (tissue damage, systemic severity) | `PRIMARY`, `NARROWED`, `SECONDARY`, or `NO_GO` |
| Each cohort | `DISCOVERY`, `VALIDATION_LOCKED`, `CHALLENGE` (spectrum mismatch), `LIMITED_USE` (fails §1.2 but keeps a pre-specified role, §1.2a), `CATALOG_ONLY` (Paper 2/3), `ACCESS_BLOCKED`, or `EXCLUDED` with a reason code |

**What the verdicts mean.** The exact counts are in §6.1 for classes and §3.1–3.2 for axes; the YAML is authoritative.

| Verdict | Data needed (classes) | What the paper can do with it |
|---|---|---|
| `PRIMARY` | 3+ independent cohorts (2+ research groups), each with 10+ confirmed cases; 100+ cases locked for validation and 100+ for discovery | A headline claim: modeled, externally validated, reported with performance and calibration |
| `SECONDARY` | 2+ cohorts and 30+ pooled cases | Analyzed and reported with confidence intervals, labeled exploratory. No headline claim |
| `NO_GO` | Less than that | Not modeled. Named in the limitations, with the counts that fell short |
| `NARROWED` (axes only) | The damage axis has measured anchors, but only in sterile cohorts | The damage score is reported *within sterile states only*. The "separately estimating damage" claim shrinks to match |

---

## 1. Rules for every class

### 1.1 Sources: what an independent researcher can actually use
Every cohort records `access_tier` and `data_use_terms`. The device goal means **commercial-use terms matter now**, not after publication.

| Tier | Source | Use in Paper 1 | Access for a solo researcher | Commercial / device caveat |
|---|---|---|---|---|
| **1. Open** | NCBI GEO (+ SRA raw reads) | Main search target | None needed | NCBI says it places no restrictions, but submitters may claim IP (check per series) [11] |
| 1. Open | ArrayExpress / BioStudies (+ ENA) | Main search target | None needed | Check per study |
| 1. Open | refine.bio, ARCHS4, recount3 | Uniformly *reprocessed* GEO/SRA data. Saves processing, but provenance must trace back to the original accession, which is what counts for independence | None needed | Inherits the source study's terms |
| 1. Open | Journal supplements, Zenodo, figshare | Sample-level clinical metadata (severity, ISS) that GEO often lacks | None needed | Licence per deposit |
| **2. Login + agreement** | ImmPort | Search target | Accept the user agreement at login [12] | No explicit commercial ban; no re-identification; redistribution only on equivalent terms [12] |
| **3. Ask the authors** | Corresponding authors of eligible cohorts | **Main route to damage and severity anchors** missing from public metadata | Email request; some need a data-use agreement | Whatever the agreement says |
| **4. Institutional only** | dbGaP, EGA, UK Biobank | Logged as `ACCESS_BLOCKED`, not counted | dbGaP needs a PI-rank applicant and an institutional Signing Official [13] | Some dbGaP studies limit use to research or not-for-profit |

Discovery routes: (a) keyword searches of GEO and ArrayExpress per class (section 2); (b) PubMed literature searches for each class, checking each paper's data-availability statement; (c) cohorts cited in the published signature papers [8, 9].

Not used in Paper 1: clinical-only databases with no expression data (e.g., MIMIC), and proteomics repositories (PRIDE; same-sample protein data belongs to Paper 5).

### 1.2 Cohort eligibility (all must hold)
1. Human subjects.
2. Circulating specimen. **Whole blood** (PAXgene, Tempus or similar) is the primary stratum. PBMC and isolated leukocyte subsets are separate strata and are never pooled with whole blood.
3. Genome-wide expression: microarray or bulk RNA-seq. Targeted panels go to `LIMITED_USE` (§1.2a).
4. Class labels at the **sample level**, not just in the series title.
5. Sampling time relative to presentation or insult is reported or can be bounded.
6. At least 10 eligible samples after exclusions.

### 1.2a Limited use: cohorts that fail one or more §1.2 rules
A failed rule does not automatically mean discarding the cohort. It means the cohort keeps **only the uses its flaw can't distort**. Every failed rule is also logged in the deficiency log (§1.10).

| Failed rule | Typical case | Uses it keeps | Never used for |
|---|---|---|---|
| 1. Not human | Mouse CLP, LPS or sterile-injury models | `DIRECTION_CHECK`: do PAMP vs DAMP genes move the same way? Mouse–human concordance is disputed [20, 21], so agreement is weak support and disagreement is not disproof. Mainly feeds Paper 4 | Any count, score weight or performance claim |
| 1. Human, not a clinical cohort | Ex vivo whole blood stimulated with LPS, flagellin, HMGB1 or mtDNA | `MECHANISTIC_REFERENCE`: "pure" PAMP and DAMP programs used to orient the score axes before clinical data is fitted. Pre-specified, discovery side only | Validation; class counts |
| 2. Not circulating | Tissue, BAL, wound fluid | `OTHER_PAPER` (Paper 3 tissue of origin and insult-site biology) | Paper 1 models |
| 2. PBMC or leukocyte subset | Isolated monocytes or neutrophils | `STRATUM_REPLICATION`: does the effect replicate within that stratum? Also cell-type attribution of signals | Pooling with whole blood |
| 3. Targeted panel | NanoString, qPCR panels | `LOCKED_SIGNATURE_VALIDATION`, only if **every** gene of a locked signature is measured. Device-relevant, because a device *is* a panel | Discovery; partial-signature scoring |
| 3. Single-cell RNA-seq | scRNA-seq of blood | `STRATUM_REPLICATION` via pseudobulk; cell-type attribution | Pooling with bulk |
| 4. Series-level labels only | Every sample assumed one class from the title | `SENSITIVITY`: rerun with and without; within-class heterogeneity | Validation; class counts; same-cohort contrasts |
| 5. Timing unknown or unbounded | No time since presentation or insult | `SENSITIVITY` (window-free analyses only) | Validation; anything time-dependent |
| 6. Fewer than 10 eligible samples | Small pilot cohorts | `DIRECTION_CHECK` only | Leave-one-cohort-out folds; validation; counts |

**Rules for all limited-use data**
1. **It never counts** toward any §6 threshold and is never validation-locked.
2. **Every limited use is named before analysis** in the pre-registration. A use not listed here needs a protocol amendment *before* the data is opened.
3. **Primary results must stand without it.** Each one is reported with and without limited-use data. If adding it flips a conclusion, that is reported as fragility, not as a finding.
4. **No down-weighting schemes.** Limited-use data is analyzed separately, never mixed in at a reduced weight, because choosing weights is an unreported analytic choice.
5. **Partial failure is split, not lumped.** If only some samples in a cohort fail (for example, some lack timing), the passing subset stays eligible when it still has 10 or more samples, and the rest go to `LIMITED_USE`.

### 1.3 Population and timing defaults
| Rule | Default | Why |
|---|---|---|
| Age | Adults (18 and over) are primary. Pediatric and neonatal cohorts form a separate stratum. | Host response differs by age, and mixing ages confounds class with age. |
| Window | Within 48 h of presentation (infection) or insult (sterile) | That is the triage moment the device targets. |
| Patients | One sample per patient (the first eligible). Later timepoints are kept for time-course secondaries only. | Repeated samples inflate n and leak across splits. |
| Human challenge or inoculation studies | `CHALLENGE` tier, never discovery or validation | Healthy volunteers with mild illness are a spectrum mismatch. |

### 1.4 Label confidence tiers
| Tier | Meaning | Counts toward thresholds? |
|---|---|---|
| **A** | Microbiologically confirmed, or adjudicated against pre-specified criteria with sample-level evidence | Yes |
| **B** | Clinical diagnosis by the study investigators, with criteria stated | Yes |
| **C** | Label inferred only from the series title or design | No |

### 1.5 Covariates to record for every sample (when available)
**Pre-analytical (blood draw):** draw route (venipuncture, arterial line or central line), tube type (PAXgene, Tempus or EDTA), and time to stabilization or freezing. Ex vivo delays change leukocyte expression.

**Clinical:** age, sex, site/country, platform, time from presentation or insult, prior antimicrobials (antibiotic/antiviral/antifungal), corticosteroids, immunosuppression (which routes the sample to Paper 2), vasopressors, and ICU status.

**Host genetics.** Inherited variation shifts the host response itself: in sepsis, expression QTLs modulate key immune and metabolic response genes [14]. A genetic trait that differs between cohorts can therefore masquerade as a class difference. Record, per cohort:

| Field | What to record | Use in Paper 1 |
|---|---|---|
| `genotype_available` | none / array / WGS / WES, plus the accession | Logged. Genotypes are almost always controlled-access, so expect `ACCESS_BLOCKED` |
| `ancestry_reported` | Reported ancestry or race/ethnicity, and the population sampled | Covariate and stratum. Flags cohorts where ancestry and class are confounded (e.g., all viral cases from one country) |
| `known_variants_reported` | Any immune-relevant variants the authors report (HLA type, known eQTLs) | Recorded only. Too sparse across cohorts to model |
| `sex_check` | Reported sex versus sex inferred from expression (XIST and Y-chromosome genes) | QC: a mismatch flags a mislabeled or swapped sample |

**Hard rule:** do **not** call genotypes from public RNA-seq reads, even though raw reads contain them. It would re-identify participants who consented to expression research, not genetic analysis, and it breaks the ImmPort terms [12]. Genetic stratification of the host response becomes its own question (a Paper 2 candidate), using cohorts with consented genotype access.

**Permitted RNA-level substitute (no individual genotypes):** in Step 3, flag every candidate marker gene with a strong whole-blood cis-eQTL in public *summary* statistics (eQTLGen [16]). These genes vary between people because of genotype, whatever the infection status, which makes them weak device markers. Prefer markers with low genetic variance. Even expression levels alone can predict individual genotypes [15], so expression-derived traits are only ever reported in aggregate.

### 1.6 Independence and duplicates
- Record GSM-level IDs. GEO SuperSeries and re-deposited samples are merged into one cohort.
- "Independent" means different patients, and different sites or research groups where possible.
- A label-blind duplicate check (sample-to-sample correlation only, no labels) is the single permitted use of expression data before the validation lock is registered.

### 1.7 Same-cohort contrast flag
A cohort earns this flag if it holds two or more classes under the same platform and protocol. These cohorts are the only ones that separate biology from batch.

**Why it exists.** In public data, classes usually come from different studies: bacterial cases from one lab, platform and year, trauma cases from another. A classifier that separates them may be detecting the platform, the lab or the population ("batch") rather than biology. Batch correction can't rescue this. When batch and class coincide, correction either erases the class signal or, if class is protected during correction, exaggerates group differences [22].

**What the flag is used for**
1. **Primary evidence.** Effects estimated *within* these cohorts are the unconfounded estimates of infection versus sterile and bacterial versus viral (the §6.2 hard gates).
2. **First pick for validation** (§6.3), because they test the model on the device's real situation: both kinds of patient, one machine, one protocol.
3. **Batch-inflation check.** Compare each effect within these cohorts with the same effect pooled across single-class cohorts. If the pooled effect is much larger, batch is inflating it, and the inflation is reported.

### 1.8 Dual screening: owner plus blinded AI second screener
Owner decision (2026-11-30): every record is screened twice, once by the owner and once by an AI second screener (Claude), against the same written rules in this protocol.

1. **Independent and blind both ways.** Each screener writes its own log (`screening_log_owner.csv`, `screening_log_ai.csv`). The AI never sees the owner's log, and the owner doesn't open the AI log until both are complete.
2. **Evidence or it doesn't count.** Every AI decision must quote the metadata or paper text it rests on, with the field and accession. A decision without a verifiable quote is void and goes straight to adjudication. This guards against the AI inventing metadata.
3. **Reproducible.** The model identifier, the date, and the exact screening instructions (this protocol version plus the prompt, committed to `01_paper1_protocol/audit/ai_screener_prompt.md`) are recorded for every batch.
4. **Agreement reported.** Report Cohen's κ and percent agreement for each decision (eligibility, class, tier, role). If κ is below 0.60 on any decision, the rule behind it is ambiguous. Clarify its wording through a logged amendment, then re-screen that decision for every record.
5. **The owner adjudicates every disagreement** and records the reason and which call held. The AI is never the final word.
6. **Disclosure.** The methods section states "AI-assisted dual screening", names the model, and reports κ and the adjudication tallies. Limitation: an AI screener can share systematic blind spots with the rules it is given, so this is not equivalent to a second human expert. A human second screener for a random subset can still be added later.

### 1.8a Screening criteria and adjudication criteria
**What each screener decides, in this order** (each step applies a rule elsewhere in this protocol; a screener does not invent criteria):

| Step | Decision | Criteria applied |
|---|---|---|
| 1 | Access | §1.1 access tiers. Institutional-only means `ACCESS_BLOCKED` |
| 2 | Eligibility | §1.2 rules 1–6. If any fail, go to §1.2a for `LIMITED_USE`, or §5 for `CATALOG_ONLY` |
| 3 | Class of each sample group | §2.1–2.5 definitions and reclassification rules; §4 for mixed states |
| 4 | Label tier | §1.4 (A, B or C) |
| 5 | Strata | §1.3 (age, window, challenge), §2.2 (SARS-CoV-2), §2.4 (clean sterile versus possible PAMP), specimen stratum |
| 6 | Cohort flags | §1.7 same-cohort contrast, §3.2 class–severity confounding, §3.1 damage-anchor tier, §3.2 severity anchor |
| 7 | Proposed role | §0 cohort roles. Validation assignment waits for §6.3 |

**Adjudication criteria.** When the two screeners disagree, the owner resolves it with these rules, in order, and records which one decided it:

1. **Evidence beats inference.** A call backed by a verbatim quote from the record wins over one that isn't.
2. **Specific source beats general.** Sample-level metadata, then the paper's methods and tables, then the series summary, then the series title. If two sources contradict each other, also log an `INCONSISTENT` deficiency (§1.10).
3. **Specific rule beats general rule.** For example, §2.3's fungal criteria override a generic "infection" label.
4. **When evidence is genuinely balanced, take the conservative call:** the lower tier, `LIMITED_USE` over `DISCOVERY`, not validation-eligible. Conservative means the choice that cannot inflate performance.
5. **If the disagreement comes from rule wording, not evidence,** clarify the rule through a logged amendment and re-apply it to every record (the §1.8 κ rule).

The owner's own first call gets no priority. Overruling either screener requires naming the criterion (1–5) that decided it.

### 1.9 Leakage rule
During the audit, only series descriptions, sample metadata and linked publications are read. **No expression matrix is downloaded until the validation lock is committed and registered** (section 6).

---

### 1.10 Deficiency log (separate document)
Every gap is written to **`deficiency_log.csv`**, kept apart from the cohort register, so the register holds only what the data supports and the log holds everything it doesn't. One row per deficiency, scoped to the whole cohort or to listed GSMs.

| Field | Values |
|---|---|
| `deficiency_type` | `MISSING` (field absent), `BELOW_STANDARD` (present but fails this protocol, e.g. a Tier C label or an unreported sampling window), `INCONSISTENT` (metadata contradicts the paper or itself, e.g. sample counts or a sex-check mismatch), `AMBIGUOUS` (can't tell which class or stratum a sample belongs to), `ACCESS_LIMITED` (exists but is controlled or held by the authors) |
| `field` and `standard_ref` | The extraction-form column affected, and the protocol section it fails (e.g. `damage_anchor`, §3.1) |
| `impact` | `BLOCKS_ELIGIBILITY`, `DOWNGRADES_TIER`, `LIMITS_AXIS` (excludes the cohort from the damage or severity axis only), `COVARIATE_ONLY` |
| `remedy` | `AUTHOR_REQUEST`, `DERIVE` (recoverable from the paper or supplement, with the source cited), `ACCEPT_AS_LIMITATION`, `EXCLUDE` |
| `status` | `OPEN`, `REQUESTED` (with date), `RESOLVED` (with source), `CLOSED_UNRESOLVED` |

Rules:
1. **Missing is not negative.** A missing viral test is not a negative viral test. No label or covariate is ever imputed. The sample is downgraded or excluded as the `impact` field says.
2. **Author requests go out in batches, one per research group**, so every open `AUTHOR_REQUEST` row for that group goes in a single email. Requests unanswered after 30 days become `CLOSED_UNRESOLVED`.
3. **The log feeds the paper:** open rows become the limitations section and the PROBAST+AI applicability judgments, and the summary counts go in `audit_report.md`.

## 2. Class protocols

### 2.0 Rules shared by every infection class
1. **Which diagnosis counts.** The label is the study's *final* adjudicated diagnosis. The diagnosis at sampling is recorded too, and any difference is logged. The device only sees the patient at sampling, so a large gap between the two is itself a finding.
2. **Colonization is not infection.** An organism from a non-sterile site without a compatible syndrome doesn't count. A respiratory virus detected in the upper airway alone is Tier B at most, because asymptomatic detection is common [23].
3. **Blood-culture contaminants.** A single positive culture of a common skin commensal (coagulase-negative staphylococci, *Corynebacterium*, *Bacillus*, *Cutibacterium*, viridans streptococci) without a confirming repeat is treated as a contaminant, not Tier A [24].
4. **Culture-negative sepsis is expected to be large.** In US data, 47% of severe-sepsis admissions had no identified organism [25]. These go to *infection, unspecified* (§2.1): they count for infection versus sterile only, and the bucket's size is reported.
5. **Prior antimicrobials.** Record hours of effective therapy before sampling. More than 24 h is a flagged stratum, because treatment can blunt the pathogen signal.
6. **Pathogen load.** Record it wherever available: bacterial DNA load, blood-culture time-to-positivity, viral load or Ct, parasitemia. In severe malaria, up to 99% of the host's differential expression was driven by parasite load [26]. Without load as a covariate, a "PAMP score" may only be measuring burden.
7. **Polymicrobial infection.** Several organisms of the same kingdom stay in their class. Organisms from different kingdoms (for example bacterial plus viral) go to **mixed** (§4).

### 2.1 Bacterial infection (planned primary)
- **Definition:** acute bacterial infection with a systemic host response, either sepsis under Sepsis-3 [1] or bacterial infection seen in the ED or as an inpatient.
- **Tier A:** culture- or PCR-confirmed pathogen from a clinically compatible site, with a viral workup that is negative or not reported.
- **Tier B:** bacterial infection adjudicated by investigators.
- **Reclassified:**
  - Viral co-detection goes to **mixed** (section 4).
  - "Sepsis" with no stated etiology goes to **infection, unspecified**. It counts for infection versus sterile, not for bacterial versus viral.
  - *M. tuberculosis* and other chronic infections go to `CATALOG_ONLY` (Paper 2).
- **Subtypes recorded:** Gram-positive, Gram-negative, anaerobe, and atypical or intracellular (*Mycoplasma*, *Legionella*, *Chlamydia*, *Rickettsia*, *Leptospira*); toxin-mediated disease (toxic shock) flagged.
- **Source site:** lung, urinary, abdominal, skin and soft tissue, primary bloodstream, CNS, other or unknown.
- **Acquisition:** community versus hospital-acquired.
- **Record:** pathogen, site, Gram class, antibiotic exposure before sampling, pathogen load, severity anchors.

### 2.2 Viral infection (planned primary)
- **Definition:** acute symptomatic viral infection in a hospital or ED setting.
- **Tier A:** PCR, antigen or serology confirmation, with bacterial testing negative.
- **Tier B:** viral infection adjudicated by investigators.
- **Reclassified:**
  - Challenge studies go to `CHALLENGE`.
  - Chronic viral infection (HIV, HBV, HCV) goes to `CATALOG_ONLY`.
  - Bacterial co-detection goes to **mixed**.
- **Subtypes recorded:** influenza, RSV, SARS-CoV-2, other respiratory viruses (hMPV, parainfluenza, adenovirus, rhinovirus/enterovirus), arboviral or systemic viruses (e.g. dengue), and primary herpesvirus infection.
- **Special cases:** rhinovirus as the only finding is Tier B at most (frequently asymptomatic [23]). CMV, EBV or HSV *reactivation* in critically ill patients is not a viral-class case; it goes to **mixed** or Paper 2 (altered host).
- **SARS-CoV-2 cap:** COVID-19 deposits could swamp this class. The viral class needs **at least 2 non-SARS-CoV-2 cohorts** to reach PRIMARY. SARS-CoV-2 is reported as its own stratum, and at most 50% of viral discovery cases may be SARS-CoV-2.

### 2.3 Fungal infection (conditional primary)
- **Definition:** invasive fungal disease.
- **Tier A:** *proven* under the EORTC/MSGERC 2020 criteria [2], or candidemia confirmed by blood culture.
- **Tier B:** *probable* under EORTC/MSGERC 2020.
- **Excluded:** *possible* cases, colonization, and mucocutaneous-only disease.
- **Subtypes recorded:** *Candida* (candidemia or invasive candidiasis), *Aspergillus*, Mucorales, *Pneumocystis*, *Cryptococcus*, endemic mycoses. Expect them to be pooled for analysis because counts will be small.
- **Known confound:** most invasive fungal disease occurs in immunocompromised hosts (hematologic malignancy, transplant, neutropenia). Host status must be recorded. If fungal cases are nearly all immunocompromised and the comparators are not, "fungal" cannot be separated from "immunosuppressed", and the class drops to SECONDARY at most, whatever the counts.

### 2.4 Sterile inflammation (planned primary)
- **Definition:** a systemic inflammatory response to a non-infectious insult.
- **Subtypes recorded:** trauma (with ISS [4]), burns (with TBSA), major surgery (including cardiopulmonary bypass), acute pancreatitis (non-infected, revised Atlanta [3]), ischemia–reperfusion or cardiac arrest, acute myocardial infarction, stroke (ischemic, hemorrhagic or subarachnoid), rhabdomyolysis, non-infectious acute liver failure (e.g. acetaminophen), heat stroke, pulmonary embolism, sickle-cell vaso-occlusive crisis, transfusion reactions, non-infectious ARDS (e.g. aspiration), obstetric syndromes (preeclampsia, HELLP), envenomation or poisoning, and non-infectious ICU SIRS.
- **Tier A:** insult documented, infection excluded at sampling (negative cultures or adjudication), and the sample taken before any documented secondary infection.
- **Tier B:** "non-infectious SIRS" as labeled by investigators.
- **Reclassified:**
  - Autoimmune flare and malignancy-associated inflammation go to `CATALOG_ONLY` (Paper 2).
  - Iatrogenic or host-driven hyperinflammation (CAR-T cytokine release syndrome, HLH/MAS) and drug reactions (e.g. DRESS) go to `CATALOG_ONLY` (Paper 2). They are sterile, but the host is altered or the trigger is a drug.
  - Later secondary infection goes to **mixed** (time-course).
- **Diversity rule:** to reach PRIMARY, sterile cases must span **at least 2 insult subtypes**, and no single subtype may supply more than 70% of cases. Otherwise "sterile" just means "trauma".
- **Insult-site microenvironment ("is sterile really sterile?").** Many "sterile" insults open a route for microbial products. Plasma endotoxin rose in all 48 patients in one cardiopulmonary-bypass study [17], although another study found none when perfusion was kept adequate [18]. A sterile label that hides PAMP exposure would contaminate the DAMP reference. Record per sample:

  | Insult | Record | "Clean sterile" (DAMP-only reference) |
  |---|---|---|
  | Surgery | Procedure, then derive the wound class (I clean / II clean-contaminated / III contaminated / IV dirty) **from the procedure**, not the chart's documented class, which disagreed with diagnosis-based class in 92% of cases in one audit [19]. Also record approach (open, laparoscopic or endovascular), duration, CPB yes/no and minutes | Class I, no CPB |
  | Trauma | Open versus closed injury, hollow-viscus injury, open fractures | Closed, no hollow-viscus injury |
  | Burns | TBSA, hours since burn (wounds colonize over days) | Sampled ≤ 48 h |
  | Pancreatitis | Necrosis present, and whether it is infected | No infected necrosis |
  | Ischemia / cardiac arrest | Gut ischemia suspected (translocation risk) | No gut ischemia |

  Samples outside the "clean sterile" column stay in the sterile class but form a **`sterile_possible_PAMP` stratum**. This doubles as a built-in biological test: if the PAMP score separates the two (higher in class II–IV surgery and open trauma than in clean sterile), that is independent evidence the PAMP axis tracks real microbial-product exposure rather than inflammation in general.

### 2.5 Healthy and non-inflamed controls (reference only)
These are used only for normalization and sanity checks. They are **never** counted in a primary contrast and **never** used to report diagnostic performance, because healthy-control comparisons inflate AUROC and do not match the triage setting.

---

### 2.6 Parasitic infection: malaria (planned SECONDARY)
- **Why include it:** a pathogen class that is neither bacterial nor viral, with blood-transcriptome cohorts available. It tests whether the PAMP axis generalizes beyond the two classes it will mostly be trained on.
- **Tier A:** microscopy, rapid diagnostic test or PCR confirmation with parasitemia quantified. **Tier B:** clinical malaria adjudicated by investigators.
- **Record:** species (*P. falciparum* or other), parasitemia, severe versus uncomplicated, age, country.
- **Why only secondary:** cohorts are mostly children in endemic regions, so age and geography are confounded with the class, and the clinical setting differs from the device's target ED/ICU. Parasite load must be a covariate [26].
- Other parasitic infections are logged as `CATALOG_ONLY`.

### 2.7 Coverage safeguards: catching classes nobody anticipated
A class list written from memory will miss something. These five rules let the data reveal missing classes before any model is built.

1. **Class-agnostic search arm.** Besides the per-class searches, one search ignores class entirely: acute or critical illness in blood (sepsis, SIRS, systemic inflammation, critically ill, ICU, emergency department, febrile, fever of unknown origin). It surfaces conditions the class searches can't, because they weren't imagined.
2. **`UNMAPPED` bucket.** Any record of acute systemic inflammation that fits no class is logged as `UNMAPPED` with its condition, never silently excluded.
3. **Trigger rule.** An unmapped condition found in **at least 2 cohorts with at least 10 cases each** triggers a logged class-addition amendment, written and committed *before any expression data is opened*. Below that, it stays `CATALOG_ONLY` and its counts are reported.
4. **Ontology mapping.** Every cohort's condition is mapped to a standard disease-ontology term (MONDO), so coverage is checked against a full taxonomy rather than our memory.
5. **Completeness table at audit close.** Cross-tabulate pathogen kingdoms (bacteria, viruses, fungi, protozoa, helminths) and sterile-insult categories against what was found. Every empty cell is marked either *searched, none found* or *not searched*. Reviewers see the gaps instead of discovering them.

**Already added by applying this rule:**
- **Pure-PAMP references in living humans:** experimental endotoxin challenge in volunteers [27] and vaccination-response cohorts. Both are PAMP-like stimuli with no tissue damage and no real infection, and go to `LIMITED_USE` → `MECHANISTIC_REFERENCE` (§1.2a).
- **Other parasites** (babesiosis, visceral leishmaniasis, toxoplasmosis, *Strongyloides* hyperinfection) and **mycobacteria** (TB, non-tuberculous): `CATALOG_ONLY`, counted in the completeness table.

## 3. Axis protocols

### 3.1 Tissue damage (the novelty axis and the highest risk)
- **Anchors** must be measured at the sample level, at or near sampling: ISS [4], burn TBSA, surgical magnitude (procedure, duration, bypass time), CK, LDH, troponin, AST/ALT, and cell-death markers (cfDNA, histones, HMGB1) where available. The trauma cohort in [10] is the type case.
- **Excluded as damage anchors:** SOFA components (creatinine, bilirubin, platelets, PaO₂/FiO₂, MAP, GCS). These measure organ *dysfunction*, which belongs to the severity axis. Mixing them makes the two axes collinear by construction.
- **Anchor tiers:** A = continuous measured value; B = categorical (for example, surgery type); C = none.
- **Thresholds:**
  - `PRIMARY`: at least 2 independent cohorts with an A-tier anchor and at least 30 anchored samples each (1 of them validation-locked), **plus** at least 1 infected cohort with an A- or B-tier anchor, so orthogonality to the pathogen axis can be tested.
  - `NARROWED`: the A-tier condition is met, but anchors exist only in sterile cohorts. Damage is then estimated *within sterile states only*, and the paper's "separately estimating" claim narrows to match.
  - `NO_GO`: fewer than 2 anchored cohorts. The damage score is not reported as a measurement.

### 3.2 Systemic severity (confounder first, outcome second)
- **Anchors:** SOFA [1], APACHE II, septic shock or vasopressor use, ICU admission, 28-day mortality.
- **Role:** severity is mainly the confounder to stratify or adjust for. As a standalone output it is not novel [9].
- **Confounding check:** record the severity distribution per class within each cohort. Flag a cohort as `CLASS_SEVERITY_CONFOUNDED` if one class is entirely ICU and another entirely ward or elective. Flagged cohorts may not be validation-locked for etiology claims.
- **Thresholds:**
  - `PRIMARY`: at least 3 cohorts with sample-level severity covering at least 2 classes, including at least 1 sterile cohort.
  - `SECONDARY`: 2 cohorts.
  - `NO_GO`: fewer.

---

## 4. Mixed states (Paper 1 secondary)
- **States recorded:** bacterial plus viral coinfection; infection plus major tissue damage (post-trauma or post-operative infection); sterile insult followed by later secondary infection (time-course).
- **No GO gate.** These states test whether the model avoids forcing mutually exclusive classes. They are included as a secondary test if at least 1 cohort has 20 or more mixed cases.

### 4.1 Secondary analyses register
**What "secondary" means:** pre-specified here, analyzed with confidence intervals, labeled exploratory in the paper, and never allowed to change or rescue a primary conclusion. A secondary analysis not on this list needs a logged amendment *before* its data is opened.

| ID | Analysis | Source rule |
|---|---|---|
| S1 | Fungal class, if its verdict is SECONDARY | §2.3 |
| S2 | Malaria as a non-bacterial, non-viral PAMP test | §2.6 |
| S3 | Mixed states (coinfection; infection plus damage; later secondary infection) | §4 |
| S4 | *Infection, unspecified* (culture-negative): infection versus sterile only | §2.0 rule 4 |
| S5 | Bacterial subtypes: Gram-positive versus Gram-negative; by source site | §2.1 |
| S6 | Viral subtypes, including SARS-CoV-2 versus other viruses | §2.2 |
| S7 | Clean sterile versus `sterile_possible_PAMP`: does the PAMP score detect hidden microbial exposure? | §2.4 |
| S8 | Pathogen-load dose–response: does the PAMP score rise with load? | §2.0 rule 6 |
| S9 | Antimicrobial pretreatment over 24 h | §2.0 rule 5 |
| S10 | Time course (samples after the 48 h window) | §1.3 |
| S11 | Pediatric, PBMC and leukocyte-subset strata | §1.3, §1.2 |
| S12 | Severity as a standalone output | §3.2 |
| S13 | Any class or axis whose audit verdict is SECONDARY | §6.1 |

## 5. Paper 2 and Paper 3 classes (catalog only)
- **Paper 2:** autoimmune or autoinflammatory flare, malignancy-associated inflammation, immunosuppressed hosts (transplant, neutropenia, chemotherapy, chronic steroids), and chronic infection (HIV, TB).
- **Paper 3:** tissue of origin (trauma, ischemia, surgery, and organ-specific injury such as MI, stroke, AKI and ARDS).
- **Handling:** logged on the same form during this audit, because the search finds them anyway. They get no thresholds now and are **never used in Paper 1 discovery or validation**. Their expression data stays unread, which keeps them clean for Paper 2.

---

## 6. Thresholds and validation lock

### 6.1 Class verdicts
| Verdict | Rule (all parts must hold) |
|---|---|
| `PRIMARY` | At least 3 independent eligible cohorts, each with 10 or more Tier A/B cases in the window, from at least 2 research groups; **and** a locked validation pool of at least **100 cases** of the class (the minimum in [5]; tailored calculation per [6] in Step 3); **and** a discovery pool of at least 100 cases |
| `SECONDARY` | At least 2 cohorts and at least 30 pooled cases. Reported with CIs and labeled exploratory |
| `NO_GO` | Anything less. Mentioned in limitations only |

### 6.2 Global hard gates
- **Infection versus sterile:** at least **2 same-cohort contrast cohorts** (1 discovery, 1 validation-locked). If this fails, the infection-versus-sterile claim is downgraded to "not separable from batch in available data".
- **Bacterial versus viral:** the same rule.

### 6.3 Validation lock rule
Applied once the audit closes, before any expression download:
1. Consider only `PRIMARY`-eligible classes and cohorts not flagged `CLASS_SEVERITY_CONFOUNDED`.
2. Assign validation cohorts in this order of preference: (a) same-cohort contrast cohorts; (b) a platform, country or site that differs from most of the discovery set; (c) then random draws with a recorded seed, until each class's validation target is met while discovery stays at or above its own target.
3. Write `validation_lock.yaml` (GSE IDs, GSM counts, seed), commit it, record its SHA-256, and file it in the OSF pre-registration.
4. Validation expression data is downloaded only after the model is frozen in Step 3.

---

### 6.4 Pilot run (before the freeze)
**Purpose:** test the *process*, not the thresholds. The questions are whether the form fields can actually be filled from real metadata, whether each rule gives one clear answer, whether the AI screener's evidence quoting works, and how long one cohort takes.

**Size and scope:** 8–10 series, metadata and linked papers only. No expression data (§1.9).

**Selection:** one series per rule path, picked from cohorts cited in the prior-art papers [8, 9] before any of their metadata is read, so the pilot set isn't chosen for convenience.

| Slot | Exercises |
|---|---|
| P1 | Same-cohort infected + sterile (§1.7, §6.2) |
| P2 | Same-cohort bacterial + viral (§2.0–2.2) |
| P3 | SARS-CoV-2 cohort (§2.2 cap) |
| P4 | Trauma with injury scores (§3.1 damage anchor) |
| P5 | Surgery or bypass (§2.4 insult-site rules) |
| P6 | Fungal (§2.3) |
| P7 | Pediatric (§1.3 stratum) |
| P8 | PBMC or targeted panel (§1.2a limited use) |
| P9 | Malaria (§2.6) |
| P10 | Series-level labels only (§1.2a, §1.10 deficiency log) |

**Consequences:**
1. Pilot cohorts are read in detail, so they **can never be validation-locked**. They may still be used for discovery.
2. **What may change after the pilot:** rule wording, form fields, codes, and the AI screener instructions.
3. **What may not change because of pilot counts:** the §8 defaults and §6 thresholds. A threshold may change only for a documented feasibility reason (for example, a required field is never reported anywhere), never to make a class pass.
4. Every change is logged as a pilot amendment in `pilot_report.md`, which also reports owner–AI κ, the ambiguous rules found, and the time per cohort.

## 7. Audit outputs
| File | Content |
|---|---|
| `cohort_register.csv` | One row per cohort × class (columns in `cohort_extraction_template.csv`) |
| `screening_log_owner.csv`, `screening_log_ai.csv` | Each screener's independent decisions with reason codes (AI rows carry quoted evidence) |
| `adjudication_log.csv` | Every disagreement, the final call, and the reason |
| `deficiency_log.csv` | Every missing, sub-standard, inconsistent or access-limited item, with impact and remedy (section 1.10) |
| `audit_report.md` | Verdict per class and axis, PRISMA-style flow counts, κ, confounding flags |
| `validation_lock.yaml` | Locked validation cohorts, seed, hash |

The study is evaluated against PROBAST+AI [7]. This audit covers its *participants and data sources* and *outcome* domains.

## 8. Defaults the owner may change

These six settings are judgment calls: no paper or standard fixes them. They must be locked **before** any cohort is counted, so they can't be tuned (even unintentionally) to make a class pass. After the freeze they can change only through a logged, disclosed amendment.
| ID | Default |
|---|---|
| D-A1 | Adults only for primary analyses |
| D-A2 | Whole blood only for primary analyses |
| D-A3 | 48 h sampling window |
| D-A4 | SARS-CoV-2 cap of 50% and at least 2 non-SARS-CoV-2 viral cohorts |
| D-A5 | 100 / 100 / 30 case thresholds and the 3-cohort / 2-group rule |
| D-A6 | Sterile diversity rule (at least 2 subtypes, at most 70% from one) |

---

## Sources
1. Singer, Mervyn, et al. "The Third International Consensus Definitions for Sepsis and Septic Shock (Sepsis-3)." *JAMA*, vol. 315, no. 8, 2016, pp. 801–10. PMID 26903338.
2. Donnelly, J. Peter, et al. "Revision and Update of the Consensus Definitions of Invasive Fungal Disease From the European Organization for Research and Treatment of Cancer and the Mycoses Study Group Education and Research Consortium." *Clinical Infectious Diseases*, vol. 71, no. 6, 2020, pp. 1367–76. PMID 31802125.
3. Banks, Peter A., et al. "Classification of Acute Pancreatitis—2012: Revision of the Atlanta Classification and Definitions by International Consensus." *Gut*, vol. 62, no. 1, 2013, pp. 102–11. PMID 23100216.
4. Baker, Susan P., et al. "The Injury Severity Score: A Method for Describing Patients with Multiple Injuries and Evaluating Emergency Care." *Journal of Trauma*, vol. 14, no. 3, 1974, pp. 187–96. PMID 4814394.
5. Collins, Gary S., et al. "Sample Size Considerations for the External Validation of a Multivariable Prognostic Model: A Resampling Study." *Statistics in Medicine*, vol. 35, no. 2, 2016, pp. 214–26. doi:10.1002/sim.6787.
6. Riley, Richard D., et al. "Evaluation of Clinical Prediction Models (Part 3): Calculating the Sample Size Required for an External Validation Study." *BMJ*, vol. 384, 2024, e074821. doi:10.1136/bmj-2023-074821.
7. Moons, Karel G. M., et al. "PROBAST+AI: An Updated Quality, Risk of Bias, and Applicability Assessment Tool for Prediction Models Using Regression or Artificial Intelligence Methods." *BMJ*, vol. 388, 2025, e082505. doi:10.1136/bmj-2024-082505.
8. Sweeney, Timothy E., et al. "A Comprehensive Time-Course–Based Multicohort Analysis of Sepsis and Sterile Inflammation Reveals a Robust Diagnostic Gene Set." *Science Translational Medicine*, vol. 7, no. 287, 2015, 287ra71. PMID 25972003.
9. Sweeney, Timothy E., et al. "A Community Approach to Mortality Prediction in Sepsis via Gene Expression Analysis." *Nature Communications*, vol. 9, 2018, p. 694. PMID 29449546.
10. Xiao, Wenzhong, et al. "A Genomic Storm in Critically Injured Humans." *Journal of Experimental Medicine*, vol. 208, no. 13, 2011, pp. 2581–90. PMID 22110166.
11. "GEO Disclaimer." *Gene Expression Omnibus*, National Center for Biotechnology Information, www.ncbi.nlm.nih.gov/geo/info/disclaimer.html. (Wording cited from memory: the site blocked automated retrieval on 30 Nov. 2026. Confirm in a browser before relying on it.)
12. "User Agreement for the NIAID Immunology Database and Analysis Portal (ImmPort)." *ImmPort*, National Institute of Allergy and Infectious Diseases, docs.immport.org/home/agreement/. Accessed 30 Nov. 2026.
13. "Data Access Requests." *dbGaP FAQs*, National Center for Biotechnology Information, dbgap.ncbi.nlm.nih.gov/FAQs/data-access-requests/. Accessed 30 Nov. 2026.
14. Davenport, Emma E., et al. "Genomic Landscape of the Individual Host Response and Outcomes in Sepsis: A Prospective Cohort Study." *Lancet Respiratory Medicine*, vol. 4, no. 4, 2016, pp. 259–71. doi:10.1016/S2213-2600(16)00046-1.
15. Schadt, Eric E., et al. "Bayesian Method to Predict Individual SNP Genotypes from Gene Expression Data." *Nature Genetics*, vol. 44, no. 5, 2012, pp. 603–08. PMID 22484626.
16. Võsa, Urmo, et al. "Large-Scale cis- and trans-eQTL Analyses Identify Thousands of Genetic Loci and Polygenic Scores That Regulate Blood Gene Expression." *Nature Genetics*, vol. 53, no. 9, 2021, pp. 1300–10. PMID 34475573.
17. Neuhof, C., et al. "Endotoxemia and Cytokine Generation in Cardiac Surgery in Relation to Flow Mode and Duration of Cardiopulmonary Bypass." *Shock*, vol. 16, suppl. 1, 2001, pp. 39–43. doi:10.1097/00024382-200116001-00008.
18. Quigley, R. L., et al. "Cardiopulmonary Bypass with Adequate Flow and Perfusion Pressures Prevents Endotoxaemia and Pathologic Cytokine Production." *Perfusion*, vol. 10, no. 1, 1995, pp. 27–31. doi:10.1177/026765919501000106.
19. Levy, Shauna M., et al. "Quality Check of a Quality Measure: Surgical Wound Classification Discrepancies Impact Risk-Stratified Surgical Site Infection Rates in Pediatric Appendicitis." *Journal of the American College of Surgeons*, vol. 217, no. 6, 2013, pp. 969–73. doi:10.1016/j.jamcollsurg.2013.07.398.
20. Seok, Junhee, et al. "Genomic Responses in Mouse Models Poorly Mimic Human Inflammatory Diseases." *Proceedings of the National Academy of Sciences*, vol. 110, no. 9, 2013, pp. 3507–12. PMID 23401516.
21. Takao, Keizo, and Tsuyoshi Miyakawa. "Genomic Responses in Mouse Models Greatly Mimic Human Inflammatory Diseases." *Proceedings of the National Academy of Sciences*, vol. 112, no. 4, 2015, pp. 1167–72. PMID 25092317.
22. Nygaard, Vegard, et al. "Methods That Remove Batch Effects While Retaining Group Differences May Lead to Exaggerated Confidence in Downstream Analyses." *Biostatistics*, vol. 17, no. 1, 2016, pp. 29–39. PMID 26272994.
23. Jartti, Tuomas, et al. "Identification of Respiratory Viruses in Asymptomatic Subjects: Asymptomatic Respiratory Viral Infections." *Pediatric Infectious Disease Journal*, vol. 27, no. 12, 2008, pp. 1103–07. PMID 18978518.
24. Hall, Keri K., and Jason A. Lyman. "Updated Review of Blood Culture Contamination." *Clinical Microbiology Reviews*, vol. 19, no. 4, 2006, pp. 788–802. PMID 17041144.
25. Gupta, Shipra, et al. "Culture-Negative Severe Sepsis: Nationwide Trends and Outcomes." *Chest*, vol. 150, no. 6, 2016, pp. 1251–59. doi:10.1016/j.chest.2016.08.1460.
26. Lee, Hyun Jae, et al. "Integrated Pathogen Load and Dual Transcriptome Analysis of Systemic Host-Pathogen Interactions in Severe Malaria." *Science Translational Medicine*, vol. 10, no. 447, 2018, eaar3619. doi:10.1126/scitranslmed.aar3619.
27. Calvano, Steve E., et al. "A Network-Based Analysis of Systemic Inflammation in Humans." *Nature*, vol. 437, no. 7061, 2005, pp. 1032–37. PMID 16136080.
