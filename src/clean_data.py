"""
Python Data Cleaning & Quality Reporting Pipeline
-------------------------------------------------
Cleans data/raw/employee_attrition.csv, resolves duplicates, missing values,
invalid values, salary outliers, and type mismatches, then saves:
- data/processed/employee_attrition_cleaned.csv
- data/processed/data_quality_report.json
- data/processed/data_quality_report.md
- data/processed/powerbi/*.csv (Power BI-ready fact and dimension tables)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

EXPECTED_COLUMNS = [
    "EmployeeID",
    "Age",
    "Gender",
    "Department",
    "JobRole",
    "MonthlyIncome",
    "JobLevel",
    "YearsAtCompany",
    "TotalWorkingYears",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "OverTime",
    "JobSatisfaction",
    "EnvironmentSatisfaction",
    "WorkLifeBalance",
    "PerformanceRating",
    "BusinessTravel",
    "Education",
    "MaritalStatus",
    "Attrition",
]

INT_COLUMNS = [
    "Age",
    "MonthlyIncome",
    "JobLevel",
    "YearsAtCompany",
    "TotalWorkingYears",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "JobSatisfaction",
    "EnvironmentSatisfaction",
    "WorkLifeBalance",
    "PerformanceRating",
    "Education",
]

CANONICAL_TEXT_MAPS = {
    "Department": {
        "sales": "Sales",
        "research & development": "Research & Development",
        "human resources": "Human Resources",
    },
    "Gender": {
        "male": "Male",
        "female": "Female",
    },
    "OverTime": {
        "yes": "Yes",
        "no": "No",
    },
    "Attrition": {
        "yes": "Yes",
        "no": "No",
    },
    "MaritalStatus": {
        "married": "Married",
        "single": "Single",
        "divorced": "Divorced",
    },
}


def assign_age_group(age: int) -> str:
    if age < 25:
        return "18-24"
    if age < 35:
        return "25-34"
    if age < 45:
        return "35-44"
    if age < 55:
        return "45-54"
    return "55-60"


def assign_salary_band(income: int) -> str:
    if income < 3500:
        return "Low (<$3.5k)"
    if income < 7000:
        return "Mid ($3.5k-$7k)"
    if income < 12000:
        return "High ($7k-$12k)"
    return "Executive ($12k+)"


def assign_tenure_group(years: int) -> str:
    if years <= 2:
        return "0-2 yrs"
    if years <= 5:
        return "3-5 yrs"
    if years <= 10:
        return "6-10 yrs"
    return "11+ yrs"


def _standardize_strings(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Strip whitespace and normalize casing across categorical text columns."""
    fixes = 0
    str_cols = [
        "EmployeeID",
        "Gender",
        "Department",
        "JobRole",
        "OverTime",
        "BusinessTravel",
        "MaritalStatus",
        "Attrition",
    ]
    for col in str_cols:
        original = df[col].copy()
        cleaned = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)
        if col in CANONICAL_TEXT_MAPS:
            mapping = CANONICAL_TEXT_MAPS[col]
            cleaned = cleaned.apply(
                lambda v: mapping.get(v.lower(), v) if isinstance(v, str) else v
            )
        fixes += int((original.fillna("__NA__") != cleaned.fillna("__NA__")).sum())
        df[col] = cleaned
    return df, fixes


def clean_dataset(raw_path: Path, processed_dir: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run the full data cleaning pipeline and emit quality reports."""
    df_raw = pd.read_csv(raw_path)

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df_raw.columns]
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    raw_rows = int(len(df_raw))
    raw_missing = {col: int(df_raw[col].isna().sum()) for col in EXPECTED_COLUMNS if df_raw[col].isna().sum() > 0}
    raw_total_missing = int(sum(raw_missing.values()))

    df = df_raw[EXPECTED_COLUMNS].copy()
    df, text_format_fixes = _standardize_strings(df)

    # 1. Remove duplicate records (exact and duplicate EmployeeID)
    exact_dups = int(df.duplicated().sum())
    df = df.drop_duplicates(keep="first").reset_index(drop=True)
    id_dups = int(df.duplicated(subset=["EmployeeID"]).sum())
    if id_dups > 0:
        df = df.drop_duplicates(subset=["EmployeeID"], keep="first").reset_index(drop=True)
    total_dups_removed = exact_dups + id_dups

    # 2. Detect invalid values & salary outliers before imputation
    invalid_salary_mask = df["MonthlyIncome"].notna() & (df["MonthlyIncome"] <= 0)
    invalid_salary_count = int(invalid_salary_mask.sum())
    invalid_salary_ids = df.loc[invalid_salary_mask, "EmployeeID"].tolist()

    # IQR outlier check on positive salaries
    pos_salaries = df.loc[df["MonthlyIncome"].notna() & (df["MonthlyIncome"] > 0), "MonthlyIncome"]
    q1 = float(pos_salaries.quantile(0.25))
    q3 = float(pos_salaries.quantile(0.75))
    iqr = q3 - q1
    iqr_upper = q3 + 1.5 * iqr
    # Domain threshold: max realistic level-5 monthly income in org is $25,000
    domain_upper = max(25000.0, iqr_upper)
    salary_outlier_mask = df["MonthlyIncome"].notna() & (df["MonthlyIncome"] > domain_upper)
    salary_outlier_count = int(salary_outlier_mask.sum())
    outlier_details = [
        {
            "EmployeeID": str(row["EmployeeID"]),
            "JobRole": str(row["JobRole"]),
            "JobLevel": int(row["JobLevel"]),
            "OriginalMonthlyIncome": float(row["MonthlyIncome"]),
        }
        for _, row in df.loc[salary_outlier_mask].iterrows()
    ]

    # Set invalid & extreme outlier salaries to NaN for group-median imputation
    df.loc[invalid_salary_mask | salary_outlier_mask, "MonthlyIncome"] = np.nan

    # 3. Impute MonthlyIncome using median by (JobRole, JobLevel) then JobLevel fallback
    role_lvl_medians = df.groupby(["JobRole", "JobLevel"])["MonthlyIncome"].transform("median")
    lvl_medians = df.groupby("JobLevel")["MonthlyIncome"].transform("median")
    df["MonthlyIncome"] = df["MonthlyIncome"].fillna(role_lvl_medians).fillna(lvl_medians).fillna(df["MonthlyIncome"].median())

    # 4. Detect and fix invalid negative tenure & missing tenure values
    neg_tenure_mask = df["YearsAtCompany"].notna() & (df["YearsAtCompany"] < 0)
    neg_tenure_count = int(neg_tenure_mask.sum())
    df.loc[neg_tenure_mask, "YearsAtCompany"] = np.nan

    neg_total_work_mask = df["TotalWorkingYears"].notna() & (df["TotalWorkingYears"] < 0)
    neg_total_work_count = int(neg_total_work_mask.sum())
    df.loc[neg_total_work_mask, "TotalWorkingYears"] = np.nan

    # Impute TotalWorkingYears by JobLevel median, bounded by [0, Age - 18]
    twy_lvl_median = df.groupby("JobLevel")["TotalWorkingYears"].transform("median")
    df["TotalWorkingYears"] = df["TotalWorkingYears"].fillna(twy_lvl_median).fillna(df["TotalWorkingYears"].median())
    df["TotalWorkingYears"] = np.minimum(df["TotalWorkingYears"], np.maximum(0, df["Age"] - 18))
    df["TotalWorkingYears"] = np.maximum(0, df["TotalWorkingYears"])

    # Impute YearsAtCompany by JobLevel median, bounded by [0, TotalWorkingYears]
    yac_lvl_median = df.groupby("JobLevel")["YearsAtCompany"].transform("median")
    df["YearsAtCompany"] = df["YearsAtCompany"].fillna(yac_lvl_median).fillna(df["YearsAtCompany"].median())
    df["YearsAtCompany"] = np.minimum(df["YearsAtCompany"], df["TotalWorkingYears"])
    df["YearsAtCompany"] = np.maximum(0, df["YearsAtCompany"])

    # Fix logical tenure inconsistencies (YearsInCurrentRole / YearsSinceLastPromotion <= YearsAtCompany)
    role_gt_company_mask = df["YearsInCurrentRole"] > df["YearsAtCompany"]
    role_gt_company_count = int(role_gt_company_mask.sum())
    df["YearsInCurrentRole"] = np.minimum(df["YearsInCurrentRole"], df["YearsAtCompany"])
    df["YearsInCurrentRole"] = np.maximum(0, df["YearsInCurrentRole"])

    promo_gt_company_mask = df["YearsSinceLastPromotion"] > df["YearsAtCompany"]
    promo_gt_company_count = int(promo_gt_company_mask.sum())
    df["YearsSinceLastPromotion"] = np.minimum(df["YearsSinceLastPromotion"], df["YearsAtCompany"])
    df["YearsSinceLastPromotion"] = np.maximum(0, df["YearsSinceLastPromotion"])

    # 5. Impute ordinal & categorical missing values with mode
    for col in ["JobSatisfaction", "EnvironmentSatisfaction", "WorkLifeBalance", "BusinessTravel"]:
        if df[col].isna().any():
            mode_val = df[col].mode(dropna=True).iloc[0]
            df[col] = df[col].fillna(mode_val)

    # 6. Enforce exact data types and valid bounds
    for col in INT_COLUMNS:
        df[col] = np.round(df[col]).astype("int64")

    # Sort deterministically by EmployeeID
    df = df.sort_values("EmployeeID").reset_index(drop=True)

    # Final validation checks
    post_missing = int(df.isna().sum().sum())
    post_duplicates = int(df.duplicated(subset=["EmployeeID"]).sum())
    assert post_missing == 0, f"Cleaned dataset still has {post_missing} missing values"
    assert post_duplicates == 0, f"Cleaned dataset still has {post_duplicates} duplicate IDs"

    processed_dir.mkdir(parents=True, exist_ok=True)
    cleaned_path = processed_dir / "employee_attrition_cleaned.csv"
    df.to_csv(cleaned_path, index=False)

    # Export Power BI-ready tables
    export_powerbi_tables(df, processed_dir / "powerbi")

    # Build Data Quality Report
    report: dict[str, Any] = {
        "dataset_source": "Synthetic HR Dataset (IBM HR Analytics structure, SEED=42)",
        "raw_file": str(raw_path),
        "cleaned_file": str(cleaned_path),
        "row_counts": {
            "raw_rows": raw_rows,
            "duplicates_removed": total_dups_removed,
            "cleaned_rows": int(len(df)),
        },
        "missing_values_raw": raw_missing,
        "total_missing_cells_raw": raw_total_missing,
        "total_missing_cells_cleaned": post_missing,
        "invalid_and_outlier_checks": {
            "text_format_standardizations": text_format_fixes,
            "invalid_non_positive_salaries_fixed": invalid_salary_count,
            "invalid_salary_employee_ids": invalid_salary_ids,
            "iqr_upper_fence_monthly_income": round(iqr_upper, 2),
            "domain_upper_threshold_monthly_income": round(domain_upper, 2),
            "salary_outliers_imputed": salary_outlier_count,
            "salary_outlier_records": outlier_details,
            "negative_years_at_company_fixed": neg_tenure_count,
            "negative_total_working_years_fixed": neg_total_work_count,
            "years_in_role_exceeded_company_capped": role_gt_company_count,
            "years_since_promo_exceeded_company_capped": promo_gt_company_count,
        },
        "cleaned_summary_stats": {
            "attrition_yes_count": int((df["Attrition"] == "Yes").sum()),
            "attrition_no_count": int((df["Attrition"] == "No").sum()),
            "attrition_rate_pct": round(float((df["Attrition"] == "Yes").mean() * 100), 2),
            "avg_age": round(float(df["Age"].mean()), 2),
            "avg_monthly_income": round(float(df["MonthlyIncome"].mean()), 2),
            "min_monthly_income": int(df["MonthlyIncome"].min()),
            "max_monthly_income": int(df["MonthlyIncome"].max()),
        },
    }

    report_json_path = processed_dir / "data_quality_report.json"
    report_json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    report_md_path = processed_dir / "data_quality_report.md"
    report_md_path.write_text(_format_quality_markdown(report), encoding="utf-8")

    return df, report


def export_powerbi_tables(df: pd.DataFrame, powerbi_dir: Path) -> None:
    """Export enriched fact and dimension CSV files ready for Power BI import."""
    powerbi_dir.mkdir(parents=True, exist_ok=True)
    fact = df.copy()
    fact["AttritionFlag"] = (fact["Attrition"] == "Yes").astype(int)
    fact["AgeGroup"] = fact["Age"].apply(assign_age_group)
    fact["SalaryBand"] = fact["MonthlyIncome"].apply(assign_salary_band)
    fact["TenureGroup"] = fact["YearsAtCompany"].apply(assign_tenure_group)
    fact["HighRiskIndicator"] = (
        ((fact["OverTime"] == "Yes").astype(int))
        + ((fact["JobSatisfaction"] <= 2).astype(int))
        + ((fact["WorkLifeBalance"] == 1).astype(int))
        + ((fact["YearsAtCompany"] <= 2).astype(int))
        + ((fact["MonthlyIncome"] < 3500).astype(int))
    )
    fact.to_csv(powerbi_dir / "fact_employee_attrition.csv", index=False)

    dept_dim = (
        fact.groupby("Department", as_index=False)
        .agg(
            TotalEmployees=("EmployeeID", "count"),
            EmployeesLeft=("AttritionFlag", "sum"),
            AvgMonthlyIncome=("MonthlyIncome", "mean"),
            AvgAge=("Age", "mean"),
            AvgYearsAtCompany=("YearsAtCompany", "mean"),
        )
    )
    dept_dim["AttritionRatePct"] = (dept_dim["EmployeesLeft"] / dept_dim["TotalEmployees"] * 100).round(2)
    dept_dim["AvgMonthlyIncome"] = dept_dim["AvgMonthlyIncome"].round(2)
    dept_dim["AvgAge"] = dept_dim["AvgAge"].round(2)
    dept_dim["AvgYearsAtCompany"] = dept_dim["AvgYearsAtCompany"].round(2)
    dept_dim.to_csv(powerbi_dir / "dim_department_summary.csv", index=False)

    role_dim = (
        fact.groupby(["Department", "JobRole"], as_index=False)
        .agg(
            TotalEmployees=("EmployeeID", "count"),
            EmployeesLeft=("AttritionFlag", "sum"),
            AvgMonthlyIncome=("MonthlyIncome", "mean"),
            AvgJobSatisfaction=("JobSatisfaction", "mean"),
        )
    )
    role_dim["AttritionRatePct"] = (role_dim["EmployeesLeft"] / role_dim["TotalEmployees"] * 100).round(2)
    role_dim["AvgMonthlyIncome"] = role_dim["AvgMonthlyIncome"].round(2)
    role_dim["AvgJobSatisfaction"] = role_dim["AvgJobSatisfaction"].round(2)
    role_dim.to_csv(powerbi_dir / "dim_jobrole_summary.csv", index=False)


def _format_quality_markdown(report: dict[str, Any]) -> str:
    rc = report["row_counts"]
    checks = report["invalid_and_outlier_checks"]
    stats = report["cleaned_summary_stats"]

    missing_lines = "\n".join(
        f"| `{col}` | {cnt} | Group Median / Mode Imputation |"
        for col, cnt in report["missing_values_raw"].items()
    )
    outlier_lines = "\n".join(
        f"| {o['EmployeeID']} | {o['JobRole']} | Level {o['JobLevel']} | ${o['OriginalMonthlyIncome']:,.0f} |"
        for o in checks["salary_outlier_records"]
    )

    return f"""# Data Quality Report — Employee Attrition Analysis

> **Disclaimer:** {report['dataset_source']}

## 1. Record Volume Audit
| Metric | Count |
| --- | ---: |
| Raw CSV Rows | {rc['raw_rows']} |
| Duplicate Records Removed | {rc['duplicates_removed']} |
| Final Cleaned Employee Records | {rc['cleaned_rows']} |
| Raw Missing Cells | {report['total_missing_cells_raw']} |
| Post-Cleaning Missing Cells | {report['total_missing_cells_cleaned']} |

## 2. Missing Values Detected & Imputed
| Column | Missing Count (Raw) | Treatment |
| --- | ---: | --- |
{missing_lines}

## 3. Outliers & Domain Validation Checks
- **Text Casing & Whitespace Standardized:** {checks['text_format_standardizations']} cells normalized
- **Invalid Non-Positive Salaries (`<= $0`):** {checks['invalid_non_positive_salaries_fixed']} records ({', '.join(checks['invalid_salary_employee_ids'])}) imputed with `(JobRole, JobLevel)` median
- **Salary Outlier Upper Threshold (IQR / Domain):** ${checks['domain_upper_threshold_monthly_income']:,.2f} (IQR upper fence: ${checks['iqr_upper_fence_monthly_income']:,.2f})
- **Extreme Salary Outliers Imputed:** {checks['salary_outliers_imputed']} records
- **Negative `YearsAtCompany` Fixed:** {checks['negative_years_at_company_fixed']} records
- **Logical Tenure Caps (`YearsInCurrentRole <= YearsAtCompany`):** {checks['years_in_role_exceeded_company_capped']} records capped

### Flagged Salary Outliers (Imputed)
| EmployeeID | JobRole | JobLevel | Raw Value |
| --- | --- | --- | ---: |
{outlier_lines}

## 4. Post-Cleaning Validation Summary
- **Total Clean Records:** {rc['cleaned_rows']}
- **Attrition = Yes:** {stats['attrition_yes_count']} ({stats['attrition_rate_pct']}%)
- **Attrition = No:** {stats['attrition_no_count']} ({100 - stats['attrition_rate_pct']:.2f}%)
- **Average Age:** {stats['avg_age']} years
- **Monthly Income Range:** ${stats['min_monthly_income']:,} – ${stats['max_monthly_income']:,} (Mean: ${stats['avg_monthly_income']:,.2f})
"""


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    raw_csv = root / "data" / "raw" / "employee_attrition.csv"
    proc_dir = root / "data" / "processed"
    cleaned_df, quality_report = clean_dataset(raw_csv, proc_dir)
    print(f"Cleaned dataset: {len(cleaned_df)} rows | Attrition rate: {quality_report['cleaned_summary_stats']['attrition_rate_pct']}%")
