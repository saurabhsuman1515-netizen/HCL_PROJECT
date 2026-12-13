# Data Dictionary — Employee Attrition Analysis

> **Synthetic Dataset Notice:** All employee records in `data/raw/employee_attrition.csv` and `data/processed/employee_attrition_cleaned.csv` are **100% synthetic**, generated deterministically with NumPy (`SEED = 42`) following an IBM HR Analytics-inspired schema. They do not represent real individuals or original IBM corporate data.

## Core Dataset Columns (20 Attributes)

| Column Name | Data Type (Cleaned) | Allowed Values / Range | Description | Cleaning & Validation Rule |
| --- | --- | --- | --- | --- |
| `EmployeeID` | `TEXT` (PK) | `SYN-1001` – `SYN-2470` | Unique synthetic employee identifier | Deduplicated (`25` duplicate records removed) |
| `Age` | `INTEGER` | `18` – `60` | Employee age in completed years | Validated within `[18, 65]` |
| `Gender` | `TEXT` | `Male`, `Female` | Employee gender category | Whitespace trimmed and casing standardized |
| `Department` | `TEXT` | `Research & Development`, `Sales`, `Human Resources` | Organizational department | Whitespace trimmed and casing standardized |
| `JobRole` | `TEXT` | 9 distinct roles (e.g., `Research Scientist`, `Sales Executive`, `Laboratory Technician`, `Sales Representative`, `Manager`, etc.) | Primary job title mapped to department | Whitespace trimmed |
| `MonthlyIncome` | `INTEGER` | `$2,050` – `$19,950` | Gross monthly compensation in USD | Non-positive values (`<=0`) and extreme IQR/domain outliers (`>$25,343.50`) imputed via `(JobRole, JobLevel)` median |
| `JobLevel` | `INTEGER` | `1` – `5` | Organizational seniority grade (`1` = Entry, `5` = Executive) | Validated within `[1, 5]` |
| `YearsAtCompany` | `INTEGER` | `0` – `TotalWorkingYears` | Total tenure at current organization | Negative values & missing entries imputed via `JobLevel` median, capped at `TotalWorkingYears` |
| `TotalWorkingYears` | `INTEGER` | `0` – `(Age - 18)` | Cumulative career experience across all employers | Missing entries imputed via `JobLevel` median, bounded by `[0, Age - 18]` |
| `YearsInCurrentRole` | `INTEGER` | `0` – `YearsAtCompany` | Years spent in current job role | Capped so `YearsInCurrentRole <= YearsAtCompany` |
| `YearsSinceLastPromotion` | `INTEGER` | `0` – `YearsAtCompany` | Years elapsed since last promotion | Capped so `YearsSinceLastPromotion <= YearsAtCompany` |
| `OverTime` | `TEXT` | `Yes`, `No` | Whether employee regularly works overtime | Whitespace trimmed and casing standardized |
| `JobSatisfaction` | `INTEGER` | `1` (Low), `2` (Medium), `3` (High), `4` (Very High) | Self-reported job satisfaction score | Missing values imputed via column mode |
| `EnvironmentSatisfaction` | `INTEGER` | `1` (Low), `2` (Medium), `3` (High), `4` (Very High) | Satisfaction with workplace environment | Validated within `[1, 4]` |
| `WorkLifeBalance` | `INTEGER` | `1` (Bad), `2` (Good), `3` (Better), `4` (Best) | Self-reported work-life balance score | Missing values imputed via column mode |
| `PerformanceRating` | `INTEGER` | `3` (Excellent), `4` (Outstanding) | Latest annual performance rating | Validated in `{3, 4}` |
| `BusinessTravel` | `TEXT` | `Travel_Rarely`, `Travel_Frequently`, `Non-Travel` | Frequency of work-related travel | Missing values imputed via column mode |
| `Education` | `INTEGER` | `1` (Below College), `2` (College), `3` (Bachelor), `4` (Master), `5` (Doctor) | Highest educational qualification level | Validated within `[1, 5]` |
| `MaritalStatus` | `TEXT` | `Married`, `Single`, `Divorced` | Employee marital status | Whitespace trimmed |
| `Attrition` | `TEXT` | `Yes`, `No` | Target variable: whether employee left the company | Whitespace trimmed and casing standardized |

## Derived Analytical Fields (SQL View, Power BI Exports & Dashboard)

| Field Name | Derivation Logic | Purpose |
| --- | --- | --- |
| `AttritionFlag` | `1` if `Attrition = 'Yes'` else `0` | Enables direct `SUM()` / `AVG()` rate aggregations in SQL and Power BI |
| `AgeGroup` | `18-24`, `25-34`, `35-44`, `45-54`, `55-60` | Demographic cohort attrition comparison |
| `SalaryBand` | `Low (<$3.5k)`, `Mid ($3.5k-$7k)`, `High ($7k-$12k)`, `Executive ($12k+)` | Compensation-band retention analysis |
| `TenureGroup` | `0-2 yrs`, `3-5 yrs`, `6-10 yrs`, `11+ yrs` | Onboarding and long-term tenure risk analysis |
| `RiskScore` | Sum of 5 binary flags: `OverTime='Yes'`, `JobSatisfaction<=2`, `WorkLifeBalance=1`, `YearsAtCompany<=2`, `MonthlyIncome<3500` | Multi-factor attrition risk indicator (`0`–`5`; `>=3` flagged as High Risk) |
