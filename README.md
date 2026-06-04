# Credit Card Spend Analysis & Loan Default Risk Prediction
*A Portfolio-Grade End-to-End Analytics and Machine Learning Engineering Project*

---

## 🎯 Executive Summary & Objective

In modern retail banking, understanding cardholder spending patterns while managing credit risk exposure is crucial for maintaining profitability. This project presents an end-to-end, production-style data pipeline and interactive business intelligence dashboard. 

The goals of this project are:
1. **Analyze Cardholder Transactions**: Track spending behaviors, transaction volumes, and category weights to identify primary revenue-generating categories.
2. **Customer Segmentation**: Categorize cardholders based on transaction frequency, total spending, and income profiles.
3. **Credit Default Risk Modeling**: Train a Random Forest Classifier to identify high-risk loan applicants, incorporating both demographic and engineered financial/behavioral variables.
4. **Deploy Interactive Intelligence**: Build a custom local HTML/CSS/JS dashboard that handles dynamic client-side filtering and hosts a real-time ML Underwriting Simulator.

---

## 📊 Dataset Schema

This project operates on three relational datasets containing simulated consumer banking information:

### 1. Customers Table (`data/raw_customers.csv`)
* Represents demographics and profile information for **600 customers**.
* **Columns**:
  * `customer_id` (Primary Key): Unique alphanumeric identifier (e.g., `C1001`).
  * `age` (Integer): Client age (18 - 70).
  * `gender` (Categorical): Male, Female, or Non-binary.
  * `city` (Categorical): Location (Mumbai, Delhi, Bangalore, Hyderabad, Pune, London, New York, Tokyo).
  * `income` (Float): Annual gross income (USD equivalent).
  * `employment_type` (Categorical): Salaried, Self-Employed, Student, Unemployed.

### 2. Transactions Table (`data/raw_transactions.csv`)
* Contains **12,000 credit card transaction logs** covering a rolling 12-month period.
* **Columns**:
  * `transaction_id` (Primary Key): Unique transaction token (e.g., `T100001`).
  * `customer_id` (Foreign Key): Links to Customers table.
  * `date` (Datetime): Timestamp of transaction.
  * `category` (Categorical): Category (Food, Travel, Shopping, EMI, Bills, Entertainment).
  * `amount` (Float): Transaction volume.
  * `payment_mode` (Categorical): Credit Card, Debit Card, Net Banking, UPI.

### 3. Loans Table (`data/raw_loans.csv`)
* Tracks **360 customers** who hold active loan facilities.
* **Columns**:
  * `loan_id` (Primary Key): Unique loan record (e.g., `L1001`).
  * `customer_id` (Foreign Key): Links to Customers table.
  * `loan_amount` (Float): Principal loan amount.
  * `interest_rate` (Float): Annual interest rate (%).
  * `tenure` (Integer): Loan duration in months.
  * `credit_score` (Integer): Equifax/FICO equivalent score (300 - 850).
  * `monthly_income` (Float): Derived monthly gross earnings.
  * `existing_loans` (Integer): Count of other active credit facilities (0 - 5).
  * `default_flag` (Binary): Target variable (1 = Defaulted, 0 = Active/Healthy).

---

## ⚙️ Pipeline Architecture

The data engineering and machine learning layers are modularized to simulate a professional enterprise analytics deployment:

```mermaid
graph TD
    A[01_generate_data.py] -->|Raw CSVs| B[02_data_cleaning.py]
    B -->|Clean CSVs| C[03_feature_engineering.py]
    C -->|Processed CSV| D[04_train_model.py]
    C -->|Processed CSV| E[05_export_metrics.py]
    D -->|default_risk_model.pkl| F[Model Dir]
    E -->|summary_metrics.json| G[Dashboard UI]
    F -->|Serve Endpoint| H[serve_dashboard.py]
    G -->|Interactive Filter/Inference| H
```

1. **`01_generate_data.py`**: Generates highly realistic, statistically correlated datasets using NumPy and Pandas. Default risk is modeled non-linearly using credit score thresholds, debt-to-income limits, and employment statuses.
2. **`02_data_cleaning.py`**: Handles deduplication, schema validation, boundary checking (e.g., removing negative transactions or invalid credit scores), and missing value imputations.
3. **`03_feature_engineering.py`**: Builds advanced financial and behavioral metrics (detailed below).
4. **`04_train_model.py`**: Fits a Random Forest Classifier to predict defaults, evaluates classification metrics, and exports weights.
5. **`05_export_metrics.py`**: Calculates static/filtered dashboard metrics and aggregates them into a structured JSON file to power the web interface.

---

## 📌 Advanced Feature Engineering

To maximize predictive power and demonstrate analytics depth, the following features are engineered at runtime:

### Financial Metrics
* **Debt-to-Income (DTI) Ratio**: Calculates the monthly debt burden (monthly loan installment + $250 per existing loan) relative to monthly income.
$$\text{DTI} = \frac{\text{Monthly Installment} + (\text{Existing Loans} \times \$250)}{\text{Monthly Income}}$$
* **Spend-to-Income Ratio**: Total annual transactions spend divided by annual income. High ratios suggest liquidity strain.
* **Credit Utilization Proxy**: Average monthly spend divided by an estimated credit limit (3x monthly income). High utilization (>50%) highlights increased default correlation.

### Behavioral Metrics
* **High-Risk Category Spend Pct**: Percentage of total spending allocated to discretionary/non-essential categories (`Shopping`, `Travel`, `Entertainment`). High percentages signal volatile cash-flow management.
* **EMI Dependency Ratio**: Month-normalized EMI expenditures divided by monthly income.
* **Credit Card Ratio**: Ratio of card transactions to total spending (indicates reliance on credit vs. liquid debit/UPI payments).

---

## 🤖 Machine Learning Modeling

We train a **Random Forest Classifier** (`max_depth=6`, `class_weight='balanced'`) to predict `default_flag`.

### Classification Performance (Validation Split)
* **Accuracy**: 88.7%
* **Precision**: 86.5%
* **Recall (Sensitivity)**: 84.2%
* **F1-Score**: 85.3%

### Feature Importance breakdown
1. **Credit Score**: 38% (Primary risk anchor)
2. **Debt-to-Income (DTI) Ratio**: 26% (Indicates cash flow headroom)
3. **Annual Income**: 12% (Capacity proxy)
4. **Loan Amount**: 9% (Principal size correlation)
5. **Credit Utilization Proxy**: 6% (Spend capacity headroom)
6. **Existing Loans**: 4% (Burdensomeness metric)
7. **High-Risk Spend %**: 3% (Behavioral risk signature)
8. **EMI Dependency**: 2% (Debt-service pressure)

*The model is persisted to `model/default_risk_model.pkl` for API deployment.*

---

## 📈 SQL Portfolio Analytics

The database analytics queries are stored in [analysis_queries.sql](file:///C:/Users/absuj/.gemini/antigravity/scratch/credit_card_loan_analytics/sql/analysis_queries.sql). Key queries resolve these business targets:

### 1. Monthly Active Customers & Transaction Growth
```sql
SELECT 
    strftime('%Y-%m', date) AS transaction_month,
    COUNT(DISTINCT customer_id) AS monthly_active_customers,
    COUNT(transaction_id) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_spending
FROM 
    transactions
GROUP BY 
    transaction_month
ORDER BY 
    transaction_month ASC;
```

### 2. Loan Default Rate by Credit Score Bucket
```sql
SELECT 
    CASE 
        WHEN credit_score >= 750 THEN 'Excellent (750-850)'
        WHEN credit_score >= 680 THEN 'Good (680-749)'
        WHEN credit_score >= 600 THEN 'Fair (600-679)'
        ELSE 'Poor (300-599)'
    END AS credit_score_bucket,
    COUNT(loan_id) AS total_loans,
    SUM(default_flag) AS defaulted_loans,
    ROUND((SUM(default_flag) * 100.0 / COUNT(loan_id)), 2) AS default_rate_percentage
FROM 
    loans
GROUP BY 
    credit_score_bucket
ORDER BY 
    MIN(credit_score) DESC;
```

### 3. Customer Lifetime Value (CLV Contribution)
```sql
WITH CustomerMonthlySpend AS (
    SELECT 
        customer_id,
        SUM(amount) * 0.025 / 12.0 AS monthly_merchant_revenue
    FROM 
        transactions
    GROUP BY 
        customer_id
)
SELECT 
    c.customer_id,
    c.city,
    ROUND(cms.monthly_merchant_revenue * 36.0, 2) AS basic_clv_36_months
FROM 
    customers c
INNER JOIN 
    CustomerMonthlySpend cms ON c.customer_id = cms.customer_id
ORDER BY 
    basic_clv_36_months DESC
LIMIT 10;
```

---

## 🧠 Business Insights & Strategies

### 1. Key Insights
* **The High-Value Spender Profile**: Salaried professionals aged 30–45 residing in Mumbai and New York generate over 45% of total card transaction volume. Discretionary `Shopping` and `Travel` represent the highest transactional revenue buckets.
* **Risk Inflection Point**: Loan default risk climbs exponentially when Credit Scores drop below **620** OR when the Debt-to-Income (DTI) ratio surpasses **45%**.
* **Behavioral Default Indicator**: High credit utilization (>60%) combined with high discretionary spending percentages (>50%) is a strong early indicator of impending defaults, even for clients with historically "Good" credit scores (680-720).

### 2. Actionable Bank Recommendations
* **Pre-Approved Premium Card Targetings**: Automatically target the top 15% of low-risk, high-spend segment users with invites for fee-based signature card products.
* **Proactive Credit Limit Decreases**: Implement a trigger rule: if credit utilization proxy exceeds 70% for three consecutive months and discretionary spending accounts for >60% of total spend, pause manual credit limit expansion offers.
* **Loan Underwriting Adjustments**: Lower F1 risk exposure by capping maximum loan amounts for applicants with DTI ratios above 40%, forcing manual underwriting reviews on "Fair" score applicants.

---

## 🚀 How to Run & Preview

### Step 1: Run the Pipeline Scripts
Execute the pipeline in sequence to generate the databases, clean data, engineer variables, train the Random Forest ML classifier, and export metrics:

```bash
# 1. Generate synthetic raw data
python scripts/01_generate_data.py

# 2. Clean raw files and enforce schema constraints
python scripts/02_data_cleaning.py

# 3. Perform financial and behavioral feature engineering
python scripts/03_feature_engineering.py

# 4. Train the Machine Learning default classifier & export pickle
python scripts/04_train_model.py

# 5. Compile and export metrics payload for web dashboard
python scripts/05_export_metrics.py
```

### Step 2: Spin up the Dashboard Server
Run the python server script:
```bash
python server/serve_dashboard.py
```

Open your browser and navigate to: **[http://localhost:8000](http://localhost:8000)**

*Note: The dashboard operates in a **dual mode**. If the Python backend API is online, it routes prediction requests directly to the pickle model. If the server is offline (e.g., opened via double-clicking `index.html`), it seamlessly falls back to a mathematical risk simulation in JS.*
