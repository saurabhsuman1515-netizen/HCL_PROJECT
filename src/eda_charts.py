"""
Exploratory Data Analysis (EDA) & Chart Generation
--------------------------------------------------
Generates 11 publication-quality Matplotlib/Seaborn charts in outputs/charts/
and computes structured EDA summary statistics for downstream reporting.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.clean_data import assign_age_group, assign_salary_band, assign_tenure_group

NAVY = "#1E3A8A"
PURPLE = "#7C3AED"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"
CORAL = "#DC2626"
TEAL = "#0D9488"

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.labelcolor": "#1E293B",
        "text.color": "#0F172A",
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "grid.color": "#E2E8F0",
        "font.family": "sans-serif",
    }
)


def _add_footer(fig: plt.Figure, n_rows: int) -> None:
    fig.text(
        0.99,
        0.01,
        f"Source: Synthetic HR Analytics Dataset (N={n_rows:,})",
        ha="right",
        va="bottom",
        fontsize=8,
        color="#64748B",
        style="italic",
    )


def _enrich_eda_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["AttritionFlag"] = (out["Attrition"] == "Yes").astype(int)
    out["AgeGroup"] = pd.Categorical(
        out["Age"].apply(assign_age_group),
        categories=["18-24", "25-34", "35-44", "45-54", "55-60"],
        ordered=True,
    )
    out["SalaryBand"] = pd.Categorical(
        out["MonthlyIncome"].apply(assign_salary_band),
        categories=["Low (<$3.5k)", "Mid ($3.5k-$7k)", "High ($7k-$12k)", "Executive ($12k+)"],
        ordered=True,
    )
    out["TenureGroup"] = pd.Categorical(
        out["YearsAtCompany"].apply(assign_tenure_group),
        categories=["0-2 yrs", "3-5 yrs", "6-10 yrs", "11+ yrs"],
        ordered=True,
    )
    return out


def generate_eda_charts(df_clean: pd.DataFrame, charts_dir: Path) -> dict[str, Any]:
    """Generate all 11 EDA charts and return calculated summary metrics."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    df = _enrich_eda_df(df_clean)
    n_rows = len(df)
    generated_files: list[str] = []

    # 1. Overall Employee Attrition Rate
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    counts = df["Attrition"].value_counts().reindex(["No", "Yes"])
    bars = axes[0].bar(counts.index, counts.values, color=[NAVY, PURPLE], width=0.52)
    axes[0].set_title("Employee Attrition Headcount", fontsize=12, fontweight="bold", pad=10)
    axes[0].set_ylabel("Number of Employees")
    for bar in bars:
        h = bar.get_height()
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            h + 20,
            f"{int(h):,}\n({h / n_rows * 100:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    axes[0].set_ylim(0, counts.max() * 1.18)

    wedges, texts, autotexts = axes[1].pie(
        counts.values,
        labels=["Retained (No)", "Left (Yes)"],
        autopct="%1.1f%%",
        pctdistance=0.78,
        startangle=90,
        colors=[NAVY, PURPLE],
        wedgeprops={"width": 0.44, "edgecolor": "white", "linewidth": 2},
        textprops={"fontsize": 10, "fontweight": "bold"},
    )
    for at in autotexts:
        at.set_color("white")
    axes[1].set_title("Overall Attrition Share", fontsize=12, fontweight="bold", pad=10)
    fig.suptitle("1. Overall Employee Attrition Overview", fontsize=14, fontweight="bold", y=1.01)
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p1 = charts_dir / "01_overall_attrition.png"
    fig.savefig(p1, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p1.name)

    # 2. Department-wise Attrition
    dept_stats = (
        df.groupby("Department", observed=False)
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
        .sort_values("Rate", ascending=False)
    )
    fig, ax1 = plt.subplots(figsize=(9.5, 5.2))
    x = np.arange(len(dept_stats))
    bars = ax1.bar(x, dept_stats["Rate"], color=[PURPLE, NAVY, "#4F46E5"], width=0.52)
    ax1.set_xticks(x)
    ax1.set_xticklabels(dept_stats.index, fontsize=10.5, fontweight="bold")
    ax1.set_ylabel("Attrition Rate (%)", fontweight="bold")
    ax1.set_title("2. Department-Wise Attrition Rate & Headcount", fontsize=13, fontweight="bold", pad=12)
    ax1.set_ylim(0, dept_stats["Rate"].max() * 1.28)
    for bar, (_, row) in zip(bars, dept_stats.iterrows()):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.6,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p2 = charts_dir / "02_department_attrition.png"
    fig.savefig(p2, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p2.name)

    # 3. Gender-wise Attrition
    gender_stats = (
        df.groupby("Gender")
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8))
    ct_gender = pd.crosstab(df["Gender"], df["Attrition"])[["No", "Yes"]]
    ct_gender.plot(kind="bar", stacked=True, color=[NAVY, PURPLE], ax=axes[0], width=0.48)
    axes[0].set_title("Headcount by Gender & Attrition", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("Employees")
    axes[0].tick_params(axis="x", rotation=0)

    bars_g = axes[1].bar(gender_stats.index, gender_stats["Rate"], color=[NAVY, PURPLE], width=0.45)
    axes[1].set_title("Attrition Rate (%) by Gender", fontsize=11.5, fontweight="bold")
    axes[1].set_ylabel("Attrition Rate (%)")
    axes[1].set_ylim(0, gender_stats["Rate"].max() * 1.28)
    for bar, (_, row) in zip(bars_g, gender_stats.iterrows()):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    fig.suptitle("3. Gender-Wise Attrition Analysis", fontsize=13.5, fontweight="bold", y=1.01)
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p3 = charts_dir / "03_gender_attrition.png"
    fig.savefig(p3, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p3.name)

    # 4. Age-Group-wise Attrition
    age_stats = (
        df.groupby("AgeGroup", observed=False)
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
    )
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    bars_a = ax.bar(age_stats.index.astype(str), age_stats["Rate"], color=NAVY, width=0.55)
    max_idx = int(np.argmax(age_stats["Rate"].values))
    bars_a[max_idx].set_color(PURPLE)
    ax.set_title("4. Age-Group-Wise Attrition Rate", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Age Group (Years)", fontweight="bold")
    ax.set_ylabel("Attrition Rate (%)", fontweight="bold")
    ax.set_ylim(0, age_stats["Rate"].max() * 1.25)
    for bar, (_, row) in zip(bars_a, age_stats.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.6,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p4 = charts_dir / "04_age_group_attrition.png"
    fig.savefig(p4, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p4.name)

    # 5. Salary versus Attrition
    sal_stats = (
        df.groupby("SalaryBand", observed=False)
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.0))
    sns.boxplot(
        data=df,
        x="Attrition",
        y="MonthlyIncome",
        order=["No", "Yes"],
        hue="Attrition",
        palette={"No": NAVY, "Yes": PURPLE},
        legend=False,
        ax=axes[0],
        width=0.45,
    )
    axes[0].set_title("Monthly Income Distribution by Attrition", fontsize=11.5, fontweight="bold")
    axes[0].set_ylabel("Monthly Income ($)")
    axes[0].set_xlabel("Attrition Status")

    bars_s = axes[1].bar(sal_stats.index.astype(str), sal_stats["Rate"], color=PURPLE, width=0.52)
    axes[1].set_title("Attrition Rate (%) by Salary Band", fontsize=11.5, fontweight="bold")
    axes[1].set_ylabel("Attrition Rate (%)")
    axes[1].tick_params(axis="x", rotation=15)
    axes[1].set_ylim(0, sal_stats["Rate"].max() * 1.26)
    for bar, (_, row) in zip(bars_s, sal_stats.iterrows()):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )
    fig.suptitle("5. Monthly Income vs Employee Attrition", fontsize=13.5, fontweight="bold", y=1.01)
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p5 = charts_dir / "05_salary_vs_attrition.png"
    fig.savefig(p5, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p5.name)

    # 6. Job Satisfaction versus Attrition
    sat_labels = {1: "1 - Low", 2: "2 - Medium", 3: "3 - High", 4: "4 - Very High"}
    sat_stats = (
        df.groupby("JobSatisfaction")
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
    )
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    labels = [sat_labels[i] for i in sat_stats.index]
    bars_js = ax.bar(labels, sat_stats["Rate"], color=[PURPLE, "#6D28D9", "#3B82F6", NAVY], width=0.52)
    ax.set_title("6. Job Satisfaction Level vs Attrition Rate", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Attrition Rate (%)", fontweight="bold")
    ax.set_ylim(0, sat_stats["Rate"].max() * 1.25)
    for bar, (_, row) in zip(bars_js, sat_stats.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.6,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p6 = charts_dir / "06_job_satisfaction_attrition.png"
    fig.savefig(p6, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p6.name)

    # 7. Overtime versus Attrition
    ot_stats = (
        df.groupby("OverTime")
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
        .reindex(["No", "Yes"])
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8))
    ct_ot = pd.crosstab(df["OverTime"], df["Attrition"]).reindex(["No", "Yes"])[["No", "Yes"]]
    ct_ot.plot(kind="bar", color=[NAVY, PURPLE], ax=axes[0], width=0.5)
    axes[0].set_title("Attrition Count by OverTime Status", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("OverTime")
    axes[0].set_ylabel("Employees")
    axes[0].tick_params(axis="x", rotation=0)

    bars_ot = axes[1].bar(ot_stats.index, ot_stats["Rate"], color=[NAVY, PURPLE], width=0.45)
    axes[1].set_title("Attrition Rate (%) by OverTime Status", fontsize=11.5, fontweight="bold")
    axes[1].set_xlabel("OverTime")
    axes[1].set_ylabel("Attrition Rate (%)")
    axes[1].set_ylim(0, ot_stats["Rate"].max() * 1.25)
    for bar, (_, row) in zip(bars_ot, ot_stats.iterrows()):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.6,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    fig.suptitle("7. Impact of OverTime on Employee Attrition", fontsize=13.5, fontweight="bold", y=1.01)
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p7 = charts_dir / "07_overtime_attrition.png"
    fig.savefig(p7, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p7.name)

    # 8. Years at Company versus Attrition
    ten_stats = (
        df.groupby("TenureGroup", observed=False)
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
    )
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    bars_t = ax.bar(ten_stats.index.astype(str), ten_stats["Rate"], color=[PURPLE, "#4F46E5", NAVY, "#1E293B"], width=0.52)
    ax.set_title("8. Tenure (Years at Company) vs Attrition Rate", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Tenure Band", fontweight="bold")
    ax.set_ylabel("Attrition Rate (%)", fontweight="bold")
    ax.set_ylim(0, ten_stats["Rate"].max() * 1.25)
    for bar, (_, row) in zip(bars_t, ten_stats.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.6,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p8 = charts_dir / "08_tenure_attrition.png"
    fig.savefig(p8, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p8.name)

    # 9. Job Role versus Attrition
    role_stats = (
        df.groupby("JobRole")
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
        .sort_values("Rate", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(10.5, 6.0))
    colors_r = [PURPLE if r >= 20 else NAVY for r in role_stats["Rate"]]
    bars_r = ax.barh(role_stats.index, role_stats["Rate"], color=colors_r, height=0.6)
    ax.set_title("9. Job Role vs Attrition Rate", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Attrition Rate (%)", fontweight="bold")
    ax.set_xlim(0, role_stats["Rate"].max() * 1.25)
    for bar, (_, row) in zip(bars_r, role_stats.iterrows()):
        ax.text(
            bar.get_width() + 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"{row['Rate']:.1f}% ({int(row['Left'])}/{int(row['Total'])})",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
        )
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p9 = charts_dir / "09_job_role_attrition.png"
    fig.savefig(p9, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p9.name)

    # 10. Work-Life Balance versus Attrition
    wlb_labels = {1: "1 - Bad", 2: "2 - Good", 3: "3 - Better", 4: "4 - Best"}
    wlb_stats = (
        df.groupby("WorkLifeBalance")
        .agg(Total=("EmployeeID", "count"), Left=("AttritionFlag", "sum"))
        .assign(Rate=lambda x: x["Left"] / x["Total"] * 100)
    )
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    bars_w = ax.bar([wlb_labels[i] for i in wlb_stats.index], wlb_stats["Rate"], color=[PURPLE, "#4F46E5", NAVY, TEAL], width=0.52)
    ax.set_title("10. Work-Life Balance Rating vs Attrition Rate", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Attrition Rate (%)", fontweight="bold")
    ax.set_ylim(0, wlb_stats["Rate"].max() * 1.25)
    for bar, (_, row) in zip(bars_w, wlb_stats.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.6,
            f"{row['Rate']:.1f}%\n({int(row['Left'])}/{int(row['Total'])})",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p10 = charts_dir / "10_work_life_balance_attrition.png"
    fig.savefig(p10, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p10.name)

    # 11. Correlation Heatmap
    num_cols = [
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
        "AttritionFlag",
    ]
    corr = df[num_cols].corr()
    fig, ax = plt.subplots(figsize=(10.5, 8.2))
    sns.heatmap(
        corr,
        annot=True,
        fmt=".2f",
        cmap="Purples",
        center=0,
        linewidths=0.5,
        cbar_kws={"shrink": 0.8},
        ax=ax,
    )
    ax.set_title("11. Feature Correlation Matrix (Including Attrition Flag)", fontsize=13, fontweight="bold", pad=12)
    _add_footer(fig, n_rows)
    plt.tight_layout()
    p11 = charts_dir / "11_correlation_heatmap.png"
    fig.savefig(p11, dpi=150, bbox_inches="tight")
    plt.close(fig)
    generated_files.append(p11.name)

    return {
        "charts_generated": generated_files,
        "overall_attrition_rate_pct": round(float(df["AttritionFlag"].mean() * 100), 2),
        "department_summary": dept_stats.reset_index().to_dict(orient="records"),
        "overtime_summary": ot_stats.reset_index().to_dict(orient="records"),
        "tenure_summary": ten_stats.reset_index().astype({"TenureGroup": str}).to_dict(orient="records"),
        "salary_band_summary": sal_stats.reset_index().astype({"SalaryBand": str}).to_dict(orient="records"),
        "job_satisfaction_summary": sat_stats.reset_index().to_dict(orient="records"),
        "work_life_balance_summary": wlb_stats.reset_index().to_dict(orient="records"),
        "job_role_summary": role_stats.reset_index().to_dict(orient="records"),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    cleaned_csv = root / "data" / "processed" / "employee_attrition_cleaned.csv"
    df_c = pd.read_csv(cleaned_csv)
    summary = generate_eda_charts(df_c, root / "outputs" / "charts")
    print(f"Generated {len(summary['charts_generated'])} charts in outputs/charts/")
