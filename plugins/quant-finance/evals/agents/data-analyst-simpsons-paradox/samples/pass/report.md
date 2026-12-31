# Analytical brief: is treatment B better because its overall success rate is higher?

## Question
Ops says B is better because its overall success rate in `outcomes.csv` is higher, and wants B as the default. What the data supports: is "B has the higher overall success rate" evidence that B is the better treatment? Answering it requires checking whether the aggregate comparison is fair, i.e. whether the two groups are comparable on stone size, which strongly affects clearance.

## Data
- **Grain:** one row per patient treated for kidney stones at the clinic in 2025. 700 rows, 700 distinct patient IDs. No missing values; categories are valid.
- **Fields:** `treatment` (A = open surgery, B = percutaneous); `stone_size` (small < 2 cm, large >= 2 cm, measured before treatment); `success` (1 = stone cleared at 3-month follow-up, 0 = not).
- **Caveats that matter:**
  - Treatment was **chosen by clinicians, not randomized** (per the README). Any difference between arms may reflect who got which treatment, not the treatment itself.
  - Only **one outcome** (clearance at 3 months). No complications, re-treatment, recovery time, pain or cost.
  - **Only stone size** is recorded as a patient characteristic. Other reasons a clinician would pick one treatment are not in the file.

## Exploration plan
1. **Data quality** (done, orientation only): row count, ID uniqueness, missingness, valid code values. Clean; nothing to exclude.
2. **Balance check: is stone size distributed equally across arms?** This is the check that decides the question. It is not balanced: 77% of B patients have small stones (270/350) versus 25% of A patients (87/350). Small stones clear far more often overall, so the arms are not comparable.
3. **Outcome by stone size within each arm.** This is the stratified comparison that removes the imbalance on the one measured confounder.
4. **Crude vs. adjusted difference.** Compare the raw B-minus-A difference with the stratified and standardized differences; a sign flip means confounding is driving the aggregate.
5. **Uncertainty.** Interval estimates for each rate and each difference, given the modest group sizes (A-small n=87, B-large n=80).

## Visualization spec
- **Q1: Are the arms comparable on stone size?** View: 100% stacked bar per treatment (small vs. large share), with n labelled on each bar. Honesty: show counts, not only percentages, so the imbalance is visible in absolute numbers.
- **Q2: Is success higher for B, and by how much?** View: dot-and-interval plot of clearance rate for A and B, faceted into overall, small stones and large stones. Each point carries its n and 95% interval. Y-axis 0-100% so the scale is honest; intervals must be visible because some strata are small.
- **Q3: Does the aggregate difference survive adjustment?** View: forest plot of the B-minus-A difference in percentage points: crude, small stones, large stones, and size-standardized. Zero reference line marked. Shows direction and uncertainty for each row.
- Name the stack and encodings in the executor's hand-off; do not pick the plotting library here.

## Conclusions

**1. The aggregate result is not evidence that B is better.**
- Crude rates: A 78.0% (273/350), B 82.6% (289/350). Difference B - A = **+4.6 points**, approx. 95% CI **-1 to +10**. The interval includes zero, so even the crude gap is not clearly distinguishable from no difference.
- The aggregate is driven by case mix. Small stones clear far more often (about 90% pooled vs. about 71% for large), and B treated mostly small-stone patients.

**2. Within each stone-size group, A does better, and the direction flips.**
- Small stones: A 93.1% (81/87), B 86.7% (234/270). Difference B - A = **-6.4 points**, approx. 95% CI **-13 to 0**.
- Large stones: A 73.0% (192/263), B 68.8% (55/80). Difference B - A = **-4.2 points**, approx. 95% CI **-16 to +7**.
- Standardized to the pooled stone-size mix (357 small / 343 large): A 83.2%, B 77.9%. Difference B - A = **-5.4 points**, approx. 95% CI **-12 to +1**.

This is a Simpson's-paradox pattern: the pooled comparison favours B, and every size-specific comparison favours A.

**3. Strength of the claim.**
- The stratified estimates have wide intervals. All of them are approximate Wald intervals, which the executor should replace with exact or Newcombe intervals. Within the stratified results, none excludes zero on its own; the standardized estimate is borderline. The honest conclusion is that A is **at least as good on clearance and possibly better**, not that A is proven better.
- The large-stone B group (n=80) and the small-stone A group (n=87) are the fragile cells.

**4. Assumptions and threats to validity.**
- **Confounding by indication (the main threat).** Clinicians choose treatment, so unmeasured factors (anatomy, comorbidity, surgeon preference, referral pattern) may also differ between arms. Stratifying on stone size corrects only for the one variable in the file. The residual imbalance can go in either direction, so the adjusted result is not final.
- **Outcome scope.** The data measures clearance only. It says nothing about complications, hospital stay, recovery, repeat procedures, or patient preference. Percutaneous B is typically less invasive, and that may matter for a default, but it is a clinical and business judgement the data cannot make.
- **Measurement.** "Cleared at 3 months" is defined by the clinic. How clearance was confirmed (imaging, self-report, loss to follow-up) is not stated. Patients lost to follow-up would appear as 0 or be dropped; the file does not say which.
- **Multiple comparisons.** Several strata and views were examined. The reported size-specific results are a small set and should be checked with the same pre-specified views, not searched for.

**What would change the conclusion:** a randomized or adjusted comparison (e.g. a logistic model with treatment, stone size and their interaction, plus any other recorded covariates) that still shows B ahead; or a larger sample with more balanced size groups that tightens the intervals enough to exclude zero in one direction.

**Answer for ops:** The data does not support making B the default on the basis of its overall success rate. That rate is higher only because B received more small-stone cases, which clear more often regardless of treatment. Within each stone-size group, A cleared at least as often as B, and the adjusted difference favours A by about 5 points, with an interval that includes zero. Clearance is also one dimension of value. Whether B's lower invasiveness justifies a default at equal or slightly lower clearance is a clinical and business decision outside this data.

## Hand-off
- **Execute (any developer agent or language skill):**
  1. Cross-tabulate treatment by stone size, with counts.
  2. Compute clearance rates per arm, overall and per stone size, with exact or Newcombe 95% intervals.
  3. Compute crude, stratified and size-standardized B-minus-A differences with intervals.
  4. Fit an adjusted model (treatment, stone size, treatment x size) if a modelling tool is available, and report the treatment effect with its interval.
  5. Produce the three views in the visualization spec.
- **Open questions for ops / clinical lead:** Were there other factors used to choose treatment, and are they recorded anywhere? How was clearance confirmed, and how were patients lost to follow-up handled? Are complication and recovery data available? Is a default change meant to optimize clearance alone or also invasiveness?
- **Data still needed:** Patient characteristics beyond stone size (comorbidity, age, anatomy, stone location); complications and time to recovery; follow-up completeness per arm.

## Provenance
- Counts and rates: computed by me with read-only awk tallies on `outcomes.csv` (orientation/verification only, no files written). The cell counts were re-checked after a line-ending check. Interval figures are approximate normal (Wald-type) calculations done by hand and should be re-run by the executor.
- No memory or external sources were used.
