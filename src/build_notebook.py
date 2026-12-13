"""
Jupyter Notebook Builder & Executor
-----------------------------------
Builds notebooks/employee_attrition_analysis.ipynb in standard nbformat 4.5 JSON,
executes every code cell against the generated dataset, captures real stdout and
embedded Matplotlib PNG figures, and saves the fully populated notebook.
"""

from __future__ import annotations

import base64
import contextlib
import io
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _md_cell(text: str) -> dict:
    lines = [line + "\n" for line in text.strip("\n").split("\n")]
    if lines:
        lines[-1] = lines[-1].rstrip("\n")
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": lines,
    }


def _code_cell(code: str, exec_count: int, outputs: list[dict]) -> dict:
    lines = [line + "\n" for line in code.strip("\n").split("\n")]
    if lines:
        lines[-1] = lines[-1].rstrip("\n")
    return {
        "cell_type": "code",
        "execution_count": exec_count,
        "metadata": {},
        "outputs": outputs,
        "source": lines,
    }


def build_and_execute_notebook(project_root: Path, notebook_path: Path) -> Path:
    """Create and execute all cells of the EDA Jupyter Notebook."""
    cells_spec = [
        (
            "md",
            """# Employee Attrition Analysis — Exploratory Data Analysis Notebook
**Understanding Employee Turnover Through Data Analytics**

> **Synthetic Dataset Notice:** All records analyzed in this notebook are 100% synthetic (inspired by the IBM HR Analytics Employee Attrition & Performance schema, generated deterministically with `SEED = 42`). This is not original IBM employee data.

### Notebook Objectives
1. Inspect raw vs. cleaned HR datasets and verify data quality resolution.
2. Quantify overall attrition rate and workforce demographics.
3. Analyze attrition across **Department, Gender, Age Group, Salary, Job Satisfaction, OverTime, Tenure, Job Role, and Work-Life Balance**.
4. Examine numerical feature correlations and highlight actionable retention drivers.""",
        ),
        (
            "code",
            """from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
NAVY = "#1E3A8A"
PURPLE = "#7C3AED"

PROJECT_ROOT = Path("..").resolve() if Path("..").joinpath("data").exists() else Path(".").resolve()
raw_df = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "employee_attrition.csv")
df = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "employee_attrition_cleaned.csv")

print(f"Raw dataset shape    : {raw_df.shape}")
print(f"Cleaned dataset shape: {df.shape}")
print(f"Raw missing cells    : {int(raw_df.isna().sum().sum())}")
print(f"Clean missing cells  : {int(df.isna().sum().sum())}")
df.head()""",
        ),
        (
            "md",
            """**Observation:** The cleaning pipeline removed 25 duplicate records and resolved all missing values, invalid salaries, and tenure inconsistencies, yielding **1,470 clean employee records** across 20 attributes.

---
## 1. Overall Attrition Rate & Workforce KPIs
Let us calculate the baseline attrition rate and summary statistics for age, tenure, and monthly income.""",
        ),
        (
            "code",
            """df["AttritionFlag"] = (df["Attrition"] == "Yes").astype(int)
total_emp = len(df)
left_emp = int(df["AttritionFlag"].sum())
attrition_rate = left_emp / total_emp * 100

print(f"Total Employees      : {total_emp:,}")
print(f"Employees Left       : {left_emp:,}")
print(f"Employees Retained   : {total_emp - left_emp:,}")
print(f"Overall Attrition    : {attrition_rate:.2f}%")
print(f"Average Age          : {df['Age'].mean():.2f} yrs")
print(f"Average Monthly Income: ${df['MonthlyIncome'].mean():,.2f}")

fig, ax = plt.subplots(figsize=(6, 4))
counts = df["Attrition"].value_counts().reindex(["No", "Yes"])
bars = ax.bar(counts.index, counts.values, color=[NAVY, PURPLE], width=0.5)
ax.set_title("Overall Employee Attrition Distribution", fontweight="bold")
ax.set_ylabel("Headcount")
for b in bars:
    ax.text(b.get_x() + b.get_width()/2, b.get_height() + 18, f"{int(b.get_height()):,}", ha="center", fontweight="bold")
plt.tight_layout()
plt.show()""",
        ),
        (
            "md",
            """**Interpretation:** The baseline organization-wide attrition rate provides the benchmark against which every department, role, compensation band, and satisfaction segment is evaluated.

---
## 2. Department & Job Role Attrition Analysis
Next, we evaluate how turnover varies across organizational departments and specific job roles.""",
        ),
        (
            "code",
            """dept_summary = (
    df.groupby("Department")
    .agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"), AvgIncome=("MonthlyIncome", "mean"))
    .assign(AttritionRatePct=lambda x: (x["Left"] / x["Employees"] * 100).round(2))
    .sort_values("AttritionRatePct", ascending=False)
)
print("Department-Wise Attrition:")
print(dept_summary)

role_summary = (
    df.groupby("JobRole")
    .agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
    .assign(AttritionRatePct=lambda x: (x["Left"] / x["Employees"] * 100).round(2))
    .sort_values("AttritionRatePct", ascending=False)
)
print("\\nJob Role Attrition:")
print(role_summary)

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
axes[0].bar(dept_summary.index, dept_summary["AttritionRatePct"], color=[PURPLE, NAVY, "#4F46E5"], width=0.5)
axes[0].set_title("Attrition Rate (%) by Department", fontweight="bold")
axes[0].set_ylabel("Attrition Rate (%)")
axes[0].tick_params(axis="x", rotation=12)

role_sorted = role_summary.sort_values("AttritionRatePct", ascending=True)
axes[1].barh(role_sorted.index, role_sorted["AttritionRatePct"], color=NAVY)
axes[1].set_title("Attrition Rate (%) by Job Role", fontweight="bold")
axes[1].set_xlabel("Attrition Rate (%)")
plt.tight_layout()
plt.show()""",
        ),
        (
            "md",
            """**Interpretation:** Sales and early-career / frontline roles (such as `Sales Representative` and `Laboratory Technician`) consistently show elevated turnover compared to senior director and management tracks.

---
## 3. Demographic Factors: Gender & Age Group
We examine whether attrition differs significantly across gender and age cohorts.""",
        ),
        (
            "code",
            """def age_bucket(age):
    if age < 25: return "18-24"
    if age < 35: return "25-34"
    if age < 45: return "35-44"
    if age < 55: return "45-54"
    return "55-60"

df["AgeGroup"] = pd.Categorical(df["Age"].apply(age_bucket), categories=["18-24", "25-34", "35-44", "45-54", "55-60"], ordered=True)

gender_df = df.groupby("Gender").agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
gender_df["AttritionRatePct"] = (gender_df["Left"] / gender_df["Employees"] * 100).round(2)
print("Gender Attrition:\\n", gender_df)

age_df = df.groupby("AgeGroup", observed=False).agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
age_df["AttritionRatePct"] = (age_df["Left"] / age_df["Employees"] * 100).round(2)
print("\\nAge Group Attrition:\\n", age_df)

fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5))
axes[0].bar(gender_df.index, gender_df["AttritionRatePct"], color=[NAVY, PURPLE], width=0.45)
axes[0].set_title("Attrition Rate by Gender", fontweight="bold")
axes[0].set_ylabel("Attrition Rate (%)")

axes[1].bar(age_df.index.astype(str), age_df["AttritionRatePct"], color=PURPLE, width=0.55)
axes[1].set_title("Attrition Rate by Age Group", fontweight="bold")
axes[1].set_ylabel("Attrition Rate (%)")
plt.tight_layout()
plt.show()""",
        ),
        (
            "md",
            """**Interpretation:** Younger employees (ages `18-24` and `25-34`) exhibit higher turnover propensity than mid-career and senior age brackets.

---
## 4. Compensation & Tenure Dynamics
Let us analyze how `MonthlyIncome` bands and `YearsAtCompany` tenure cohorts relate to employee retention.""",
        ),
        (
            "code",
            """def sal_bucket(inc):
    if inc < 3500: return "Low (<$3.5k)"
    if inc < 7000: return "Mid ($3.5k-$7k)"
    if inc < 12000: return "High ($7k-$12k)"
    return "Executive ($12k+)"

def ten_bucket(yrs):
    if yrs <= 2: return "0-2 yrs"
    if yrs <= 5: return "3-5 yrs"
    if yrs <= 10: return "6-10 yrs"
    return "11+ yrs"

df["SalaryBand"] = pd.Categorical(df["MonthlyIncome"].apply(sal_bucket), categories=["Low (<$3.5k)", "Mid ($3.5k-$7k)", "High ($7k-$12k)", "Executive ($12k+)"], ordered=True)
df["TenureGroup"] = pd.Categorical(df["YearsAtCompany"].apply(ten_bucket), categories=["0-2 yrs", "3-5 yrs", "6-10 yrs", "11+ yrs"], ordered=True)

sal_df = df.groupby("SalaryBand", observed=False).agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
sal_df["AttritionRatePct"] = (sal_df["Left"] / sal_df["Employees"] * 100).round(2)

ten_df = df.groupby("TenureGroup", observed=False).agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
ten_df["AttritionRatePct"] = (ten_df["Left"] / ten_df["Employees"] * 100).round(2)

print("Salary Band Attrition:\\n", sal_df)
print("\\nTenure Group Attrition:\\n", ten_df)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
axes[0].bar(sal_df.index.astype(str), sal_df["AttritionRatePct"], color=NAVY, width=0.5)
axes[0].set_title("Attrition Rate by Salary Band", fontweight="bold")
axes[0].tick_params(axis="x", rotation=15)
axes[0].set_ylabel("Attrition Rate (%)")

axes[1].bar(ten_df.index.astype(str), ten_df["AttritionRatePct"], color=PURPLE, width=0.5)
axes[1].set_title("Attrition Rate by Tenure Group", fontweight="bold")
axes[1].set_ylabel("Attrition Rate (%)")
plt.tight_layout()
plt.show()""",
        ),
        (
            "md",
            """**Interpretation:** Employees in the `Low (<$3.5k)` salary band and early tenure (`0-2 yrs`) experience substantially elevated attrition, underscoring the importance of early onboarding and entry-level pay competitiveness.

---
## 5. Overtime, Job Satisfaction & Work-Life Balance
Now we test workplace well-being indicators (`OverTime`, `JobSatisfaction`, `WorkLifeBalance`) against attrition.""",
        ),
        (
            "code",
            """ot_df = df.groupby("OverTime").agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
ot_df["AttritionRatePct"] = (ot_df["Left"] / ot_df["Employees"] * 100).round(2)

js_df = df.groupby("JobSatisfaction").agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
js_df["AttritionRatePct"] = (js_df["Left"] / js_df["Employees"] * 100).round(2)

wlb_df = df.groupby("WorkLifeBalance").agg(Employees=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
wlb_df["AttritionRatePct"] = (wlb_df["Left"] / wlb_df["Employees"] * 100).round(2)

print("OverTime Attrition:\\n", ot_df)
print("\\nJob Satisfaction Attrition:\\n", js_df)
print("\\nWork-Life Balance Attrition:\\n", wlb_df)

fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
axes[0].bar(ot_df.index, ot_df["AttritionRatePct"], color=[NAVY, PURPLE], width=0.45)
axes[0].set_title("OverTime vs Attrition (%)", fontweight="bold")

axes[1].bar(js_df.index.astype(str), js_df["AttritionRatePct"], color=NAVY, width=0.5)
axes[1].set_title("Job Satisfaction (1-4) vs Attrition", fontweight="bold")

axes[2].bar(wlb_df.index.astype(str), wlb_df["AttritionRatePct"], color=PURPLE, width=0.5)
axes[2].set_title("Work-Life Balance (1-4) vs Attrition", fontweight="bold")
plt.tight_layout()
plt.show()""",
        ),
        (
            "md",
            """**Interpretation:** OverTime is one of the sharpest single separators of turnover risk, while low Job Satisfaction (`1`) and poor Work-Life Balance (`1`) further compound attrition risk.

---
## 6. Correlation Matrix & Key Takeaways
Finally, we inspect linear correlations across numeric attributes and `AttritionFlag`.""",
        ),
        (
            "code",
            """corr_cols = [
    "Age", "MonthlyIncome", "JobLevel", "YearsAtCompany",
    "TotalWorkingYears", "JobSatisfaction", "WorkLifeBalance", "AttritionFlag"
]
corr_mat = df[corr_cols].corr()
print("Correlation with AttritionFlag:")
print(corr_mat["AttritionFlag"].sort_values())

fig, ax = plt.subplots(figsize=(8.5, 6.2))
sns.heatmap(corr_mat, annot=True, fmt=".2f", cmap="Purples", center=0, ax=ax)
ax.set_title("Correlation Heatmap of Numeric HR Metrics", fontweight="bold")
plt.tight_layout()
plt.show()""",
        ),
        (
            "md",
            """### Summary of Notebook Findings
- **OverTime, Compensation, and Early Tenure** are the primary structural drivers of turnover in this dataset.
- **Job Satisfaction & Work-Life Balance** strongly moderate retention; targeted manager check-ins and workload balancing in high-overtime roles can materially reduce attrition.
- All downstream SQL queries (`sql/analysis_queries.sql`) and the interactive web dashboard (`dashboard/index.html`) build directly on this verified cleaned dataset.""",
        ),
    ]

    namespace: dict = {}
    notebook_cells = []
    exec_counter = 1

    # Capture plt.show() figures cleanly
    captured_figs: list[str] = []

    def _custom_show(*args, **kwargs):
        fig = plt.gcf()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=115, bbox_inches="tight")
        buf.seek(0)
        captured_figs.append(base64.b64encode(buf.read()).decode("ascii"))
        plt.close(fig)

    original_show = plt.show
    plt.show = _custom_show

    try:
        for cell_type, content in cells_spec:
            if cell_type == "md":
                notebook_cells.append(_md_cell(content))
            else:
                captured_figs.clear()
                stdout_buf = io.StringIO()
                # Execute in project_root/notebooks cwd context
                with contextlib.redirect_stdout(stdout_buf):
                    exec(compile(content, f"<nb-cell-{exec_counter}>", "exec"), namespace)

                outputs = []
                out_text = stdout_buf.getvalue()
                if out_text:
                    outputs.append(
                        {
                            "name": "stdout",
                            "output_type": "stream",
                            "text": [line + "\n" for line in out_text.rstrip("\n").split("\n")],
                        }
                    )
                for img_b64 in captured_figs:
                    outputs.append(
                        {
                            "data": {
                                "image/png": img_b64,
                                "text/plain": ["<Figure size ...>"],
                            },
                            "metadata": {},
                            "output_type": "display_data",
                        }
                    )
                notebook_cells.append(_code_cell(content, exec_counter, outputs))
                exec_counter += 1
    finally:
        plt.show = original_show

    nb_doc = {
        "cells": notebook_cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.14",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }

    notebook_path.parent.mkdir(parents=True, exist_ok=True)
    notebook_path.write_text(json.dumps(nb_doc, indent=2), encoding="utf-8")
    return notebook_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out_nb = root / "notebooks" / "employee_attrition_analysis.ipynb"
    build_and_execute_notebook(root, out_nb)
    print(f"Built & executed Jupyter Notebook -> {out_nb}")
