# Work phases in `model.ipynb`

This is a log of the revision of [model.ipynb](../model.ipynb), as of 2026-12-13. It follows the 11-step workflow from Lecture 9 ("Solution practice"): understand the data and the task, build a simple model, evaluate it, **understand its errors**, derive improvements, build an improved model, and compare. Each change is its own small commit.

Metrics:
- **AP** (average precision) is the threshold-free selection metric (Lecture 9, p. 81).
- **Diagnostic cutoff:** the 99th percentile of the Normal validation scores, which gives about 1% false alarms. This is the same rule as in the course notebooks 07a and 09b.
- **False alarm (FP):** a Normal input above the cutoff.
- **Missed DoS (FN):** a DoS input below the cutoff.

## Phase 0 – Preparation

| Commit | Change |
|---|---|
| `0912c7f` | The AI-generated notebook is now called `modeling_ki_generated.ipynb`, and the links in `skills/` are updated. |

Outside the repository, the photo of the Lecture 9 slide is now called `Lecture09_solution_practice_11_step_workflow.jpeg`.

## Phase 1 – Error analysis for every family

**Goal:** for each model family, understand *where* it fails at the diagnostic cutoff (Lecture 9, pp. 96–100). Before this phase, only PCA and the autoencoder had an error analysis.

| Commit | Change |
|---|---|
| `c278c9e` | `analyze_errors` also works without per-feature contributions. Families such as Isolation Forest and LOF need this, because their score cannot be split by feature. |
| `350d16f` | The error-analysis helpers moved from the PCA section to the shared setup cells. |
| `8267b21` | Error analysis for linear regression (1.9); recap 1.7 filled in. |
| `93c45cf` | Error analysis for Isolation Forest (3.4); recap 3.2 filled in. |
| `43f5447` | Error analysis for LOF (4.5); recap 4.3 filled in. |
| `d88e05d` | Error analysis for the One-Class SVM (5.5); recap 5.3 filled in. |
| `406450a` | Error analysis for the Gaussian mixture model (8.5); recap 8.2 filled in. |
| `1242b96` | Error analysis for logistic regression as the supervised benchmark (2.3). |
| `6efc6a6` | Comparison across all families (9.1): error rates for the groups that stood out, plus recall and precision at cutoffs on the 95th, 99th and 99.9th percentiles. |

Each analysis shows:
- the number of false alarms and missed DoS,
- the groups with the highest false-alarm or miss rates,
- scatter plots of feature pairs with every error overlaid,
- examples and a short findings cell.

Main findings:
- **Easy:** DoS on protocols that never occur in Normal training. Almost every family catches it, except Isolation Forest.
- **Hard:** DoS on protocols that do occur in training, especially TCP/FIN and HTTP. Every family misses it, including the supervised model. This points to a limit of the 13 features in use.
- **False alarms** come from different rare Normal groups depending on the family, for example ARP/CON, rare protocols or UDP/INT.

Phase 1 was merged into `master` through PR #1 (`f7c0498`).

## Phase 2 – Checking and correcting the experimental setup

**Goal:** check whether the numbers hold up before trying to improve them. Phase 2 was more than minor fixes: the data split was rebuilt from scratch, and as a result **every result changed**.

### 2a – Descriptions aligned with the code

| Commit | Change |
|---|---|
| `b63725e` | Three descriptions were wrong: the outdated split note and the contamination values for LOF and Isolation Forest. Contamination does not change the scores, and therefore not the AP either. |

### 2b and 2c – Duplicates found and their effect measured

| Commit | Change |
|---|---|
| `4f334b5` | Duplicate check: in the old random row split, 77% of the DoS rows in validation and test repeated an input from `train_pool`. 24 inputs occurred with both labels. |
| `e390212` | Evaluation on validation rows without duplicates only. Recall of the leading families fell from 0.73–0.82 to 0.12–0.27, and the ranking of the families changed. |

### New split by input groups

Decision:
- Identical inputs always fall into the same partition.
- Groups with both labels (24 groups, 782 rows) are excluded.
- Training keeps every row.
- Validation and test count each distinct input once.
- A row-weighted AP is reported as a secondary figure.

Rationale: UNSW-NB15 has no timestamps or host information, so this is the strongest separation available. The repeats come from a testbed with only a few attack scripts, and there is no evidence that they reflect real traffic.

| Commit | Change |
|---|---|
| `272ccba` | Split rebuilt. |
| `52eea17` … `36ceff0` | One commit per section (1–10): new outputs, with recaps and findings rewritten. Section 9.2 is now the row-weighted AP comparison. |

Consequences:
- The DoS share in validation drops from 15% to 5.6%, so a random ranking now scores an AP of 0.056.
- Validation AP of the novelty families is now 0.12 to 0.51, down from 0.34 to 0.90.
- The autoencoder's test AP is now 0.545 ± 0.026, down from 0.905.

### 2e – PCA scores checked

| Commit | Change |
|---|---|
| `746e5ed` | The tiny PCA scores (about 1e-10) are **not rounding errors**: an independent solver gives the same AP. With 29 of 31 components, however, PCA works almost only as a detector for rare categories. 98.8% of inputs score below 1e-6, and within that group the AP is only 0.125. |

### 2f – One-Class SVM tuned in the open

| Commit | Change |
|---|---|
| `1ce7255` | The untraceable "previously tuned" candidate is replaced by a grid of its own (raw values + RobustScaler). The log grid now goes up to gamma 1. Result: AP 0.250 → **0.499**, almost level with the autoencoder (0.505 ± 0.027). The One-Class SVM has the lowest miss rate (49%) and is clearly the best family on DoS over known protocols. The best gamma again lies at the edge of the grid. |

### 2d – Test with a frozen cutoff

| Commit | Change |
|---|---|
| `c19b7ea` | The cutoff is set per seed on validation only and applied unchanged to the test (10.1). Autoencoder on the test: false-alarm rate 0.98% ± 0.10%, recall 0.42 ± 0.03, precision 0.72 ± 0.01. The 1% calibration therefore holds on new inputs. |

### How realistic are the duplicates, and how should they count?

Repeated inputs are almost all tiny flows: 78% of repeated Normal rows and 89% of repeated DoS rows have at most two packets. For such flows, packet counts, bytes and a microsecond-rounded duration fix nearly all 13 features, so identical values are natural. Real networks have them too (DNS queries, SYNs to closed ports, ARP, health checks, floods). How *often* a pattern repeats is not realistic here: the largest DoS groups are one `unas` pattern (2 packets, 200 bytes, 3–10 µs) with up to 1,671 copies, which reflects how long the testbed ran a script. Merging the two CSV files is not the cause (only 451 of 4,051 repeated Normal groups and 135 of 1,043 DoS groups span both files).

Two decisions are kept apart:

- **Grouped split (leakage).** Needed for the supervised benchmark and for the question "does the model detect patterns it has not seen?". For novelty models it is slightly strict on the Normal side: a common Normal pattern whose copies all land in test looks artificially new (row-weighted test false-alarm rate 3.1% vs 0.98% per distinct input). Deduplicating only part of a group would not fix leakage, because one copy on each side is enough.
- **Weighting in validation and test.** Identical inputs get identical scores, so repeats add weight, not evidence. Row weighting rests on about 20 effective DoS inputs (Kish), distinct inputs on 1,153, and 1 + log(count) on 821. The primary metric stays the distinct-input AP. `1 + log(count)` is the fixed secondary per-flow view (no free parameter, so it cannot be tuned to the results); a cap at k copies was rejected because k would be arbitrary.

| Commit | Change |
|---|---|
| commit that adds this section | 9.2 reports the effective number of DoS inputs and AP under three weightings: distinct inputs, 1 + log(count) and row count. The autoencoder is the best novelty family and Isolation Forest the worst under all three; the AP level and the middle ranks (LOF, Gaussian mixture, PCA) depend on the weighting. |

**For phase 3:** when new columns are added, keep grouping the split on the 13 current features (the coarser key prevents leakage for any larger feature set). *Revised in 3.2:* validation and test keep the same distinct inputs as now, so experiments with and without new columns are evaluated on the same rows; only model-side deduplication (the LOF family's training rows) uses all columns the model sees.

Phase 2 lives on the `phase2-fixes` branch and has not been merged yet.

## Remaining limitations

- The project has already seen the data and an earlier test partition, so the test is not completely untouched.
- Near-identical flows from the same attack run can still end up in different partitions.
- The diagnostic cutoff is set on the same Normal validation inputs the error analysis runs on. It is only independent on the test (10.1).
- Resolved in 3.3: the final test was hard-wired to the autoencoder; section 10 is now family-independent.
- Validation was reused for about fifteen accepted or rejected experiments in phase 3, so validation numbers are optimistic; the single test run is the unbiased estimate for this split.

## Phase 3 – Improvements (branch `phase3-improvements`)

### 3.0 Protocol, fixed before any experiment

| Commit | Change |
|---|---|
| `b997317` | Final test locked: `RUN_FINAL_TEST = False` in section 10. Test stays unscored until the final family is chosen; it then runs exactly once. |
| `ac1528b` | Corrected the claim that an unseen-category flag would help Isolation Forest. |

**Acceptance rule.** One change per experiment (Lecture 9 workflow: observed error → hypothesis → one change → compare → accept or reject). A change is accepted only if both hold:

1. **Primary metric:** mean validation AP on distinct inputs improves by more than the seed SD of the current setting; for deterministic families (SD = 0), by more than 0.01.
2. **Mechanism:** the error group the change targets moves in the expected direction (e.g. fewer false alarms on the group the hypothesis names). An AP gain without this is reported as unexplained, not as support for the hypothesis.

The 1 + log(count) AP (9.2) is reported alongside as a secondary per-flow view; it does not decide. Rejected changes stay documented with their numbers. Each experiment reuses the same validation set, so experiments are kept few and justified by an observed error rather than broad grids; the more of them, the more optimistic the validation numbers become.

**Feature policy.** TTL columns (`sttl`, `dttl`, `ct_state_ttl`) are excluded from the main models: in the training data they mark the attackers' subnet in the testbed (DoS `dttl` always 252, two thirds of Normal 29), not attack behaviour. `stcpb` and `dtcpb` (random sequence numbers) are excluded. Connection counters (`ct_*`) are tested last and labelled as questionable: DoS shows *fewer* recent connections than Normal (median 1 vs 4), which is implausible for a flood and depends on the testbed's record order.

**Correction (checked on training data during 3.1).** The TCP handshake times (`tcprtt`, `synack`, `ackdat`) were planned as the first, "physically plausible" feature group. On TCP/FIN they look strongly separating (DoS median `tcprtt` 0.104 s vs Normal 0.001 s), but the gap comes from where a flow sits in the testbed: Normal flows from the same subnet as the attackers (`dttl` 252, 12,410 flows) have median `tcprtt` 0.151 s, *slower* than DoS; Normal flows from the other subnet (`dttl` 29, 24,333 flows) have 0.0007 s. 29% of Normal TCP/FIN flows are at least as slow as the typical DoS flow. The handshake times therefore mostly encode the same topology shortcut as the TTL columns. **Rule for 3.2:** before a feature group is tried on validation, check on the training data whether DoS is unusual compared with Normal *from the same subnet*; only groups that pass are tested, with the supervised benchmark as an upper reference.

### 3.1 Family-specific fixes with the current 13 features

#### Isolation Forest

**Why it is poorly suited here (notebook 3.5, commit `f1acff6`).** The forest scores a flow by how few random cuts isolate it. Checked on the fitted model: 87% of the cuts fall on the 10 numerical columns and only 12.9% on the 25 category columns, because most category columns are constant within a 256-flow sample and constant columns are never cut. The forest therefore mainly detects flows that are extreme in *one single* feature. This explains the error picture:

- Rare Normal groups are extreme in single features (ARP: one packet, no duration, no reply; TCP/REQ: no return traffic) and sparse in a small sample, so they get the highest scores (ARP/CON median 0.674, above the cutoff 0.609) and take the false-alarm budget.
- DoS over TCP/FIN or HTTP lies in the middle of every single feature and is unusual only in the combination, which axis-parallel cuts hardly capture (median 0.458, like Normal).
- DoS on unseen protocols looks numerically like Normal one-way UDP traffic (0.533 vs 0.532); the unseen protocol shows only as "all zeros" in the category columns.

**Change accepted (notebook 3.6): all Normal training flows per tree instead of 256.** Hypothesis: with more flows per tree, rare Normal groups form their own dense region and need more cuts. Tested 256, 4,096 and all 54,421 flows, five seeds each. Result: mean AP 0.1205 ± 0.0106 → **0.3380 ± 0.0150**; false alarms in the four target groups (ARP/CON, ARP/INT, OSPF/REQ, TCP/REQ) 161 → 74 of 256; recall at the cutoff 0.04 → 0.21. Both acceptance conditions hold. After the change (seed 42): TCP/REQ false alarms 70 → 10, but ARP/CON (28/29) and OSPF/REQ (23/23) stay flagged; unseen-protocol DoS still missed 175/198; TCP/FIN 649/781 missed.

**Not tried yet:** encoding each category by its training frequency (unseen → 0). It was the fallback if the sample size did not help; it remains the candidate for the unseen-protocol DoS.

**Revisit in 3.2:** the structural limit (single-feature extremes) is unchanged. New features in which DoS is extreme on its own (e.g. TCP handshake times) are the only way to reach the hard regime with this family; check this in step 3.2. Isolation Forest stays the weakest family together with linear regression (AP 0.338 vs 0.337).

#### Gaussian mixture

**What it has learned (notebook 8.6, commit `d5b64fb`).** The four clouds are sorted by category, not by behaviour (cloud 0, 66% of Normal training, is 100% TCP/FIN). Inside each cloud most 0/1 category columns never change, so their variance is the floor `reg_covar = 1e-4` (18 of 25 columns in cloud 0). A deviation of 1 in such a column counts as 100 standard deviations. Consequences: every flow whose category combination fits no cloud scores in the thousands, which catches all DoS on unseen protocols (median 1,438 vs cutoff −37.3) but also flags rare Normal combinations (IGMP/INT, TCP/RST, OSPF/REQ, ARP/CON). When the categories fit, only the numbers decide, and there DoS looks Normal (−80.6 vs −83.2 for Normal TCP/FIN).

**Change rejected (notebook 8.7, commit `7a66756`): higher variance floor.** `reg_covar` 1e-4, 1e-3, 1e-2, 1e-1, five seeds each. AP falls at every step (0.4097 → 0.3954 → 0.3414 → 0.1903); target-group false alarms drop only at 0.1 (60 → 33 of 79) while recall falls from 0.33 to 0.11. The hypothesis is not supported: the large mismatch penalty causes the rare-group false alarms but is also what detects unseen and rare-protocol DoS.

**Change accepted (notebook 8.8): 16 clouds instead of 4.** 2, 4, 8 and 16 components at the floor 1e-4, five seeds each. Mean AP 0.4097 ± 0.0259 → **0.5710 ± 0.0217**; target-group false alarms 60 → 37 of 79; recall at the cutoff 0.33 → 0.44. After the change (seed 42): ARP/CON false alarms 24 → 6 of 29, OSPF/REQ and TCP/RST below 5; IGMP/INT (9/9) stays flagged; unseen-protocol DoS still 0/198 missed; TCP/FIN 546/781 and HTTP 306/403 missed (was 717 and 387). The Gaussian mixture is now the best family on validation, ahead of the supervised benchmark (0.5354) and the autoencoder (0.5054 ± 0.0270).

**Revisit in 3.2:** AP still rises at 16 clouds, the edge of the tested range. Check more clouds and the effect of new features in step 3.2.

#### LOF

**Where the extreme scores come from (notebook 4.6, commit `43e43b0`).** Phase 2 kept every Normal training row (54,421 rows, 46,709 distinct inputs). 2,129 rows have at least 20 identical copies, so their 20 neighbours lie at distance 0 and their local density is effectively infinite. Every validation input with such a neighbour scores in the billions: all 38 such Normal inputs were false alarms (19% of the budget), and 25 DoS inputs were detected only this way. Rare Normal groups are not a problem for LOF (ARP/CON, OSPF/REQ, TCP/REQ score near 1). The decisive finding: missed TCP/FIN DoS lies about 30 times farther from the nearest Normal training input than Normal TCP/FIN (median 0.194 vs 0.006), but LOF divides this by its neighbours' sparsity and scores it only 2.33 (cutoff 6.18).

**Change accepted (notebook 4.7, commit `c8121e9`): fit on distinct Normal training inputs.** Same neighbour grid 5–150. AP 0.4450 → 0.4813 (10 neighbours); false alarms next to repeated rows 38 → 0; missed TCP/FIN DoS 672 → 630. Note: this applies to LOF only; the other families still train on every row.

**Change accepted (notebook 4.8): score = distance to the 5th nearest distinct Normal input** instead of LOF's relative density (the k-th neighbour distance of course notebook 03a). AP 0.4813 → **0.6510**; missed TCP/FIN DoS 630 → 504; recall at the cutoff 0.33 → 0.51. After the change (seed 42): unseen-protocol DoS 0/198 missed (was 22), HTTP 309/403 missed, new weak spot UDP/INT one-way DoS (62/84 missed). The family keeps the name "LOF" in the comparisons, but its score is now the neighbour distance. It is the best family on validation, ahead of the Gaussian mixture (0.5710 ± 0.0217).

**Revisit in 3.2:** AP rises towards fewer neighbours and 5 is the smallest value tested; check smaller values and the effect of new features in step 3.2.

#### PCA reconstruction

**Which columns the score comes from (notebook 6.6, commit `bd98015`).** With the selected 29 of 31 components, the ten measurements are reconstructed perfectly (numerical error about 6e-15, 0% of every DoS score). The whole score comes from the category columns: the two dropped rare-category directions and the all-zero blocks of unseen protocols. The measurements are easy to reconstruct because on the log scale many are near-linear combinations of others (rate ≈ packets / duration, load ≈ bytes / duration); seven components already leave only 1.4% of their training variance.

**Change rejected (notebook 6.7): reconstruction error on the measurements only**, component count reselected (1–30). Best AP 0.3654 (27 components) vs current 0.3767. Up to 18 components the measurement error is large but carries little DoS signal (AP 0.10–0.26, missed TCP/FIN at best 704 vs 740) and the unseen-protocol DoS is lost; from 19 components the unseen protocols return but missed TCP/FIN rises to 750–780. The hard regime fits the *linear* Normal relationships; the autoencoder's measurement score works better because it is non-linear. PCA's value with the current features is detecting unseen and rare categories.

**Note for later (Lecture 3 pp. 10–17, latent-space version Lecture 5 p. 28):** Hotelling's T² measures the distance of a flow *within* the learned plane (squared projections divided by each component's variance) and is commonly combined with the reconstruction error. Not tried; worth testing once new features are added in step 3.2.

#### Linear regression

**What the residual sign shows (notebook 1.10, commit `7501486`).** The model predicts `log1p(dbytes)` from source-side measurements and context; the score is the absolute residual. Three groups: (1) detected DoS on unseen protocols has positive residuals, because an unseen protocol is coded like the reference protocol ARP and the formula extrapolates to an impossible negative prediction (median −3.97, observed 0) — detected by an extrapolation artefact; (2) detected DoS on seen protocols has negative residuals (median −2.54): the server answers less than expected; (3) 68% of false alarms also have negative residuals, mainly large TCP/FIN uploads (68 KB sent, 1.5 KB returned) that the linear formula cannot represent. The hard regime is invisible: TCP/FIN DoS has median residual −0.17, smaller than the typical Normal deviation (0.45).

**Changes rejected (notebook 1.11).** All against AP 0.3369:
- (a) only positive residuals: AP 0.2572 (loses the seen-protocol DoS).
- (b) only negative residuals: AP 0.1209 (loses all unseen-protocol DoS, keeps the upload false alarms).
- (c) four return-side targets (`dbytes`, `dpkts`, `dload`, `dinpkt`), standardized residuals, mean of squares (course notebook 07b): AP 0.3367, missed TCP/FIN 730 → 743.

The single-target rows show that the returned-packet residual carries the most signal (AP 0.3502); `dbytes` + `dpkts` together reach 0.3660 with 699 missed TCP/FIN DoS. This variant was found after looking at the validation results and is therefore **not adopted**; adopting it would be a decision taken on the validation set itself. Linear regression is, like Isolation Forest, structurally limited to linear relationships, which the hard regime follows.

#### One-Class SVM

**What the boundary measures (notebook 5.6, commit `f83dd39`).** The boundary is carried by 839 support vectors (1.5% of Normal training flows). Misses are TCP/FIN DoS (503) and one-way UDP/INT DoS (63). Missed TCP/FIN DoS lies at a median 5th-neighbour distance of 0.162 from Normal training inputs (typical Normal: 0.013), but at gamma 1 a support vector keeps 91% of its influence at distance 0.3, so the boundary encloses these flows.

**Change accepted (notebook 5.7): narrower kernel, gamma 20 and nu 0.05.** Gamma 1, 2, 5, 10, 20 with nu 0.01–0.1 on log inputs. AP 0.4994 → **0.6974**; missed TCP/FIN DoS 503 → 400; recall at the cutoff 0.51 → 0.59. At gamma 20 a support vector reaches about 0.22, the scale of the gap; the boundary uses 4,405 support vectors. After the change: lowest miss rate of all families (40.6%); unseen-protocol DoS 0/198 missed; HTTP 264/403; one-way UDP/INT DoS stays the weak spot (65/84). The One-Class SVM is now the best family on validation, ahead of the LOF family (0.6510).

**Revisit in 3.2:** gamma 20 is again the edge of the tested range, and inputs far from every support vector share the same maximum score (2.390, where the median detected DoS sits), so the ranking at the top is tied.

#### Autoencoder

**Training length and what the score sees (notebook 7.8, commit `8ece44e`).** Six of eight grid trials had their best checkpoint at the 80-epoch limit; the five seeds at 73–79; the checkpoint error was still falling. Missed TCP/FIN DoS scores 3.6 times higher than Normal TCP/FIN (median 0.0015 vs 0.0004; duration, source packets and return inter-packet time are reconstructed worst), but the cutoff (0.0096) is set higher by rare Normal contexts: OSPF/REQ 23/23, TCP/RST 16/18, ARP/CON 13/29, IGMP/INT 6/9 false alarms.

**Change rejected (notebook 7.9, commit `1b9abb5`): train until early stopping (limit 80 → 300).** Training ends after 81–116 epochs; mean AP 0.5054 → 0.5023; rare-context false alarms 45 → 47; missed TCP/FIN 645 → 633. More training does not teach the rare contexts.

**Change rejected (notebook 7.10): error relative to the context's typical Normal error** (median per protocol/state on Normal checkpoint rows, at least 20 rows, otherwise the global median). Mean AP 0.5054 → 0.4890; rare-context false alarms 45 → 32, but missed TCP/FIN 645 → 656. The rare contexts have fewer than 20 checkpoint rows and fall back to the global reference, while TCP/FIN gets a reference above the global one, which shrinks its DoS scores too.

**Option (c), open — decide whether to pursue it:** oversample rare Normal contexts during training so they look familiar to the network. Artificial reweighting of the Normal data, an extension beyond the course; with 9–29 validation flows per rare context its effect would be hard to measure reliably.

The autoencoder stays at AP 0.5054 ± 0.0270, fifth behind the One-Class SVM, the LOF family, the Gaussian mixture and the supervised benchmark. New features (step 3.2) remain its main lever.

### 3.2 Further dataset columns

#### Screening on training rows (notebook 9.3, commit that adds this section)

Each further column is checked on `train_pool` only, in the hard regime TCP/FIN, and compared within the same testbed position (`sttl` / `dttl`, used only for the check). Two thirds of the Normal rows (33,542) come from position 31 / 29, which contains no DoS, so overall separation overstates what a column says about attacks. Separation is |2·AUC − 1|.

| Group | Separation overall | Within position | DoS beyond Normal 1–99% | Decision |
|---|---:|---:|---:|---|
| Loss, return packet size, jitter (`sloss`, `dloss`, `dmean`, `sjit`, `djit`) | 0.15–0.32 | 0.21–0.39 | ≤ 5% | **A**, tested first |
| TCP handshake (`tcprtt`, `synack`, `ackdat`) | 0.50–0.57 | 0.26–0.46, DoS *faster* | ≤ 0.4% | **B**, position-affected |
| Connection counters (`ct_*` except `ct_state_ttl`) | 0.04–0.78 | 0.14–0.76 | ≤ 1.6% | **C**, questionable (fewer connections for DoS, record order) |
| `smean` | 0.21 | 0.20 | 6% | excluded: 98.8% equal to `sbytes / spkts` |
| Application (HTTP, FTP) | 0.02–0.32 | 0–0.35 | ≤ 4% | excluded: about 90% zeros |
| TCP window, `is_sm_ips_ports` | 0 | – | 0% | excluded: no information |
| TTL, `ct_state_ttl`, `stcpb`, `dtcpb` | – | – | – | excluded by the feature policy |

Key finding: in no column does DoS lie outside the Normal range on its own (at most 6% of DoS rows). Isolation Forest and linear regression, which need single-feature extremes, can hardly gain; the density families may gain from new combinations. Validation keeps the same 20,615 inputs in every experiment, so results stay comparable (this replaces the earlier note that validation should be deduplicated on all used columns).

#### Experiment A: loss, return packet size, jitter (notebook 9.4)

Five columns (`sloss`, `dloss`, `dmean`, `sjit`, `djit`) added to every family with its current setting; the acceptance rule applied per family.

| Family | AP current | AP with A | Missed TCP/FIN current → with A | Decision |
|---|---:|---:|---:|---|
| Logistic regression (supervised reference) | 0.5354 | **0.6829** | 702 → 467 | reference, not adopted |
| One-Class SVM | 0.6974 | 0.6648 | 400 → 440 | rejected |
| LOF family | 0.6510 | 0.6003 | 504 → 538 | rejected |
| Gaussian mixture | 0.5710 ± 0.0217 | 0.5807 ± 0.0142 | 589 → 565 | rejected (gain below SD) |
| Autoencoder | 0.5054 ± 0.0270 | 0.5160 ± 0.0213 | 645 → 575 | rejected (gain below SD) |
| PCA | 0.3767 | **0.4074** | 740 → 724 | **accepted** (32 components) |
| Isolation Forest | 0.3380 ± 0.0150 | 0.3352 ± 0.0161 | 661 → 692 | rejected |
| Linear regression | 0.3369 | 0.3331 | 730 → 750 | rejected |

The columns carry DoS information (supervised gain 0.15), but the novelty families can hardly use it. The leading families lose partly because gamma 20 and 5 neighbours were tuned for 35 columns; more columns enlarge all distances. Re-tuning them for the extended space would be a separate experiment.

#### Experiment B: TCP handshake times (notebook 9.5)

`tcprtt`, `synack`, `ackdat` added; families that adopted A (PCA) refit with A + B; linear regression gets only `ackdat`. Because the group is position-affected, an extra check was fixed before looking at it: the gain must also hold on the 7,227 validation inputs from testbed positions that contain DoS.

| Family | AP current | AP with B | Missed TCP/FIN | AP same positions: current → with B | Decision |
|---|---:|---:|---:|---:|---|
| Logistic regression (supervised reference) | 0.5354 | 0.5427 | 702 → 655 | 0.6461 → 0.6093 | reference |
| One-Class SVM | 0.6974 | 0.6132 | 400 → 511 | 0.7945 → 0.6480 | rejected |
| LOF family | 0.6510 | 0.5318 | 504 → 530 | 0.7729 → 0.5732 | rejected |
| **Gaussian mixture** | 0.5710 ± 0.0217 | **0.6177 ± 0.0162** | 589 → 542 | 0.6881 → **0.7181** | **accepted** |
| Autoencoder | 0.5054 ± 0.0270 | 0.5545 ± 0.0345 | 645 → 552 | 0.6592 → 0.6367 | rejected: position shortcut |
| PCA (A + B) | 0.4074 | 0.4189 | 724 → 724 | 0.5399 → 0.5251 | rejected |
| Isolation Forest | 0.3380 ± 0.0150 | 0.3828 ± 0.0118 | 661 → 648 | 0.5871 → 0.5666 | rejected: position shortcut |
| Linear regression | 0.3369 | 0.3462 | 730 → 727 | 0.5239 → 0.5149 | rejected |

The autoencoder's and Isolation Forest's gains pass the acceptance rule but vanish within the positions: they come from recognising where a flow sits in the testbed (slow handshakes where similar Normal flows have almost none), not the attack. This confirms the screening concern about the handshake times.

#### Position check for A, experiment C: connection counters (notebook 9.6–9.8)

**PCA keeps A:** checked retroactively, its gain holds within the positions that contain DoS (AP 0.4953 → 0.5399).

**Experiment C** (`ct_srv_src`, `ct_srv_dst`, `ct_dst_ltm`, `ct_src_ltm`, `ct_dst_src_ltm`, `ct_src_dport_ltm`, `ct_dst_sport_ltm`), with acceptance rule and position check:

| Family | AP current | AP with C | Missed TCP/FIN | AP same positions | Decision |
|---|---:|---:|---:|---:|---|
| Logistic regression (supervised reference) | 0.5354 | **0.7158** | 702 → 480 | 0.6461 → 0.7946 | reference |
| One-Class SVM | 0.6974 | 0.3296 | 400 → 781 | 0.7945 → 0.6113 | rejected |
| LOF family | 0.6510 | 0.3444 | 504 → 700 | 0.7729 → 0.5788 | rejected |
| Gaussian mixture (B + C) | 0.6177 | 0.5925 | 542 → 579 | 0.7181 → 0.6910 | rejected |
| Autoencoder | 0.5054 | 0.3469 | 645 → 754 | 0.6592 → 0.5234 | rejected |
| PCA (A + C) | 0.4074 | 0.4107 | 724 → 724 | 0.5399 → 0.5425 | rejected |
| Linear regression | 0.3369 | 0.3478 | 730 → 718 | 0.5239 → 0.5428 | accepted, narrow margin |
| Isolation Forest | 0.3380 | 0.2990 | 661 → 743 | 0.5871 → 0.5094 | rejected |

The counters are the strongest group for a supervised model but harmful for novelty detection: DoS has low counter values (median 1) that are common among Normal flows. Linear regression adopts them by the rule (+0.0109, holds within positions), which is weak evidence given the margin and the questionable origin of the counters.

#### Experiment D: combinations (notebook 9.8)

Fixed before looking at the results: the Gaussian mixture with A + B (the only novelty family for which two groups each lowered the missed TCP/FIN DoS), and the supervised reference with A + C and A + B + C as an upper reference.

- **Gaussian mixture A + B: rejected.** AP 0.6177 → 0.5902, missed TCP/FIN 542 → 571, AP within positions 0.7181 → 0.7077. It keeps B alone.
- **Supervised reference (not a selection):**

| Columns | AP | Missed TCP/FIN | AP same positions |
|---|---:|---:|---:|
| 13 base columns | 0.5354 | 702 | 0.6461 |
| A | 0.6829 | 467 | 0.7119 |
| B | 0.5427 | 655 | 0.6093 |
| C | 0.7158 | 480 | 0.7946 |
| A + C | 0.8101 | 292 | 0.8355 |
| A + B + C | **0.8132** | 299 | 0.8410 |

The columns together hold a lot of DoS information (0.81 for a supervised model); B adds almost nothing on top of A + C. The overview in notebook 9.9 lists the supervised reference with its 13 base columns in the main table and with every column group in a second table.

#### Result of 3.2

| Family | AP before 3.2 | AP after 3.2 | Extra columns |
|---|---:|---:|---|
| One-Class SVM | 0.6974 | 0.6974 | – |
| LOF family | 0.6510 | 0.6510 | – |
| Gaussian mixture | 0.5710 ± 0.0217 | **0.6177 ± 0.0162** | `tcprtt`, `synack`, `ackdat` |
| Logistic regression (supervised reference) | 0.5354 | 0.5354 | – (reference) |
| Autoencoder | 0.5054 ± 0.0270 | 0.5054 ± 0.0270 | – |
| PCA | 0.3767 | **0.4074** | `sloss`, `dloss`, `dmean`, `sjit`, `djit` |
| Linear regression | 0.3369 | **0.3478** | connection counters |
| Isolation Forest | 0.3380 ± 0.0150 | 0.3380 ± 0.0150 | – |

The further columns help a supervised model a lot (up to 0.8132 with A + B + C) but novelty detection only selectively, because in none of them is DoS unusual compared with Normal on its own. The planned revisits for Isolation Forest (single-feature extremes) and linear regression found no such column, as the screening predicted.

### 3.3 Family choice and final test (notebook section 10)

| Commit | Change |
|---|---|
| `75c7121` | Section 10 made family-independent: the novelty family with the highest mean validation AP is chosen, and each family's pipeline is frozen as a function. Before test is touched, every function must reproduce its family's validation scores (largest difference 4e-7, Gaussian mixture). Test still locked. |
| this commit | `RUN_FINAL_TEST = True`, test scored once. |

**Chosen family: One-Class SVM** (gamma 20, nu 0.05, 13 base columns; validation AP 0.6974, ahead of the LOF family at 0.6510).

| Test result (run once) | Value |
|---|---:|
| Test AP (distinct inputs) | **0.7399** |
| Test AP, 1 + log(count) | 0.8307 |
| Test AP, row-weighted | 0.8038 |
| False-alarm rate at the frozen validation cutoff | 1.16% |
| Recall / precision at that cutoff | 0.63 / 0.76 |
| Row-weighted recall / false-alarm rate | 0.93 / 3.2% |
| Missed DoS: unseen protocols / seen protocols | 0 of 136 / 254 of 555 |
| Missed DoS: TCP/FIN / HTTP | 223 of 461 / 156 of 257 |

For comparison: the autoencoder at the end of phase 2 reached test AP 0.5454 ± 0.026 and recall 0.42. The hard regime (DoS over seen protocols, especially TCP/FIN and HTTP) remains the main weakness.

### Candidates derived from the error analyses

1. **More columns from the dataset:** TTLs (`sttl`, `dttl`), TCP window and round-trip times (`swin`, `dwin`, `tcprtt`, `synack`, `ackdat`), mean packet sizes (`smean`, `dmean`), jitter, loss and the connection counters (`ct_*`). The target is the missed TCP/FIN and HTTP DoS. `sttl` and `ct_state_ttl` are known to separate the classes in UNSW-NB15 almost perfectly because of how the data was recorded; check whether they are realistic signals.
2. **One-Class SVM:** gamma extended to 20 in 5.7 (accepted); beyond 20 and the tied maximum score remain open.
3. **PCA:** a score on the numerical features only was tested in 6.7 and rejected; Hotelling's T² remains a later option.
4. **Isolation Forest encoding:** a flag for unseen categories would not help, because Isolation Forest never splits on a feature that is constant in training (checked: 0 of 6,605 splits). Encoding each category by its training frequency is the candidate fix.
5. **Family choice:** decide deliberately between the leading families (currently One-Class SVM, LOF family with neighbour distance, Gaussian mixture, autoencoder) before the final test runs again.
