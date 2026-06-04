import os
import pandas as pd
import numpy as np

def main():
    print("Running feature engineering pipeline...")
    
    # 1. Load cleaned datasets
    if not (os.path.exists("data/clean_customers.csv") and 
            os.path.exists("data/clean_transactions.csv") and 
            os.path.exists("data/clean_loans.csv")):
        raise FileNotFoundError("Cleaned files not found. Run 02_data_cleaning.py first.")
        
    df_cust = pd.read_csv("data/clean_customers.csv")
    df_trans = pd.read_csv("data/clean_transactions.csv")
    df_loans = pd.read_csv("data/clean_loans.csv")
    
    # 2. Aggregate Transactions per Customer
    print("Aggregating transaction data...")
    
    # Total spend & count
    trans_agg = df_trans.groupby("customer_id").agg(
        total_spend=("amount", "sum"),
        transaction_count=("amount", "count")
    ).reset_index()
    
    # Category spend (high risk discretionary categories: Shopping, Travel, Entertainment)
    discretionary_cats = ["Shopping", "Travel", "Entertainment"]
    df_trans["is_high_risk_cat"] = df_trans["category"].isin(discretionary_cats)
    
    high_risk_spend = df_trans[df_trans["is_high_risk_cat"]].groupby("customer_id")["amount"].sum().reset_index(name="high_risk_spend")
    emi_spend = df_trans[df_trans["category"] == "EMI"].groupby("customer_id")["amount"].sum().reset_index(name="emi_spend")
    cc_spend = df_trans[df_trans["payment_mode"] == "Credit Card"].groupby("customer_id")["amount"].sum().reset_index(name="credit_card_spend")
    
    # Merge aggregations
    df_features = df_cust.merge(trans_agg, on="customer_id", how="left")
    df_features = df_features.merge(high_risk_spend, on="customer_id", how="left")
    df_features = df_features.merge(emi_spend, on="customer_id", how="left")
    df_features = df_features.merge(cc_spend, on="customer_id", how="left")
    
    # Fill NaNs with 0 for customers with no transactions (or no specific categories)
    fill_cols = ["total_spend", "transaction_count", "high_risk_spend", "emi_spend", "credit_card_spend"]
    df_features[fill_cols] = df_features[fill_cols].fillna(0)
    
    # 3. Compute Customer-Level Features
    print("Computing customer financial and behavioral features...")
    df_features["monthly_income"] = df_features["income"] / 12
    
    # Avg Transaction Value
    df_features["avg_transaction_value"] = np.where(
        df_features["transaction_count"] > 0,
        df_features["total_spend"] / df_features["transaction_count"],
        0.0
    ).round(2)
    
    # Monthly Spend (assuming 12 months)
    df_features["monthly_spend"] = (df_features["total_spend"] / 12).round(2)
    
    # Transaction Frequency per month
    df_features["transaction_frequency"] = (df_features["transaction_count"] / 12).round(2)
    
    # Spend-to-Income Ratio (Annual spend / Annual income)
    df_features["spend_to_income_ratio"] = (df_features["total_spend"] / df_features["income"]).round(4)
    
    # Credit Limit Proxy (Based on standard bank underwriting proxy: 3x monthly income)
    df_features["credit_limit_proxy"] = df_features["monthly_income"] * 3
    
    # Credit Utilization Proxy (Monthly Spend / Credit Limit Proxy)
    df_features["credit_utilization_proxy"] = np.where(
        df_features["credit_limit_proxy"] > 0,
        df_features["monthly_spend"] / df_features["credit_limit_proxy"],
        0.0
    ).round(4)
    
    # Discretionary/High-Risk Spend %
    df_features["high_risk_spend_pct"] = np.where(
        df_features["total_spend"] > 0,
        df_features["high_risk_spend"] / df_features["total_spend"],
        0.0
    ).round(4)
    
    # EMI Dependency Ratio (Monthly EMI from transactions / Monthly income)
    df_features["emi_dependency_ratio"] = np.where(
        df_features["monthly_income"] > 0,
        (df_features["emi_spend"] / 12) / df_features["monthly_income"],
        0.0
    ).round(4)
    
    # Credit Card Ratio (CC spend / Total spend)
    df_features["credit_card_ratio"] = np.where(
        df_features["total_spend"] > 0,
        df_features["credit_card_spend"] / df_features["total_spend"],
        0.0
    ).round(4)
    
    # Customer Spend Segmentation based on total spend quantiles
    quantiles = df_features["total_spend"].quantile([0.33, 0.66]).values
    def segment_spend(spend):
        if spend <= quantiles[0]:
            return "Low Spender"
        elif spend <= quantiles[1]:
            return "Medium Spender"
        else:
            return "High Spender"
            
    df_features["spender_segment"] = df_features["total_spend"].apply(segment_spend)
    
    # 4. Integrate Loan Information (and calculate DTI)
    print("Integrating loan data and building risk features...")
    df_loans_clean = df_loans.copy()
    
    # Approximate monthly installment: simple amortization calculation
    # Installment = [Amount * (1 + (Rate/100) * (Tenure/12))] / Tenure
    df_loans_clean["monthly_installment"] = (
        df_loans_clean["loan_amount"] * (1 + (df_loans_clean["interest_rate"] / 100) * (df_loans_clean["tenure"] / 12))
    ) / df_loans_clean["tenure"]
    
    # Merge customer features with loan records (inner join to keep loan applicants for default analysis)
    df_loans_features = df_loans_clean.merge(
        df_features.drop(columns=["monthly_income"]), # Drop duplicate monthly_income column
        on="customer_id",
        how="inner"
    )
    
    # Debt-to-Income Ratio (DTI) = (Monthly installment + existing loans monthly estimate) / Monthly income
    # Let's assume each existing loan has an average installment of $250
    df_loans_features["debt_to_income_ratio"] = (
        (df_loans_features["monthly_installment"] + (df_loans_features["existing_loans"] * 250)) / 
        df_loans_features["monthly_income"]
    ).round(4)
    
    # Credit Score Buckets
    def score_bucket(score):
        if score >= 750:
            return "Excellent (750-850)"
        elif score >= 680:
            return "Good (680-749)"
        elif score >= 600:
            return "Fair (600-679)"
        else:
            return "Poor (300-599)"
            
    df_loans_features["risk_score_bucket"] = df_loans_features["credit_score"].apply(score_bucket)
    
    # Save the master features dataset
    df_features.to_csv("data/processed_customers_features.csv", index=False)
    df_loans_features.to_csv("data/processed_dataset.csv", index=False)
    
    print(f"Feature engineering complete. Merged model dataset size: {df_loans_features.shape}")
    print("Files saved to 'data/processed_customers_features.csv' and 'data/processed_dataset.csv'.")

if __name__ == "__main__":
    main()
