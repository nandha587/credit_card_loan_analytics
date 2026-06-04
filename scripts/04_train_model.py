import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

def main():
    print("Training default risk prediction model...")
    
    # 1. Load dataset
    if not os.path.exists("data/processed_dataset.csv"):
        raise FileNotFoundError("Processed dataset not found. Run 03_feature_engineering.py first.")
        
    df = pd.read_csv("data/processed_dataset.csv")
    
    # 2. Select Features and Target
    feature_cols = [
        "income", "credit_score", "loan_amount", "existing_loans",
        "debt_to_income_ratio", "spend_to_income_ratio", 
        "credit_utilization_proxy", "high_risk_spend_pct", "emi_dependency_ratio"
    ]
    target_col = "default_flag"
    
    X = df[feature_cols]
    y = df[target_col]
    
    # 3. Train-Test Split (80/20)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # 4. Train Model
    print("Fitting Random Forest Classifier...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=6,
        random_state=42,
        class_weight="balanced"
    )
    model.fit(X_train, y_train)
    
    # 5. Evaluate Model
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)
    rec = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)
    cm = confusion_matrix(y_test, y_pred)
    
    print("\n--- MODEL PERFORMANCE METRICS ---")
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1-Score:  {f1:.4f}")
    print("Confusion Matrix:")
    print(f"  [[TN={cm[0,0]}, FP={cm[0,1]}]")
    print(f"   [FN={cm[1,0]}, TP={cm[1,1]}]]")
    
    # Feature Importances
    importances = model.feature_importances_
    df_imp = pd.DataFrame({
        "Feature": feature_cols,
        "Importance": importances
    }).sort_values(by="Importance", ascending=False)
    print("\n--- FEATURE IMPORTANCES ---")
    for idx, row in df_imp.iterrows():
        print(f"{row['Feature']}: {row['Importance']:.4f}")
        
    # 6. Export Model
    os.makedirs("model", exist_ok=True)
    model_path = "model/default_risk_model.pkl"
    joblib.dump(model, model_path)
    print(f"\nModel exported to '{model_path}'.")
    
    # Export simple model coefficients and averages to JSON for client-side JS fallback
    # We'll save feature means so the client-side simulator can fill in missing features
    feature_means = X_train.mean().to_dict()
    
    # Let's save a simplified representation of the model for JS fallback (using a logistic regression approximation or rule set)
    # This enables a mock JS model to behave nearly identically to the RF model.
    # We will save this info inside 'data/summary_metrics.json' in script 5.

if __name__ == "__main__":
    main()
