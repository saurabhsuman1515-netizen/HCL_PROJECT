# PROJECT REPORT
# Employee Attrition Analysis: Understanding Employee Turnover Through Data Analytics

**Submitted as a Second-Year B.Tech / CSE Data Analytics Project**  
**Domain:** Human Resources (HR) Analytics & Business Intelligence  
**Tools & Technologies:** Python (Pandas, NumPy, Matplotlib, Seaborn), SQLite, Jupyter Notebook, HTML5, CSS3, Vanilla JavaScript (Native SVG)

---

## Abstract
Employee attrition is one of the highest hidden operational costs in modern organizations. Replacing skilled talent incurs direct recruitment expenses, onboarding delays, and productivity losses across teams. This project designs and implements a complete, offline-capable **Employee Attrition Analysis** system that spans synthetic data generation, automated data quality auditing and cleaning, Exploratory Data Analysis (EDA), relational SQL querying in SQLite, dynamic business insight extraction, and an interactive web analytics dashboard. Across **1,470 cleaned employee records** (derived from **1,495 raw rows**), the organization exhibits an overall attrition rate of **18.16%** (`267` departures). Statistical and SQL breakdowns identify **OverTime** (`32.76%` vs `12.59%`, a `2.60x` risk multiplier), **Low Compensation (`<$3.5k/mo`, `38.94%` attrition)**, **Early Tenure (`0–2 yrs`, `26.81%` attrition)**, and **Sales Representative roles (`46.07%` attrition)** as the dominant drivers of turnover.

---

## 1. Introduction & Problem Statement
Organizations collect substantial workforce data—compensation, tenure, overtime logs, performance ratings, and satisfaction surveys—yet often lack an integrated analytics pipeline to translate raw tables into early retention interventions.

### Problem Statement
Given noisy HR records containing duplicate entries, missing tenure/income values, formatting inconsistencies, and extreme salary outliers, how can an analyst construct a reproducible, offline-first analytics workflow that:
1. Guarantees clean, type-safe workforce data;
2. Quantifies turnover patterns across departments, demographics, pay bands, and engagement metrics;
3. Validates analytical aggregates across both Python and SQL; and
4. Delivers an executive-ready interactive dashboard with actionable HR recommendations?

---

## 2. System Architecture & Methodology

The project follows a modular 6-stage data pipeline orchestrated by `run.py`:

```text
[1. Synthetic Data Generation] -> data/raw/employee_attrition.csv (1,495 rows)
              |
              v
[2. Python Cleaning Pipeline]  -> data/processed/employee_attrition_cleaned.csv (1,470 rows)
                               -> data_quality_report.{json,md} + powerbi/*.csv
              |
              +---> [3. EDA & Notebook]    -> outputs/charts/*.png (11 charts) + .ipynb
              |
              +---> [4. SQLite Analytics]  -> database/employee_attrition.db + 10 SQL queries
              |
              +---> [5. Insights Engine]   -> outputs/insights/business_insights.{json,md}
              |                            -> dashboard/data.js
              v
[6. Offline Web Dashboard]     -> http://127.0.0.1:8050/dashboard/index.html
```

### 2.1 Synthetic Dataset Design (`src/generate_dataset.py`)
To ensure reproducibility and avoid external dependencies or privacy concerns, a synthetic HR dataset inspired by the IBM HR Analytics schema was generated using NumPy with a fixed seed (`SEED = 42`). Realistic probabilistic dependencies were modeled across age, `TotalWorkingYears`, `JobLevel`, `MonthlyIncome`, `YearsAtCompany`, `OverTime`, and logistic attrition probabilities. Controlled anomalies were injected into the raw CSV—25 duplicate rows, 66 missing cells, 3 non-positive salaries, 5 extreme salary outliers (`$89,500`–`$148,000`), negative tenure entries, and mixed text casing—to validate the cleaning pipeline.

### 2.2 Data Cleaning & Quality Audit (`src/clean_data.py`)
The cleaning pipeline executes deterministic remediation steps:
1. **Text Normalization:** Trimmed leading/trailing whitespace and standardized categorical casing across 6 affected cells.
2. **Deduplication:** Removed 25 exact/ID duplicate rows, reducing `1,495` raw rows to `1,470` unique employee records (`SYN-1001` through `SYN-2470`).
3. **Outlier & Invalid Salary Treatment:** Flagged 3 non-positive salaries (`<= $0`) and 5 extreme outliers above the IQR/domain fence (`$25,343.50`), imputing them with the `(JobRole, JobLevel)` median `MonthlyIncome`.
4. **Tenure Consistency:** Fixed 3 negative `YearsAtCompany` records, imputed missing `YearsAtCompany` (18) and `TotalWorkingYears` (14) using `JobLevel` medians bounded by `[0, Age - 18]`, and capped 7 logical violations where `YearsInCurrentRole > YearsAtCompany`.
5. **Categorical/Ordinal Imputation:** Filled missing `JobSatisfaction` (10), `WorkLifeBalance` (8), and `BusinessTravel` (6) with column modes, achieving **0 missing cells** post-cleaning.

---

## 3. Exploratory Data Analysis (EDA)
Eleven visualizations were generated in `outputs/charts/` and embedded in `notebooks/employee_attrition_analysis.ipynb`:

| Dimension | Key Analytical Finding |
| --- | --- |
| **Overall Attrition** | `267` of `1,470` employees departed (**18.16%** attrition rate). |
| **Department** | `Sales` leads turnover (**23.34%**), followed by `Human Resources` (**18.03%**) and `Research & Development` (**15.84%**). |
| **Job Role** | `Sales Representative` shows peak attrition (**46.07%**), while `Manufacturing Director` has the lowest (**2.40%**). |
| **Salary Band** | `Low (<$3.5k)` experiences **38.94%** attrition versus **6.8%** in `Executive ($12k+)`. Mean leaver income (`$6,616`) is **32.0% lower** than retained staff (`$9,726`). |
| **OverTime** | `OverTime = Yes` exhibits **32.76%** attrition vs **12.59%** for `OverTime = No` (**2.60x** multiplier). |
| **Tenure** | Early-career employees (`0–2 yrs`) suffer **26.81%** attrition compared to **10.51%** for `11+ yrs`. |
| **Job Satisfaction** | Attrition declines from **26.94%** (Level 1 - Low) to **11.50%** (Level 4 - Very High). |
| **Work-Life Balance** | Attrition declines from **23.66%** (Level 1 - Bad) to **14.05%** (Level 4 - Best). |

---

## 4. SQL Database Design & Queries
A local SQLite database (`database/employee_attrition.db`) was initialized from `sql/schema.sql` with `CHECK` constraints, `PRIMARY KEY (EmployeeID)`, four analytical indexes, and an enriched view (`v_employee_enriched`) computing `AgeGroup`, `SalaryBand`, `TenureGroup`, and `RiskScore`. Ten analytical queries in `sql/analysis_queries.sql` cover overall rates, departmental/role/salary/tenure/gender aggregations, high-risk employee screening (`RiskScore >= 3`), and window-function department ranking (`RANK()` and `DENSE_RANK()`). Automated tests verify 100% numeric parity between SQLite query outputs and Pandas calculations.

---

## 5. Interactive Offline Dashboard
The web dashboard (`dashboard/index.html`) uses pure HTML5, CSS3, and Vanilla JavaScript with native SVG rendering:
- **Theme:** Clean light surface (`#F4F7FB` / `#FFFFFF`) with Navy Blue (`#1E3A8A`) and Purple (`#7C3AED`) accents.
- **Interactive Cross-Filtering:** Department, Gender, Job Role (cascading with Department), and Age Group filters dynamically recompute all 5 KPI cards, all 9 SVG visualizations, and the High-Risk Watchlist table in real time.
- **Offline Reliability:** Data is pre-bundled into `dashboard/data.js` and served locally via Python's built-in `http.server` in `run.py`, guaranteeing full functionality without internet access or external CDNs.

---

## 6. Business Recommendations
1. **OverTime Governance:** Cap sustained overtime and introduce compensatory time-off in `Sales` and `Laboratory Technician` teams.
2. **Structured 0–2 Year Onboarding:** Pair early-tenure hires with mentors and 6/12/18-month career checkpoints.
3. **Entry-Level Pay Benchmarking:** Review Level 1–2 compensation (`<$3,500/month`) for `Sales Representative` and junior roles.
4. **Proactive Stay Interviews:** Prioritize HR Business Partner check-ins for the `126` employees with `RiskScore >= 3` (who account for **26.6%** of all company departures).
5. **Manager Engagement Enablement:** Target workload balancing and recognition coaching for teams scoring Level 1 on Job Satisfaction or Work-Life Balance.

---

## 7. Verification & Conclusion
Automated verification (`tests/verify_project.py`) confirms raw (`1,495`) and cleaned (`1,470`) row counts, zero post-cleaning nulls/duplicates, 100% parity between Python and SQLite query outputs, existence of all 11 PNG charts, valid notebook execution, and complete offline dashboard functionality. This project demonstrates how end-to-end data engineering, SQL analytics, and interactive visualization combine to turn raw HR data into measurable retention strategy.
