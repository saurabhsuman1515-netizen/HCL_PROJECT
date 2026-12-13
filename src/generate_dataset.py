"""
Synthetic HR Dataset Generator
------------------------------
Generates a reproducible, realistic synthetic HR Analytics dataset inspired by
the IBM HR Analytics Employee Attrition & Performance structure.

NOTE: All records are 100% synthetic (generated using NumPy with SEED=42) and do
not represent real individuals or original IBM employee data.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
N_UNIQUE_EMPLOYEES = 1470
N_DUPLICATES = 25

DEPARTMENT_ROLES = {
    "Research & Development": {
        "prob": 0.65,
        "roles": {
            "Research Scientist": {"prob": 0.30, "levels": (1, 3), "base_attrition": 0.15},
            "Laboratory Technician": {"prob": 0.28, "levels": (1, 3), "base_attrition": 0.24},
            "Manufacturing Director": {"prob": 0.14, "levels": (3, 4), "base_attrition": 0.07},
            "Healthcare Representative": {"prob": 0.14, "levels": (2, 4), "base_attrition": 0.08},
            "Research Director": {"prob": 0.08, "levels": (4, 5), "base_attrition": 0.04},
            "Manager": {"prob": 0.06, "levels": (4, 5), "base_attrition": 0.05},
        },
    },
    "Sales": {
        "prob": 0.30,
        "roles": {
            "Sales Executive": {"prob": 0.72, "levels": (2, 4), "base_attrition": 0.18},
            "Sales Representative": {"prob": 0.20, "levels": (1, 2), "base_attrition": 0.36},
            "Manager": {"prob": 0.08, "levels": (4, 5), "base_attrition": 0.06},
        },
    },
    "Human Resources": {
        "prob": 0.05,
        "roles": {
            "Human Resources": {"prob": 0.78, "levels": (1, 3), "base_attrition": 0.20},
            "Manager": {"prob": 0.22, "levels": (4, 5), "base_attrition": 0.06},
        },
    },
}

LEVEL_SALARY_RANGES = {
    1: (2050, 3950),
    2: (4100, 7400),
    3: (7500, 11800),
    4: (12000, 16600),
    5: (16800, 19950),
}


def _sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


def generate_raw_dataset(output_path: Path, seed: int = SEED) -> pd.DataFrame:
    """Generate the synthetic raw HR dataset with controlled quality issues for cleaning."""
    rng = np.random.default_rng(seed)

    dept_names = list(DEPARTMENT_ROLES.keys())
    dept_probs = [DEPARTMENT_ROLES[d]["prob"] for d in dept_names]

    records = []
    for idx in range(N_UNIQUE_EMPLOYEES):
        emp_id = f"SYN-{1001 + idx}"
        department = str(rng.choice(dept_names, p=dept_probs))

        role_dict = DEPARTMENT_ROLES[department]["roles"]
        role_names = list(role_dict.keys())
        role_probs = [role_dict[r]["prob"] for r in role_names]
        job_role = str(rng.choice(role_names, p=role_probs))
        role_meta = role_dict[job_role]

        age = int(np.clip(np.round(rng.normal(36.8, 9.0)), 18, 60))
        gender = str(rng.choice(["Male", "Female"], p=[0.59, 0.41]))
        marital_status = str(
            rng.choice(
                ["Married", "Single", "Divorced"],
                p=[0.46, 0.32, 0.22] if age >= 26 else [0.24, 0.66, 0.10],
            )
        )
        education = int(rng.choice([1, 2, 3, 4, 5], p=[0.11, 0.19, 0.39, 0.27, 0.04]))
        business_travel = str(
            rng.choice(
                ["Travel_Rarely", "Travel_Frequently", "Non-Travel"],
                p=[0.71, 0.19, 0.10],
            )
        )

        max_work_years = max(0, age - 18)
        raw_work_years = int(np.round(rng.normal((age - 22) * 0.78, 3.2)))
        total_working_years = int(np.clip(raw_work_years, 0, max_work_years))

        min_lvl, max_lvl = role_meta["levels"]
        # Bias job level upward with total_working_years within the role's band
        if max_lvl == min_lvl:
            job_level = min_lvl
        else:
            exp_ratio = min(1.0, total_working_years / 22.0)
            mean_lvl = min_lvl + exp_ratio * (max_lvl - min_lvl)
            job_level = int(np.clip(np.round(rng.normal(mean_lvl, 0.55)), min_lvl, max_lvl))

        low_sal, high_sal = LEVEL_SALARY_RANGES[job_level]
        role_premium = 1.05 if department == "Sales" and job_role != "Sales Representative" else 1.0
        sal_center = low_sal + (high_sal - low_sal) * min(1.0, 0.25 + 0.65 * (total_working_years / 35.0))
        monthly_income = int(
            np.clip(
                np.round(rng.normal(sal_center * role_premium, (high_sal - low_sal) * 0.16)),
                low_sal,
                high_sal,
            )
        )

        if total_working_years == 0:
            years_at_company = 0
        else:
            tenure_raw = int(np.round(rng.gamma(shape=2.0, scale=max(1.2, total_working_years * 0.28))))
            years_at_company = int(np.clip(tenure_raw, 0, total_working_years))

        years_in_current_role = int(
            np.clip(np.round(years_at_company * rng.uniform(0.25, 0.95)), 0, years_at_company)
        )
        years_since_last_promotion = int(
            np.clip(np.round(years_at_company * rng.uniform(0.0, 0.65)), 0, years_at_company)
        )

        ot_prob = 0.32 if department == "Sales" else (0.29 if job_role == "Laboratory Technician" else 0.25)
        overtime = "Yes" if rng.random() < ot_prob else "No"

        job_satisfaction = int(rng.choice([1, 2, 3, 4], p=[0.19, 0.19, 0.31, 0.31]))
        env_satisfaction = int(rng.choice([1, 2, 3, 4], p=[0.19, 0.20, 0.31, 0.30]))
        work_life_balance = int(rng.choice([1, 2, 3, 4], p=[0.07, 0.23, 0.58, 0.12]))
        performance_rating = int(rng.choice([3, 4], p=[0.85, 0.15]))

        # Realistic logistic attrition risk model (calibrated around ~17% overall)
        base_p = role_meta["base_attrition"]
        logit = float(np.log(base_p / (1.0 - base_p))) - 0.95
        if overtime == "Yes":
            logit += 1.25
        if job_satisfaction == 1:
            logit += 0.85
        elif job_satisfaction == 2:
            logit += 0.30
        elif job_satisfaction == 4:
            logit -= 0.45

        if env_satisfaction == 1:
            logit += 0.55
        elif env_satisfaction == 4:
            logit -= 0.25

        if work_life_balance == 1:
            logit += 0.85
        elif work_life_balance == 4:
            logit -= 0.20

        if years_at_company <= 1:
            logit += 0.75
        elif years_at_company <= 3:
            logit += 0.25
        elif years_at_company >= 10:
            logit -= 0.50

        if monthly_income < 3500:
            logit += 0.60
        elif monthly_income > 11000:
            logit -= 0.55

        if age < 28:
            logit += 0.45
        elif age >= 45:
            logit -= 0.35

        if marital_status == "Single":
            logit += 0.40
        elif marital_status == "Divorced":
            logit -= 0.20

        if business_travel == "Travel_Frequently":
            logit += 0.50
        elif business_travel == "Non-Travel":
            logit -= 0.35

        if years_since_last_promotion >= 5 and years_at_company >= 6:
            logit += 0.35

        attrition_prob = _sigmoid(logit)
        attrition = "Yes" if rng.random() < attrition_prob else "No"

        records.append(
            {
                "EmployeeID": emp_id,
                "Age": age,
                "Gender": gender,
                "Department": department,
                "JobRole": job_role,
                "MonthlyIncome": monthly_income,
                "JobLevel": job_level,
                "YearsAtCompany": years_at_company,
                "TotalWorkingYears": total_working_years,
                "YearsInCurrentRole": years_in_current_role,
                "YearsSinceLastPromotion": years_since_last_promotion,
                "OverTime": overtime,
                "JobSatisfaction": job_satisfaction,
                "EnvironmentSatisfaction": env_satisfaction,
                "WorkLifeBalance": work_life_balance,
                "PerformanceRating": performance_rating,
                "BusinessTravel": business_travel,
                "Education": education,
                "MaritalStatus": marital_status,
                "Attrition": attrition,
            }
        )

    df = pd.DataFrame(records)

    # Introduce intentional data quality issues to demonstrate cleaning pipeline
    # 1. Missing values in numeric/ordinal/categorical columns
    miss_years_company = rng.choice(df.index, size=18, replace=False)
    df.loc[miss_years_company, "YearsAtCompany"] = np.nan

    miss_total_years = rng.choice(df.index, size=12, replace=False)
    df.loc[miss_total_years, "TotalWorkingYears"] = np.nan

    miss_income = rng.choice(df.index, size=10, replace=False)
    df.loc[miss_income, "MonthlyIncome"] = np.nan

    miss_jobsat = rng.choice(df.index, size=10, replace=False)
    df.loc[miss_jobsat, "JobSatisfaction"] = np.nan

    miss_wlb = rng.choice(df.index, size=8, replace=False)
    df.loc[miss_wlb, "WorkLifeBalance"] = np.nan

    miss_travel = rng.choice(df.index, size=6, replace=False)
    df.loc[miss_travel, "BusinessTravel"] = np.nan

    # 2. Salary outliers and invalid negative/zero salary records (non-overlapping with missing income)
    valid_sal_idx = df[df["MonthlyIncome"].notna()].index.to_numpy()
    outlier_picks = rng.choice(valid_sal_idx, size=8, replace=False)
    df.loc[outlier_picks[:5], "MonthlyIncome"] = [89500, 112000, 134000, 96000, 148000]
    df.loc[outlier_picks[5:], "MonthlyIncome"] = [-2400, 0, -1500]

    # 3. Invalid negative tenure & logical inconsistency (YearsInCurrentRole > YearsAtCompany)
    valid_tenure_idx = df[df["YearsAtCompany"].notna() & (df["YearsAtCompany"] >= 2)].index.to_numpy()
    tenure_picks = rng.choice(valid_tenure_idx, size=6, replace=False)
    df.loc[tenure_picks[:3], "YearsAtCompany"] = [-1, -3, -2]
    df.loc[tenure_picks[3:], "YearsInCurrentRole"] = df.loc[tenure_picks[3:], "YearsAtCompany"] + 4

    # 4. Inconsistent text formatting (extra spaces / casing)
    fmt_picks = rng.choice(df.index, size=6, replace=False)
    df.loc[fmt_picks[0], "Department"] = " sales "
    df.loc[fmt_picks[1], "Gender"] = "female"
    df.loc[fmt_picks[2], "OverTime"] = " yes "
    df.loc[fmt_picks[3], "Attrition"] = "no "
    df.loc[fmt_picks[4], "Gender"] = "MALE"
    df.loc[fmt_picks[5], "Department"] = "research & development"

    # 5. Append 25 duplicate employee records and shuffle deterministically
    dup_indices = rng.choice(df.index, size=N_DUPLICATES, replace=False)
    df_dups = df.loc[dup_indices].copy()
    df_raw = pd.concat([df, df_dups], ignore_index=True)
    df_raw = df_raw.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_raw.to_csv(output_path, index=False)
    return df_raw


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    out_csv = project_root / "data" / "raw" / "employee_attrition.csv"
    generated = generate_raw_dataset(out_csv)
    print(f"Generated synthetic raw dataset: {len(generated)} rows -> {out_csv}")
