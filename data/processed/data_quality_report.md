# Data Quality Report — Employee Attrition Analysis

> **Disclaimer:** Synthetic HR Dataset (IBM HR Analytics structure, SEED=42)

## 1. Record Volume Audit
| Metric | Count |
| --- | ---: |
| Raw CSV Rows | 1495 |
| Duplicate Records Removed | 25 |
| Final Cleaned Employee Records | 1470 |
| Raw Missing Cells | 66 |
| Post-Cleaning Missing Cells | 0 |

## 2. Missing Values Detected & Imputed
| Column | Missing Count (Raw) | Treatment |
| --- | ---: | --- |
| `MonthlyIncome` | 10 | Group Median / Mode Imputation |
| `YearsAtCompany` | 18 | Group Median / Mode Imputation |
| `TotalWorkingYears` | 14 | Group Median / Mode Imputation |
| `JobSatisfaction` | 10 | Group Median / Mode Imputation |
| `WorkLifeBalance` | 8 | Group Median / Mode Imputation |
| `BusinessTravel` | 6 | Group Median / Mode Imputation |

## 3. Outliers & Domain Validation Checks
- **Text Casing & Whitespace Standardized:** 6 cells normalized
- **Invalid Non-Positive Salaries (`<= $0`):** 3 records (SYN-1351, SYN-1979, SYN-2182) imputed with `(JobRole, JobLevel)` median
- **Salary Outlier Upper Threshold (IQR / Domain):** $25,343.50 (IQR upper fence: $25,343.50)
- **Extreme Salary Outliers Imputed:** 5 records
- **Negative `YearsAtCompany` Fixed:** 3 records
- **Logical Tenure Caps (`YearsInCurrentRole <= YearsAtCompany`):** 7 records capped

### Flagged Salary Outliers (Imputed)
| EmployeeID | JobRole | JobLevel | Raw Value |
| --- | --- | --- | ---: |
| SYN-2417 | Research Scientist | Level 2 | $96,000 |
| SYN-1263 | Research Scientist | Level 2 | $112,000 |
| SYN-1220 | Laboratory Technician | Level 3 | $148,000 |
| SYN-1485 | Research Scientist | Level 1 | $134,000 |
| SYN-1730 | Manufacturing Director | Level 4 | $89,500 |

## 4. Post-Cleaning Validation Summary
- **Total Clean Records:** 1470
- **Attrition = Yes:** 267 (18.16%)
- **Attrition = No:** 1203 (81.84%)
- **Average Age:** 37.04 years
- **Monthly Income Range:** $2,050 – $19,950 (Mean: $9,161.37)
