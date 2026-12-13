-- ============================================================================
-- Employee Attrition Analysis - SQLite Database Schema
-- Synthetic HR Dataset (IBM HR Analytics Structure, N=1,470)
-- ============================================================================

DROP VIEW IF EXISTS v_employee_enriched;
DROP TABLE IF EXISTS employees;

CREATE TABLE employees (
    EmployeeID              TEXT PRIMARY KEY,
    Age                     INTEGER NOT NULL CHECK (Age BETWEEN 18 AND 65),
    Gender                  TEXT NOT NULL CHECK (Gender IN ('Male', 'Female')),
    Department              TEXT NOT NULL,
    JobRole                 TEXT NOT NULL,
    MonthlyIncome           INTEGER NOT NULL CHECK (MonthlyIncome > 0),
    JobLevel                INTEGER NOT NULL CHECK (JobLevel BETWEEN 1 AND 5),
    YearsAtCompany          INTEGER NOT NULL CHECK (YearsAtCompany >= 0),
    TotalWorkingYears       INTEGER NOT NULL CHECK (TotalWorkingYears >= 0),
    YearsInCurrentRole      INTEGER NOT NULL CHECK (YearsInCurrentRole >= 0),
    YearsSinceLastPromotion INTEGER NOT NULL CHECK (YearsSinceLastPromotion >= 0),
    OverTime                TEXT NOT NULL CHECK (OverTime IN ('Yes', 'No')),
    JobSatisfaction         INTEGER NOT NULL CHECK (JobSatisfaction BETWEEN 1 AND 4),
    EnvironmentSatisfaction INTEGER NOT NULL CHECK (EnvironmentSatisfaction BETWEEN 1 AND 4),
    WorkLifeBalance         INTEGER NOT NULL CHECK (WorkLifeBalance BETWEEN 1 AND 4),
    PerformanceRating       INTEGER NOT NULL CHECK (PerformanceRating IN (3, 4)),
    BusinessTravel          TEXT NOT NULL,
    Education               INTEGER NOT NULL CHECK (Education BETWEEN 1 AND 5),
    MaritalStatus           TEXT NOT NULL,
    Attrition               TEXT NOT NULL CHECK (Attrition IN ('Yes', 'No'))
);

CREATE INDEX idx_employees_department ON employees (Department);
CREATE INDEX idx_employees_jobrole    ON employees (JobRole);
CREATE INDEX idx_employees_attrition  ON employees (Attrition);
CREATE INDEX idx_employees_overtime   ON employees (OverTime);

CREATE VIEW v_employee_enriched AS
SELECT
    *,
    CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END AS AttritionFlag,
    CASE
        WHEN Age < 25 THEN '18-24'
        WHEN Age < 35 THEN '25-34'
        WHEN Age < 45 THEN '35-44'
        WHEN Age < 55 THEN '45-54'
        ELSE '55-60'
    END AS AgeGroup,
    CASE
        WHEN MonthlyIncome < 3500 THEN 'Low (<$3.5k)'
        WHEN MonthlyIncome < 7000 THEN 'Mid ($3.5k-$7k)'
        WHEN MonthlyIncome < 12000 THEN 'High ($7k-$12k)'
        ELSE 'Executive ($12k+)'
    END AS SalaryBand,
    CASE
        WHEN YearsAtCompany <= 2 THEN '0-2 yrs'
        WHEN YearsAtCompany <= 5 THEN '3-5 yrs'
        WHEN YearsAtCompany <= 10 THEN '6-10 yrs'
        ELSE '11+ yrs'
    END AS TenureGroup,
    (
        CASE WHEN OverTime = 'Yes' THEN 1 ELSE 0 END
        + CASE WHEN JobSatisfaction <= 2 THEN 1 ELSE 0 END
        + CASE WHEN WorkLifeBalance = 1 THEN 1 ELSE 0 END
        + CASE WHEN YearsAtCompany <= 2 THEN 1 ELSE 0 END
        + CASE WHEN MonthlyIncome < 3500 THEN 1 ELSE 0 END
    ) AS RiskScore
FROM employees;
