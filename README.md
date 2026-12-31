# How well is Cameroon finding and treating tuberculosis?

[![Test and release](https://github.com/ambemarius/cameroon-tb-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/ambemarius/cameroon-tb-analysis/actions/workflows/ci.yml)

A trend analysis of WHO Global TB Programme data, 2000 to 2024, comparing Cameroon with the WHO African Region.

## Question

Cameroon's TB programme has to find people with TB, confirm the diagnosis and treat them to cure. This analysis asks three things:

1. How many people with TB are not being found and notified?
2. Are cases confirmed by a laboratory test, and do patients finish treatment successfully?
3. How does Cameroon compare with the rest of the WHO African Region?

## Data

Public data from the [WHO Global TB Programme](https://www.who.int/teams/global-programme-on-tuberculosis-and-lung-health/data), downloaded December 2026:

| File | Contents |
|---|---|
| `data/TB_estimates.csv` | WHO estimates of TB incidence, mortality and treatment coverage, with uncertainty ranges |
| `data/TB_notifications.csv` | Cases notified by national programmes, by type, age and HIV status |
| `data/TB_outcomes.csv` | Treatment outcomes by cohort year |
| `data/TB_data_dictionary.csv` | Variable definitions |

WHO data are reused under the [CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/) licence.

## Method

- Joined the three files on country and year, and calculated indicators from counts.
- Regional figures are case-weighted: numerators and denominators are summed across countries before dividing. Each regional rate uses only the countries that reported both parts in that year.
- Indicators:
  - **Treatment coverage:** cases notified as a share of WHO's estimated new cases (WHO's published estimate for Cameroon).
  - **Bacteriological confirmation:** lab-confirmed pulmonary cases as a share of all pulmonary new and relapse cases.
  - **Treatment success:** cured or completed treatment as a share of the new and relapse cohort.
  - **HIV positivity:** HIV-positive TB patients as a share of those tested.
- **Data quality check:** compared each outcome cohort with the cases notified that year. The 2013 cohort covers only 59% of notified cases, so 2013 is left out of the treatment success trend.

## Findings

![Estimated cases and cases notified](figures/1_detection_gap.png)

**About 11,400 people with TB were not notified in 2024.** WHO estimates 38,000 new cases (132 per 100,000 people); the programme notified 26,551. The estimate is uncertain: the range runs from 80 to 257 per 100,000, so the true gap could be much smaller or several times larger. Estimated incidence has fallen 38% since 2015.

![Treatment coverage](figures/2_treatment_coverage.png)

**Treatment coverage has risen from 54% in 2015 to 69% in 2024**, close to the African Region (74%) but well short of the End TB target of 90%.

![Treatment success](figures/3_treatment_success.png)

**89% of the 2023 cohort were treated successfully**, level with the region (89%) and just under the 90% target. Of the cohort, 5.0% died and 4.1% were lost to follow-up, so keeping patients in care is where the last gains lie.

![Confirmation and HIV](figures/4_confirmation_and_hiv.png)

**81% of pulmonary cases were confirmed by a lab test in 2024**, against 70% across the region, which reflects wider use of rapid molecular tests. **HIV positivity among TB patients tested fell from 36% in 2015 to 15% in 2024.** Children aged 0 to 14 were 6.6% of notified cases.

## What this means for the programme

- **Finding the missing cases** matters more than treatment: about three in ten estimated cases are not notified. Active case finding in communities, as in TB REACH projects, targets exactly this gap.
- **Retention in care** is the main lever for treatment success. Tracking deaths and losses to follow-up by facility would show where support is needed.
- **Children** are probably under-diagnosed. Their share of notifications (6.6%) is below WHO's global estimate that children make up about 12% of people who fall ill with TB, though this comparison is an inference, not a measured gap.

## Limitations

- Incidence is modelled by WHO, not measured, and its uncertainty is wide. The "missed cases" figure is a point estimate.
- National totals hide differences between Cameroon's 10 regions.
- Outcome reporting was incomplete in some years (2013).
- Regional comparisons depend on which countries reported each year.

## Reproduce

```bash
pip install -r requirements.txt
python analysis.py
```

Outputs: `figures/` (PNG and SVG), `results/key_figures.json`, `results/cameroon_indicators.csv`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The 34 tests run the full analysis in a temporary folder and check that every figure and table is produced, that the numbers are internally consistent (missed cases equal estimated minus notified cases, percentages stay between 0 and 100, estimates sit inside their uncertainty ranges), that incomplete outcome cohorts are flagged, and that the headline numbers still match this write-up.

GitHub Actions runs the tests on every push and pull request. A commit is promoted to the `production` branch only when all of them pass.

## Author

Ambe Marius Ngwa, data analyst for global health research and M&E. Built with Python (pandas, matplotlib).
