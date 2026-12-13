# Employee Attrition Analysis
### Understanding Employee Turnover Through Data Analytics

An end-to-end, offline-first **Data Analytics & Business Intelligence** project built with **Python, SQLite, Jupyter Notebook, Matplotlib/Seaborn, and a zero-dependency HTML/CSS/JavaScript Dashboard**.

> **Synthetic Dataset Disclaimer:** This project uses a **100% synthetic HR dataset** inspired by the IBM HR Analytics Employee Attrition & Performance schema (generated deterministically with `SEED = 42`). It does not contain real employee records or original IBM data.

---

## Problem Statement
Employee turnover disrupts team velocity, increases recruitment and onboarding overhead, and erodes institutional knowledge. HR teams need a structured, data-driven pipeline to audit raw workforce records, isolate the primary drivers of voluntary and involuntary attrition (workload, compensation, tenure, and engagement), and surface high-risk cohorts before resignations occur.

## Project Objectives
1. **Synthetic Data Engineering:** Generate a reproducible, realistic 1,495-row raw HR dataset (1,470 unique employees + 25 intentional duplicates, missing values, and outliers) for end-to-end cleaning demonstration.
2. **Automated Data Cleaning:** Standardize text, remove duplicates, impute missing tenure/income/satisfaction values, handle salary outliers via IQR and domain bounds, and emit a structured Data Quality Report.
3. **Exploratory Data Analysis (EDA):** Produce 11 publication-grade Matplotlib/Seaborn charts and a fully executed Jupyter Notebook.
4. **SQL Analytics Layer:** Load cleaned data into a local SQLite database (`database/employee_attrition.db`) with schema constraints, analytical views, and 10 SQL queries including CTEs and window functions (`RANK`, `DENSE_RANK`).
5. **Interactive Offline Dashboard:** Deliver a clean enterprise HR dashboard with real-time cross-filtering by Department, Gender, Job Role, and Age Group using native SVG charts.
6. **Automated Business Insights & Recommendations:** Dynamically compute data-backed findings and actionable HR retention recommendations without hardcoded metrics.

---

## Technology Stack
- **Data Processing & EDA:** Python 3.14, Pandas, NumPy, Matplotlib, Seaborn
- **Database & SQL:** SQLite3 (`schema.sql`, `analysis_queries.sql`)
- **Notebook:** Jupyter Notebook (`.ipynb`, pre-executed with outputs)
- **Dashboard:** HTML5, CSS3, Vanilla JavaScript + Native SVG Visualizations (100% offline, zero CDNs)
- **BI Export:** Power BI-ready normalized CSV tables (`data/processed/powerbi/`)

---

## Project Structure
```text
employee-attrition-analysis/
├── data/
│   ├── raw/
│   │   └── employee_attrition.csv             # Raw synthetic dataset (1,495 rows)
│   └── processed/
│       ├── employee_attrition_cleaned.csv     # Cleaned dataset (1,470 rows)
│       ├── data_quality_report.json           # Machine-readable audit report
│       ├── data_quality_report.md             # Human-readable audit report
│       └── powerbi/                           # Power BI-ready fact & dimension CSVs
├── database/
│   └── employee_attrition.db                  # Local SQLite database
├── notebooks/
│   └── employee_attrition_analysis.ipynb      # Executed EDA Jupyter Notebook
├── outputs/
│   ├── charts/                                # 11 generated PNG visualizations
│   ├── insights/
│   │   ├── business_insights.json
│   │   └── business_insights.md
│   └── dashboard_data.json
├── sql/
│   ├── schema.sql                             # Table schema, indexes & enriched view
│   └── analysis_queries.sql                   # 10 analytical SQL queries
├── src/
│   ├── generate_dataset.py
│   ├── clean_data.py
│   ├── eda_charts.py
│   ├── build_notebook.py
│   ├── sql_pipeline.py
│   └── insights_generator.py
├── dashboard/
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── data.js
├── tests/
│   └── verify_project.py                      # Automated QA & Python-vs-SQL parity tests
├── run.py                                     # Single-command pipeline + local web server
├── requirements.txt
├── data_dictionary.md
├── PROJECT_REPORT.md
└── README.md
```

---

## Installation Instructions
1. Ensure **Python 3.10+** is installed locally.
2. Install required Python libraries (if not already present):
   ```bash
   pip install -r requirements.txt
   ```

## How to Run the Project
Run the single automation entry point from the project root:
```bash
python run.py
```
Executing `python run.py` automatically:
1. Generates `data/raw/employee_attrition.csv` (if absent, or with `--regenerate`).
2. Runs the data cleaning pipeline and produces `data/processed/employee_attrition_cleaned.csv`, `data_quality_report.md`, and Power BI CSVs.
3. Generates all 11 EDA charts in `outputs/charts/` and updates `notebooks/employee_attrition_analysis.ipynb`.
4. Builds `database/employee_attrition.db` and executes all 10 queries in `sql/analysis_queries.sql`.
5. Computes dynamic business insights and updates `dashboard/data.js`.
6. Starts a local HTTP server (e.g., `http://127.0.0.1:8050`) and opens the interactive dashboard in your default browser.

To run only the pipeline without starting the web server:
```bash
python run.py --no-serve
```

To run the full verification test suite (row counts, Python-vs-SQL parity, chart checks):
```bash
python -m tests.verify_project
```

---

## Key Findings (Computed from Cleaned Dataset, N = 1,470)
- **Overall Attrition Rate:** **18.16%** (`267` departed vs `1,203` retained; average age `37.04` yrs; mean monthly income `$9,161`).
- **Department Hotspot:** **Sales** leads attrition at **23.34%** (`102/437`), outpacing **Human Resources** (`18.03%`, `11/61`) and **Research & Development** (`15.84%`, `154/972`).
- **OverTime Multiplier:** Employees working overtime leave at **32.76%** (`133/406`) versus **12.59%** (`134/1,064`) for non-overtime staff (**2.60x** higher risk).
- **Early Tenure Risk:** Employees in the **0–2 yrs** tenure group record **26.81%** attrition (`126/470`), dropping to **10.51%** for **11+ yrs**.
- **Compensation Gap:** Employees who left averaged **`$6,616`/month**, **32.0% lower** than retained employees (**`$9,726`/month**). The `Low (<$3.5k)` salary band experiences **38.94%** attrition versus **6.8%** in `Executive ($12k+)`.
- **Satisfaction & Well-Being:** Low Job Satisfaction (Level 1) correlates with **26.94%** attrition compared to **11.50%** at Level 4.
- **Role Concentration:** **Sales Representative** has the highest role-level turnover (**46.07%**), whereas **Manufacturing Director** is lowest (**2.40%**).

---

## Visual Outputs & Dashboard Preview
All 11 analytical charts are generated locally inside `outputs/charts/`:
- `outputs/charts/01_overall_attrition.png` — Headcount & donut share of attrition
- `outputs/charts/02_department_attrition.png` — Department-level attrition rates
- `outputs/charts/05_salary_vs_attrition.png` — Income boxplot & salary band attrition
- `outputs/charts/07_overtime_attrition.png` — OverTime workload impact comparison
- `outputs/charts/09_job_role_attrition.png` — Ranked job-role attrition breakdown
- `outputs/charts/11_correlation_heatmap.png` — Correlation matrix across HR metrics

The interactive dashboard (`dashboard/index.html`) features a clean light enterprise UI with navy/purple accents, sidebar navigation, 5 dynamic KPIs, 9 interactive SVG charts, real-time cross-filters, dynamic business insights, and a high-risk employee watchlist with offline CSV export.

---

## Future Improvements
- Train and evaluate interpretable attrition prediction models (Logistic Regression, Random Forest, SHAP feature importance) inside `src/`.
- Add a Power BI `.pbix` template connected directly to `data/processed/powerbi/*.csv` or `database/employee_attrition.db` via ODBC.
- Incorporate exit-interview text sentiment analysis and promotion-velocity cohort modeling.
#   H C L _ P R O J E C T  
 