-- ====================================================================
-- PROJECT: Credit Card Spend Analysis & Loan Default Risk Prediction
-- LAYER: SQL Analytics Layer
-- DIALECT: Compatible with PostgreSQL, MySQL, and SQLite (using standard ANSI SQL)
-- AUTHOR: Senior Data Analyst
-- ====================================================================

-- --------------------------------------------------------------------
-- TASK 1: Monthly Transaction Trend
-- Goal: Calculate monthly spend volume (total amount) and transaction frequency
-- --------------------------------------------------------------------
SELECT 
    strftime('%Y-%m', date) AS transaction_month, -- Use DATE_FORMAT(date, '%Y-%m') in MySQL or TO_CHAR(date, 'YYYY-MM') in PostgreSQL
    COUNT(transaction_id) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_spending,
    ROUND(AVG(amount), 2) AS average_transaction_value
FROM 
    transactions
GROUP BY 
    transaction_month
ORDER BY 
    transaction_month ASC;


-- --------------------------------------------------------------------
-- TASK 2: Category-wise Spending Analysis
-- Goal: Identify categories generating highest transaction volume and value
-- --------------------------------------------------------------------
WITH TotalSpendCTE AS (
    SELECT SUM(amount) AS grand_total FROM transactions
)
SELECT 
    t.category,
    COUNT(t.transaction_id) AS transaction_count,
    ROUND(SUM(t.amount), 2) AS category_spend,
    ROUND(AVG(t.amount), 2) AS avg_category_transaction,
    ROUND((SUM(t.amount) * 100.0 / (SELECT grand_total FROM TotalSpendCTE)), 2) AS percentage_of_total_spend
FROM 
    transactions t
GROUP BY 
    t.category
ORDER BY 
    category_spend DESC;


-- --------------------------------------------------------------------
-- TASK 3: Top 10 Customers by Total Spend
-- Goal: Identify high-value customers for premium credit card offerings
-- --------------------------------------------------------------------
SELECT 
    c.customer_id,
    c.age,
    c.gender,
    c.city,
    c.income AS annual_income,
    c.employment_type,
    COUNT(t.transaction_id) AS transaction_count,
    ROUND(SUM(t.amount), 2) AS total_spend
FROM 
    customers c
INNER JOIN 
    transactions t ON c.customer_id = t.customer_id
GROUP BY 
    c.customer_id, c.age, c.gender, c.city, c.income, c.employment_type
ORDER BY 
    total_spend DESC
LIMIT 10;


-- --------------------------------------------------------------------
-- TASK 4: Default Rate by Credit Score Bucket
-- Goal: Understand how risk correlates with credit scores
-- --------------------------------------------------------------------
SELECT 
    CASE 
        WHEN credit_score >= 750 THEN 'Excellent (750-850)'
        WHEN credit_score >= 680 THEN 'Good (680-749)'
        WHEN credit_score >= 600 THEN 'Fair (600-679)'
        ELSE 'Poor (300-599)'
    END AS credit_score_bucket,
    COUNT(loan_id) AS total_loans,
    SUM(default_flag) AS defaulted_loans,
    ROUND((SUM(default_flag) * 100.0 / COUNT(loan_id)), 2) AS default_rate_percentage,
    ROUND(AVG(loan_amount), 2) AS avg_loan_amount
FROM 
    loans
GROUP BY 
    credit_score_bucket
ORDER BY 
    MIN(credit_score) DESC;


-- --------------------------------------------------------------------
-- TASK 5: Monthly Active Customers
-- Goal: Track user engagement rate over time
-- --------------------------------------------------------------------
SELECT 
    strftime('%Y-%m', date) AS transaction_month,
    COUNT(DISTINCT customer_id) AS monthly_active_customers,
    COUNT(transaction_id) AS total_transactions,
    ROUND(COUNT(transaction_id) * 1.0 / COUNT(DISTINCT customer_id), 2) AS transactions_per_active_customer
FROM 
    transactions
GROUP BY 
    transaction_month
ORDER BY 
    transaction_month ASC;


-- --------------------------------------------------------------------
-- TASK 6: Bank Revenue & Financial Estimation
-- Goal: Estimate bank revenue generated from interest (from non-defaulters)
--       and transaction processing fees (assumed 2.5% merchant MDR)
-- --------------------------------------------------------------------
WITH InterestRevenue AS (
    -- Revenue from interest (only collected from active, non-defaulting loans)
    SELECT 
        SUM(loan_amount * (interest_rate / 100.0)) AS total_interest_revenue
    FROM 
        loans
    WHERE 
        default_flag = 0
),
MerchantFees AS (
    -- Revenue from 2.5% transaction processing fee
    SELECT 
        SUM(amount) * 0.025 AS total_merchant_fees
    FROM 
        transactions
)
SELECT 
    ROUND(ir.total_interest_revenue, 2) AS interest_revenue_non_default,
    ROUND(mf.total_merchant_fees, 2) AS transaction_fee_revenue,
    ROUND(ir.total_interest_revenue + mf.total_merchant_fees, 2) AS total_estimated_bank_revenue
FROM 
    InterestRevenue ir, MerchantFees mf;


-- --------------------------------------------------------------------
-- TASK 7: Customer Lifetime Value (CLV - Basic Financial Model)
-- Goal: Calculate customer value based on average monthly fee revenue, 
--       credit card usage frequency, and standard lifespan proxy (36 months)
-- --------------------------------------------------------------------
WITH CustomerMonthlySpend AS (
    SELECT 
        customer_id,
        SUM(amount) * 0.025 / 12.0 AS monthly_merchant_revenue -- 2.5% card processing fee split over 12 months
    FROM 
        transactions
    GROUP BY 
        customer_id
)
SELECT 
    c.customer_id,
    c.city,
    c.income AS annual_income,
    ROUND(cms.monthly_merchant_revenue, 2) AS avg_monthly_revenue_contribution,
    -- CLV = Monthly Contribution * Average Relationship Span (assumed 36 months for credit card customer)
    ROUND(cms.monthly_merchant_revenue * 36.0, 2) AS basic_clv_36_months
FROM 
    customers c
INNER JOIN 
    CustomerMonthlySpend cms ON c.customer_id = cms.customer_id
ORDER BY 
    basic_clv_36_months DESC
LIMIT 10;
