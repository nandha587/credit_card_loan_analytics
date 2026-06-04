import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

def main():
    print("Generating raw datasets...")
    
    # Set seed for reproducibility
    np.random.seed(42)
    random.seed(42)
    
    # 1. Generate Customers (500+ rows)
    num_customers = 600
    customer_ids = [f"C{1000 + i}" for i in range(1, num_customers + 1)]
    
    ages = np.random.randint(18, 71, size=num_customers)
    genders = np.random.choice(["Male", "Female", "Non-binary"], size=num_customers, p=[0.48, 0.48, 0.04])
    cities = np.random.choice(
        ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Pune", "New York", "London", "Tokyo"],
        size=num_customers,
        p=[0.2, 0.15, 0.15, 0.1, 0.1, 0.1, 0.1, 0.1]
    )
    
    # Annual income in USD
    incomes = []
    for _ in range(num_customers):
        # Income depends slightly on age
        base_income = random.choice([30000, 45000, 60000, 85000, 120000, 150000, 200000])
        variance = np.random.normal(0, 5000)
        income = max(15000, int(base_income + variance))
        incomes.append(income)
        
    employment_types = np.random.choice(
        ["Salaried", "Self-Employed", "Student", "Unemployed"],
        size=num_customers,
        p=[0.65, 0.20, 0.10, 0.05]
    )
    
    # Adjust income based on employment type
    for i in range(num_customers):
        if employment_types[i] == "Student":
            incomes[i] = random.randint(5000, 15000)
        elif employment_types[i] == "Unemployed":
            incomes[i] = random.randint(2000, 8000)
            
    df_customers = pd.DataFrame({
        "customer_id": customer_ids,
        "age": ages,
        "gender": genders,
        "city": cities,
        "income": incomes,
        "employment_type": employment_types
    })
    
    # 2. Generate Transactions (10,000+ rows)
    num_transactions = 12000
    transaction_ids = [f"T{100000 + i}" for i in range(1, num_transactions + 1)]
    
    t_customer_ids = np.random.choice(customer_ids, size=num_transactions)
    
    # Transaction categories and average transaction sizes
    categories = ["Food", "Travel", "Shopping", "EMI", "Bills", "Entertainment"]
    cat_probs = [0.25, 0.15, 0.30, 0.05, 0.15, 0.10]
    
    t_categories = np.random.choice(categories, size=num_transactions, p=cat_probs)
    t_amounts = []
    
    for cat in t_categories:
        if cat == "Food":
            amount = np.random.exponential(15) + 3
        elif cat == "Travel":
            amount = np.random.exponential(150) + 20
        elif cat == "Shopping":
            amount = np.random.exponential(80) + 10
        elif cat == "EMI":
            amount = np.random.exponential(350) + 100
        elif cat == "Bills":
            amount = np.random.exponential(70) + 15
        else: # Entertainment
            amount = np.random.exponential(40) + 5
        t_amounts.append(round(max(2.0, amount), 2))
        
    payment_modes = np.random.choice(
        ["Credit Card", "Debit Card", "Net Banking", "UPI"],
        size=num_transactions,
        p=[0.45, 0.25, 0.10, 0.20]
    )
    
    # Dates spanning the last 12 months
    start_date = datetime(2025, 6, 1)
    t_dates = [start_date + timedelta(days=random.randint(0, 365), minutes=random.randint(0, 1439)) for _ in range(num_transactions)]
    t_dates_str = [d.strftime("%Y-%m-%d %H:%M:%S") for d in t_dates]
    
    df_transactions = pd.DataFrame({
        "transaction_id": transaction_ids,
        "customer_id": t_customer_ids,
        "date": t_dates_str,
        "category": t_categories,
        "amount": t_amounts,
        "payment_mode": payment_modes
    })
    
    # 3. Generate Loans (linked dataset)
    # Assume around 60% of customers have loans
    loan_customers = random.sample(customer_ids, int(num_customers * 0.6))
    num_loans = len(loan_customers)
    
    loan_ids = [f"L{1000 + i}" for i in range(1, num_loans + 1)]
    
    # Credit Score generation
    # Base credit score linked to income and age
    credit_scores = []
    for cid in loan_customers:
        cust = df_customers[df_customers["customer_id"] == cid].iloc[0]
        base_score = 550
        if cust["income"] > 100000:
            base_score += 100
        elif cust["income"] > 60000:
            base_score += 50
        
        if cust["age"] > 40:
            base_score += 50
        
        if cust["employment_type"] == "Salaried":
            base_score += 50
            
        score = base_score + random.randint(-80, 100)
        score = min(850, max(300, score))
        credit_scores.append(score)
        
    loan_amounts = []
    interest_rates = []
    tenures = []
    existing_loans = np.random.choice([0, 1, 2, 3], size=num_loans, p=[0.5, 0.3, 0.15, 0.05])
    
    for i, cid in enumerate(loan_customers):
        cust = df_customers[df_customers["customer_id"] == cid].iloc[0]
        # Loan amount proportional to income
        max_loan = cust["income"] * 1.5
        loan_amt = round(random.uniform(5000, max_loan), -2)
        loan_amt = max(5000.0, min(250000.0, loan_amt))
        loan_amounts.append(loan_amt)
        
        # Interest rate depends on credit score
        score = credit_scores[i]
        if score > 750:
            rate = round(random.uniform(4.5, 8.0), 2)
        elif score > 680:
            rate = round(random.uniform(8.0, 12.0), 2)
        elif score > 600:
            rate = round(random.uniform(12.0, 16.0), 2)
        else:
            rate = round(random.uniform(16.0, 22.0), 2)
        interest_rates.append(rate)
        
        tenure = random.choice([12, 24, 36, 48, 60])
        tenures.append(tenure)
        
    # Generate default_flag based on risk rules
    default_flags = []
    for i, cid in enumerate(loan_customers):
        cust = df_customers[df_customers["customer_id"] == cid].iloc[0]
        score = credit_scores[i]
        loan_amt = loan_amounts[i]
        rate = interest_rates[i]
        ten = tenures[i]
        exist = existing_loans[i]
        
        # Calculate approximate monthly installment (Simple linear + interest)
        monthly_inst = (loan_amt * (1 + (rate/100) * (ten/12))) / ten
        monthly_inc = max(200, cust["income"] / 12)
        dti = monthly_inst / monthly_inc
        
        # Risk index starts at 0
        risk_score = 0.0
        
        # Low credit score increases risk
        if score < 550:
            risk_score += 0.65
        elif score < 620:
            risk_score += 0.45
        elif score < 680:
            risk_score += 0.25
        elif score > 760:
            risk_score -= 0.20
            
        # Debt to income ratio increases risk
        if dti > 0.5:
            risk_score += 0.40
        elif dti > 0.35:
            risk_score += 0.20
            
        # Unemployed/Students are higher risk
        if cust["employment_type"] == "Unemployed":
            risk_score += 0.35
        elif cust["employment_type"] == "Student":
            risk_score += 0.20
            
        # Existing loans increase burden
        if exist >= 2:
            risk_score += 0.15
            
        # Age risk (younger can be riskier in synthetic datasets)
        if cust["age"] < 25:
            risk_score += 0.10
            
        # Convert to probability using sigmoid-like function
        prob = 1 / (1 + np.exp(-10 * (risk_score - 0.35)))
        # Introduce small noise
        prob = max(0.01, min(0.99, prob + np.random.normal(0, 0.05)))
        
        flag = 1 if random.random() < prob else 0
        default_flags.append(flag)
        
    df_loans = pd.DataFrame({
        "loan_id": loan_ids,
        "customer_id": loan_customers,
        "loan_amount": loan_amounts,
        "interest_rate": interest_rates,
        "tenure": tenures,
        "credit_score": credit_scores,
        "monthly_income": [round(df_customers[df_customers["customer_id"] == cid]["income"].iloc[0] / 12, 2) for cid in loan_customers],
        "existing_loans": existing_loans,
        "default_flag": default_flags
    })
    
    # Save raw data to data/ folder
    os.makedirs("data", exist_ok=True)
    df_customers.to_csv("data/raw_customers.csv", index=False)
    df_transactions.to_csv("data/raw_transactions.csv", index=False)
    df_loans.to_csv("data/raw_loans.csv", index=False)
    
    print(f"Data generation complete.")
    print(f"Generated {len(df_customers)} customers, {len(df_transactions)} transactions, and {len(df_loans)} loans.")
    print("Files saved to 'data/raw_customers.csv', 'data/raw_transactions.csv', 'data/raw_loans.csv'.")

if __name__ == "__main__":
    main()
