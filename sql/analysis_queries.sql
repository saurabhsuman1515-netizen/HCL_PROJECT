-- ============================================================================
-- Employee Attrition Analysis - SQL Analytical Queries (SQLite)
-- ============================================================================

-- [Q1] Overall attrition rate
SELECT
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    SUM(CASE WHEN Attrition = 'No' THEN 1 ELSE 0 END) AS employees_retained,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct
FROM employees;

-- [Q2] Department-wise attrition
SELECT
    Department,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct
FROM employees
GROUP BY Department
ORDER BY attrition_rate_pct DESC;

-- [Q3] Job-role-wise attrition
SELECT
    Department,
    JobRole,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(MonthlyIncome), 2) AS avg_monthly_income
FROM employees
GROUP BY Department, JobRole
ORDER BY attrition_rate_pct DESC;

-- [Q4] Salary-band-wise attrition
SELECT
    CASE
        WHEN MonthlyIncome < 3500 THEN 'Low (<$3.5k)'
        WHEN MonthlyIncome < 7000 THEN 'Mid ($3.5k-$7k)'
        WHEN MonthlyIncome < 12000 THEN 'High ($7k-$12k)'
        ELSE 'Executive ($12k+)'
    END AS salary_band,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(MonthlyIncome), 2) AS avg_income
FROM employees
GROUP BY salary_band
ORDER BY avg_income ASC;

-- [Q5] Tenure-wise attrition
SELECT
    CASE
        WHEN YearsAtCompany <= 2 THEN '0-2 yrs'
        WHEN YearsAtCompany <= 5 THEN '3-5 yrs'
        WHEN YearsAtCompany <= 10 THEN '6-10 yrs'
        ELSE '11+ yrs'
    END AS tenure_group,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct
FROM employees
GROUP BY tenure_group
ORDER BY MIN(YearsAtCompany) ASC;

-- [Q6] Gender-wise attrition
SELECT
    Gender,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(MonthlyIncome), 2) AS avg_monthly_income
FROM employees
GROUP BY Gender
ORDER BY attrition_rate_pct DESC;

-- [Q7] Average salary by department
SELECT
    Department,
    COUNT(*) AS total_employees,
    ROUND(AVG(MonthlyIncome), 2) AS avg_monthly_income,
    MIN(MonthlyIncome) AS min_monthly_income,
    MAX(MonthlyIncome) AS max_monthly_income,
    ROUND(AVG(CASE WHEN Attrition = 'Yes' THEN MonthlyIncome END), 2) AS avg_income_left,
    ROUND(AVG(CASE WHEN Attrition = 'No' THEN MonthlyIncome END), 2) AS avg_income_retained
FROM employees
GROUP BY Department
ORDER BY avg_monthly_income DESC;

-- [Q8] Employees with high attrition risk indicators
SELECT
    EmployeeID,
    Department,
    JobRole,
    Age,
    MonthlyIncome,
    YearsAtCompany,
    OverTime,
    JobSatisfaction,
    WorkLifeBalance,
    Attrition,
    (
        CASE WHEN OverTime = 'Yes' THEN 1 ELSE 0 END
        + CASE WHEN JobSatisfaction <= 2 THEN 1 ELSE 0 END
        + CASE WHEN WorkLifeBalance = 1 THEN 1 ELSE 0 END
        + CASE WHEN YearsAtCompany <= 2 THEN 1 ELSE 0 END
        + CASE WHEN MonthlyIncome < 3500 THEN 1 ELSE 0 END
    ) AS risk_indicator_score
FROM employees
WHERE (
    CASE WHEN OverTime = 'Yes' THEN 1 ELSE 0 END
    + CASE WHEN JobSatisfaction <= 2 THEN 1 ELSE 0 END
    + CASE WHEN WorkLifeBalance = 1 THEN 1 ELSE 0 END
    + CASE WHEN YearsAtCompany <= 2 THEN 1 ELSE 0 END
    + CASE WHEN MonthlyIncome < 3500 THEN 1 ELSE 0 END
) >= 3
ORDER BY risk_indicator_score DESC, MonthlyIncome ASC;

-- [Q9] Department ranking using window functions
WITH dept_metrics AS (
    SELECT
        Department,
        COUNT(*) AS total_employees,
        SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
        ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct,
        ROUND(AVG(MonthlyIncome), 2) AS avg_monthly_income
    FROM employees
    GROUP BY Department
)
SELECT
    Department,
    total_employees,
    employees_left,
    attrition_rate_pct,
    avg_monthly_income,
    RANK() OVER (ORDER BY attrition_rate_pct DESC) AS attrition_risk_rank,
    DENSE_RANK() OVER (ORDER BY avg_monthly_income DESC) AS salary_rank
FROM dept_metrics
ORDER BY attrition_risk_rank ASC;

-- [Q10] Attrition comparison by overtime status
SELECT
    OverTime,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS employees_left,
    SUM(CASE WHEN Attrition = 'No' THEN 1 ELSE 0 END) AS employees_retained,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(WorkLifeBalance), 2) AS avg_work_life_balance
FROM employees
GROUP BY OverTime
ORDER BY attrition_rate_pct DESC;
