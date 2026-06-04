import os
import json
import urllib.parse
from http.server import SimpleHTTPRequestHandler, HTTPServer

# Resolve project path relative to this script
SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SERVER_DIR)
DASHBOARD_DIR = os.path.join(PROJECT_ROOT, "dashboard")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
MODEL_PATH = os.path.join(PROJECT_ROOT, "model", "default_risk_model.pkl")

class PortfolioDashboardHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Default behavior: serve from dashboard folder
        parsed_path = urllib.parse.urlparse(path).path
        
        # Route dashboard files
        if parsed_path == "/" or parsed_path == "":
            return os.path.join(DASHBOARD_DIR, "index.html")
            
        if parsed_path.startswith("/data/"):
            # Serve summary_metrics.json from the data folder
            filename = parsed_path.split("/data/")[-1]
            return os.path.join(DATA_DIR, filename)
            
        # Default fallback to serve from dashboard directory
        clean_path = parsed_path.lstrip("/")
        return os.path.join(DASHBOARD_DIR, clean_path)

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path).path
        if parsed_path == "/api/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "online"}).encode())
        else:
            super().do_GET()

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path).path
        if parsed_path == "/api/predict":
            # Read input parameters
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                params = json.loads(post_data.decode('utf-8'))
                prob = self.predict_default(params)
                
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"probability": float(prob)}).encode())
            except Exception as e:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def predict_default(self, params):
        # Extract inputs
        income = float(params.get("income", 75000))
        credit_score = float(params.get("credit_score", 700))
        loan_amount = float(params.get("loan_amount", 30000))
        existing_loans = float(params.get("existing_loans", 1))

        # Lazy imports to ensure server boots instantly
        try:
            import joblib
            import pandas as pd
            
            # Load pickled model
            if not os.path.exists(MODEL_PATH):
                raise FileNotFoundError("Model file not found. Running local fallback classifier.")
                
            model = joblib.load(MODEL_PATH)
            
            # Calculate engineered inputs
            # Interest rate proxy based on score
            rate = 6.5 if credit_score > 750 else 10.0 if credit_score > 680 else 14.0 if credit_score > 600 else 18.0
            tenure = 36.0
            monthly_installment = (loan_amount * (1 + (rate/100) * (tenure/12))) / tenure
            monthly_income = income / 12.0
            debt_to_income_ratio = (monthly_installment + (existing_loans * 250)) / monthly_income
            
            # Use training averages for behavior columns since we don't have a transaction history for simulator inputs
            df_features = pd.DataFrame([{
                "income": income,
                "credit_score": credit_score,
                "loan_amount": loan_amount,
                "existing_loans": existing_loans,
                "debt_to_income_ratio": debt_to_income_ratio,
                "spend_to_income_ratio": 0.15,
                "credit_utilization_proxy": 0.20,
                "high_risk_spend_pct": 0.35,
                "emi_dependency_ratio": 0.05
            }])
            
            # Execute model inference
            # Reorder columns to match model expectations
            cols = ["income", "credit_score", "loan_amount", "existing_loans",
                    "debt_to_income_ratio", "spend_to_income_ratio", 
                    "credit_utilization_proxy", "high_risk_spend_pct", "emi_dependency_ratio"]
            
            prob = model.predict_proba(df_features[cols])[0, 1]
            return prob
            
        except Exception as err:
            # Fallback to local rule-based mathematical model if libraries are missing or loading errors out
            print(f"Prediction engine warning: {err}. Using mathematical fallback model.")
            
            # Estimate DTI
            rate = 6.5 if credit_score > 750 else 10.0 if credit_score > 680 else 14.0 if credit_score > 600 else 18.0
            tenure = 36.0
            monthly_installment = (loan_amount * (1 + (rate/100) * (tenure/12))) / tenure
            monthly_income = income / 12.0
            dti = (monthly_installment + (existing_loans * 250)) / monthly_income

            # Simple logic simulation matching Python ML parameters
            risk_factor = 0.0
            if credit_score < 500: risk_factor += 0.85
            elif credit_score < 580: risk_factor += 0.65
            elif credit_score < 640: risk_factor += 0.45
            elif credit_score < 700: risk_factor += 0.25
            elif credit_score > 770: risk_factor -= 0.20

            if dti > 0.6: risk_factor += 0.50
            elif dti > 0.45: risk_factor += 0.35
            elif dti > 0.3: risk_factor += 0.15
            
            if existing_loans >= 3: risk_factor += 0.20
            elif existing_loans == 2: risk_factor += 0.10

            loan_to_income = loan_amount / income
            if loan_to_income > 1.5: risk_factor += 0.25
            elif loan_to_income > 0.8: risk_factor += 0.10

            import math
            logit = 9.5 * (risk_factor - 0.28)
            prob = 1 / (1 + math.exp(-logit))
            return max(0.015, min(0.985, prob))

def run(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, PortfolioDashboardHandler)
    print(f"Dashboard server successfully mounted.")
    print(f"Local URL: http://localhost:{port}/")
    print(f"Data files directory mapping: '{DATA_DIR}'")
    print("Press Ctrl+C to terminate server.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard server...")

if __name__ == "__main__":
    import sys
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run(port)
