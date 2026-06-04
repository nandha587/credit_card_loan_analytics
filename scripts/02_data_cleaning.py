import os
import pandas as pd

def main():
    print("Running data cleaning pipeline...")
    
    # 1. Load raw datasets
    if not (os.path.exists("data/raw_customers.csv") and 
            os.path.exists("data/raw_transactions.csv") and 
            os.path.exists("data/raw_loans.csv")):
        raise FileNotFoundError("Raw files not found. Run 01_generate_data.py first.")
        
    df_cust = pd.read_csv("data/raw_customers.csv")
    df_trans = pd.read_csv("data/raw_transactions.csv")
    df_loans = pd.read_csv("data/raw_loans.csv")
    
    # 2. Clean Customers Table
    print("Cleaning customers data...")
    # Drop duplicates
    initial_len = len(df_cust)
    df_cust = df_cust.drop_duplicates()
    if len(df_cust) < initial_len:
        print(f"Dropped {initial_len - len(df_cust)} duplicate customer rows.")
        
    # Check for missing values and impute if any
    null_counts = df_cust.isnull().sum()
    if null_counts.any():
        print("Imputing missing values in customers table...")
        df_cust["age"] = df_cust["age"].fillna(df_cust["age"].median())
        df_cust["income"] = df_cust["income"].fillna(df_cust["income"].median())
        df_cust["employment_type"] = df_cust["employment_type"].fillna("Salaried")
        
    # Standardize data types and formats
    df_cust["customer_id"] = df_cust["customer_id"].astype(str).str.strip()
    df_cust["gender"] = df_cust["gender"].astype(str).str.capitalize()
    df_cust["city"] = df_cust["city"].astype(str).str.strip()
    df_cust["income"] = df_cust["income"].astype(float)
    df_cust["age"] = df_cust["age"].astype(int)
    
    # Check boundaries
    df_cust = df_cust[df_cust["age"] >= 18]
    df_cust = df_cust[df_cust["income"] > 0]
    
    # 3. Clean Transactions Table
    print("Cleaning transactions data...")
    df_trans = df_trans.drop_duplicates()
    
    # Check for nulls
    if df_trans.isnull().sum().any():
        df_trans = df_trans.dropna()
        
    # Parse date and amounts
    df_trans["transaction_id"] = df_trans["transaction_id"].astype(str).str.strip()
    df_trans["customer_id"] = df_trans["customer_id"].astype(str).str.strip()
    df_trans["date"] = pd.to_datetime(df_trans["date"])
    df_trans["amount"] = df_trans["amount"].astype(float)
    df_trans["category"] = df_trans["category"].astype(str).str.strip()
    df_trans["payment_mode"] = df_trans["payment_mode"].astype(str).str.strip()
    
    # Drop negative transaction amounts
    df_trans = df_trans[df_trans["amount"] > 0]
    
    # 4. Clean Loans Table
    print("Cleaning loans data...")
    df_loans = df_loans.drop_duplicates()
    
    # Check for nulls
    if df_loans.isnull().sum().any():
        df_loans = df_loans.dropna()
        
    df_loans["loan_id"] = df_loans["loan_id"].astype(str).str.strip()
    df_loans["customer_id"] = df_loans["customer_id"].astype(str).str.strip()
    df_loans["loan_amount"] = df_loans["loan_amount"].astype(float)
    df_loans["interest_rate"] = df_loans["interest_rate"].astype(float)
    df_loans["tenure"] = df_loans["tenure"].astype(int)
    df_loans["credit_score"] = df_loans["credit_score"].astype(int)
    df_loans["monthly_income"] = df_loans["monthly_income"].astype(float)
    df_loans["existing_loans"] = df_loans["existing_loans"].astype(int)
    df_loans["default_flag"] = df_loans["default_flag"].astype(int)
    
    # Filter anomalies (e.g. credit score range 300 to 850)
    df_loans = df_loans[(df_loans["credit_score"] >= 300) & (df_loans["credit_score"] <= 850)]
    df_loans = df_loans[df_loans["loan_amount"] > 0]
    df_loans = df_loans[df_loans["default_flag"].isin([0, 1])]
    
    # 5. Save Cleaned Datasets
    df_cust.to_csv("data/clean_customers.csv", index=False)
    df_trans.to_csv("data/clean_transactions.csv", index=False)
    df_loans.to_csv("data/clean_loans.csv", index=False)
    
    print("Data cleaning complete. Cleaned files saved to 'data/clean_customers.csv', 'data/clean_transactions.csv', 'data/clean_loans.csv'.")

if __name__ == "__main__":
    main()
