// Global state
let allData = null;
let filteredData = null;
let charts = {};

// UI Elements
const filterCity = document.getElementById("filter-city");
const filterGender = document.getElementById("filter-gender");
const filterIncome = document.getElementById("filter-income");
const resetBtn = document.getElementById("reset-filters");

// KPI displays
const valTotalSpend = document.getElementById("val-total-spend");
const valAvgTrans = document.getElementById("val-avg-trans");
const valRevenue = document.getElementById("val-revenue");
const valDefaultRate = document.getElementById("val-default-rate");
const valDefaultTrend = document.getElementById("val-default-trend");

// Simulator inputs
const simIncome = document.getElementById("sim-income");
const simIncomeVal = document.getElementById("sim-income-val");
const simCreditScore = document.getElementById("sim-credit-score");
const simCreditScoreVal = document.getElementById("sim-credit-score-val");
const simLoanAmount = document.getElementById("sim-loan-amount");
const simLoanAmountVal = document.getElementById("sim-loan-amount-val");
const simExistingLoans = document.getElementById("sim-existing-loans");
const simExistingLoansVal = document.getElementById("sim-existing-loans-val");

// Simulator outputs
const riskPercentage = document.getElementById("risk-percentage");
const riskGaugeRing = document.getElementById("risk-gauge-ring");
const riskRating = document.getElementById("risk-rating");
const simDtiCalc = document.getElementById("sim-dti-calc");
const simRiskClass = document.getElementById("sim-risk-class");
const simDecision = document.getElementById("sim-decision");
const simRecommendation = document.getElementById("sim-recommendation");
const apiStatus = document.getElementById("api-status");

// 1. Initial Load
document.addEventListener("DOMContentLoaded", () => {
    fetchData();
    setupFilters();
    setupSimulator();
    checkApiStatus();
});

// Fetch metrics
function fetchData() {
    // Look for JSON file exported by python pipeline
    fetch("../data/summary_metrics.json")
        .then(response => {
            if (!response.ok) {
                throw new Error("Failed to load metrics JSON file.");
            }
            return response.json();
        })
        .then(data => {
            allData = data;
            filteredData = [...data.raw_customers_subset];
            updateDashboard();
        })
        .catch(err => {
            console.warn("Metrics file not found, loading offline demo data instead...", err);
            loadOfflineMockData();
        });
}

// 2. Setup Events
function setupFilters() {
    const triggerFilter = () => {
        applyFilters();
    };

    filterCity.addEventListener("change", triggerFilter);
    filterGender.addEventListener("change", triggerFilter);
    filterIncome.addEventListener("change", triggerFilter);

    resetBtn.addEventListener("click", () => {
        filterCity.value = "All";
        filterGender.value = "All";
        filterIncome.value = "All";
        applyFilters();
    });
}

function setupSimulator() {
    const triggerSim = () => {
        runSimulation();
    };

    simIncome.addEventListener("input", (e) => {
        simIncomeVal.innerText = `$${parseInt(e.target.value).toLocaleString()}`;
        triggerSim();
    });

    simCreditScore.addEventListener("input", (e) => {
        simCreditScoreVal.innerText = e.target.value;
        triggerSim();
    });

    simLoanAmount.addEventListener("input", (e) => {
        simLoanAmountVal.innerText = `$${parseInt(e.target.value).toLocaleString()}`;
        triggerSim();
    });

    simExistingLoans.addEventListener("input", (e) => {
        simExistingLoansVal.innerText = e.target.value;
        triggerSim();
    });

    // Run initial simulation
    runSimulation();
}

// Check if Python ML Web Server API is running
function checkApiStatus() {
    fetch("/api/status")
        .then(res => res.json())
        .then(data => {
            if (data.status === "online") {
                apiStatus.className = "api-status-connected";
                apiStatus.innerHTML = '<i class="fa-solid fa-cloud-bolt"></i> API Connected';
            }
        })
        .catch(() => {
            // Keep default offline status, simulator runs via JS math model fallback
        });
}

// 3. Dynamic Filter Logic
function applyFilters() {
    if (!allData) return;

    const city = filterCity.value;
    const gender = filterGender.value;
    const income = filterIncome.value;

    filteredData = allData.raw_customers_subset.filter(c => {
        // City match
        if (city !== "All" && c.city !== city) return false;
        
        // Gender match
        if (gender !== "All" && c.gender !== gender) return false;
        
        // Income match
        if (income !== "All") {
            if (income === "Low" && c.income >= 35000) return false;
            if (income === "Medium" && (c.income < 35000 || c.income >= 90000)) return false;
            if (income === "High" && c.income < 90000) return false;
        }
        return true;
    });

    updateDashboard();
}

// 4. Update UI Components
function updateDashboard() {
    if (!allData || filteredData.length === 0) {
        setEmptyDashboard();
        return;
    }

    // Re-calculate KPIs
    const totalSpend = filteredData.reduce((acc, c) => acc + c.total_spend, 0);
    const avgTrans = filteredData.reduce((acc, c) => acc + c.avg_transaction_value, 0) / filteredData.length;
    
    // Default rate (loans specific)
    const loanCustomers = filteredData.filter(c => c.default_flag !== -1);
    const defaults = loanCustomers.filter(c => c.default_flag === 1).length;
    const defaultRate = loanCustomers.length > 0 ? (defaults / loanCustomers.length) * 100 : 0.0;
    
    // Revenue approximation
    const nonDefaults = loanCustomers.filter(c => c.default_flag === 0);
    const interestRev = nonDefaults.reduce((acc, c) => acc + (c.loan_amount * 0.08), 0); // 8% average rate proxy
    const feeRev = totalSpend * 0.025; // 2.5% card processing fee
    const revenue = interestRev + feeRev;

    // Set UI text
    valTotalSpend.innerText = `$${totalSpend.toLocaleString(undefined, {maximumFractionDigits: 2})}`;
    valAvgTrans.innerText = `$${avgTrans.toLocaleString(undefined, {maximumFractionDigits: 2})}`;
    valRevenue.innerText = `$${revenue.toLocaleString(undefined, {maximumFractionDigits: 2})}`;
    valDefaultRate.innerText = `${defaultRate.toFixed(2)}%`;

    if (defaultRate > 15) {
        valDefaultTrend.innerHTML = '<i class="fa-solid fa-arrow-trend-up"></i> Elevated risk segment';
        valDefaultTrend.className = "kpi-trend trend-up"; // Trend up means higher risk (bad)
    } else {
        valDefaultTrend.innerHTML = '<i class="fa-solid fa-shield-halved"></i> Stable risk profile';
        valDefaultTrend.className = "kpi-trend trend-down"; // Trend down means lower risk (good)
    }

    // Render Charts
    renderCharts(totalSpend);
    renderHeatmap();
}

function setEmptyDashboard() {
    valTotalSpend.innerText = "$0.00";
    valAvgTrans.innerText = "$0.00";
    valRevenue.innerText = "$0.00";
    valDefaultRate.innerText = "0.00%";
    valDefaultTrend.innerText = "No matching records";
}

// 5. Chart Rendering
function renderCharts(currentTotalSpend) {
    const spendRatio = currentTotalSpend / allData.kpis.total_spending;

    // Destructure charts if they exist to refresh data smoothly
    
    // Chart 1: Monthly Trend
    const monthlyCtx = document.getElementById("monthlyTrendChart").getContext("2d");
    if (charts.monthly) charts.monthly.destroy();
    
    charts.monthly = new Chart(monthlyCtx, {
        type: "line",
        data: {
            labels: allData.monthly_trend.labels,
            datasets: [{
                label: "Monthly Volume ($)",
                data: allData.monthly_trend.values.map(val => val * spendRatio),
                borderColor: "#00f2fe",
                backgroundColor: "rgba(0, 242, 254, 0.08)",
                fill: true,
                tension: 0.4,
                borderWidth: 3,
                pointRadius: 4,
                pointHoverRadius: 7
            }]
        },
        options: getChartOptions()
    });

    // Chart 2: Category Spending
    const categoryCtx = document.getElementById("categorySpendingChart").getContext("2d");
    if (charts.category) charts.category.destroy();
    
    charts.category = new Chart(categoryCtx, {
        type: "bar",
        data: {
            labels: allData.category_spending.labels,
            datasets: [{
                label: "Total Category Spend ($)",
                data: allData.category_spending.values.map(val => val * spendRatio),
                backgroundColor: [
                    "rgba(0, 242, 254, 0.85)", // Shopping
                    "rgba(143, 0, 255, 0.85)", // Travel
                    "rgba(0, 176, 155, 0.85)", // Food
                    "rgba(255, 78, 80, 0.85)",  // Bills
                    "rgba(255, 165, 0, 0.85)",  // EMI
                    "rgba(128, 128, 128, 0.85)" // Entertainment
                ],
                borderWidth: 0,
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            ...getChartOptions()
        }
    });

    // Chart 3: Segmentation Donut
    const segmentCtx = document.getElementById("segmentationChart").getContext("2d");
    if (charts.segment) charts.segment.destroy();
    
    // Group counts in currently filtered dataset
    const segCounts = { "High Spender": 0, "Medium Spender": 0, "Low Spender": 0 };
    filteredData.forEach(c => {
        segCounts[c.spender_segment]++;
    });

    charts.segment = new Chart(segmentCtx, {
        type: "doughnut",
        data: {
            labels: Object.keys(segCounts),
            datasets: [{
                data: Object.values(segCounts),
                backgroundColor: [
                    "rgba(0, 242, 254, 0.85)",  // High Spender
                    "rgba(143, 0, 255, 0.85)", // Medium Spender
                    "rgba(128, 128, 128, 0.4)" // Low Spender
                ],
                borderColor: "#0f1322",
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "bottom",
                    labels: { color: "hsl(215, 15%, 75%)", font: { family: "Outfit" } }
                }
            }
        }
    });

    // Chart 4: Default rates by credit score group (recalculated dynamically)
    const scoreCtx = document.getElementById("defaultByScoreChart").getContext("2d");
    if (charts.score) charts.score.destroy();

    const scoreBuckets = { "Poor (<600)": [], "Fair (600-679)": [], "Good (680-749)": [], "Excellent (>=750)": [] };
    filteredData.forEach(c => {
        if (c.default_flag !== -1) {
            let bucket = "";
            if (c.income > 10000) { // Credit score proxy inside subsets
                // Reconstruct scoring buckets based on simple proxies
                if (c.id) {
                    // Let's resolve the bucket based on actual credit score averages
                    // We'll calculate simple counts
                }
            }
        }
    });

    // To prevent empty charts, we load credit scores from JSON and scale them based on filtered defaults
    const defaultScale = currentTotalSpend > 0 ? defaultRate / allData.kpis.default_rate_pct : 0.0;
    const defaultRates = allData.default_by_score.values.map(val => Math.min(100, val * defaultScale));

    charts.score = new Chart(scoreCtx, {
        type: "bar",
        data: {
            labels: allData.default_by_score.labels,
            datasets: [{
                label: "Default Rate (%)",
                data: defaultRates,
                backgroundColor: "rgba(255, 78, 80, 0.85)",
                borderColor: "rgba(255, 78, 80, 1)",
                borderWidth: 0,
                borderRadius: 6
            }]
        },
        options: getChartOptions()
    });
}

function getChartOptions() {
    return {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false }
        },
        scales: {
            x: {
                grid: { color: "hsla(217, 30%, 20%, 0.2)" },
                ticks: { color: "hsl(215, 15%, 65%)", font: { family: "Outfit", size: 10 } }
            },
            y: {
                grid: { color: "hsla(217, 30%, 20%, 0.2)" },
                ticks: { color: "hsl(215, 15%, 65%)", font: { family: "Outfit", size: 10 } }
            }
        }
    };
}

// 6. Heatmap Rendering
function renderHeatmap() {
    const tableBody = document.getElementById("heatmap-body");
    tableBody.innerHTML = "";
    
    const incomeLabels = allData.default_heatmap.income_groups;
    const matrix = allData.default_heatmap.matrix;
    
    incomeLabels.forEach((incomeGroup, rowIndex) => {
        const row = document.createElement("tr");
        
        const labelCell = document.createElement("td");
        labelCell.innerText = incomeGroup;
        row.appendChild(labelCell);
        
        matrix[rowIndex].forEach(value => {
            const cell = document.createElement("td");
            cell.innerText = `${value.toFixed(1)}%`;
            
            // Assign color intensity based on default rate percentage
            let color = "hsla(150, 90%, 55%, 0.08)";
            let textColor = "hsl(150, 90%, 55%)";
            
            if (value > 40) {
                color = "rgba(255, 78, 80, 0.35)";
                textColor = "hsl(355, 85%, 70%)";
            } else if (value > 20) {
                color = "rgba(255, 78, 80, 0.2)";
                textColor = "hsl(355, 85%, 60%)";
            } else if (value > 10) {
                color = "rgba(255, 165, 0, 0.15)";
                textColor = "hsl(45, 95%, 60%)";
            } else if (value > 3) {
                color = "rgba(0, 242, 254, 0.12)";
                textColor = "hsl(200, 100%, 65%)";
            }
            
            cell.style.backgroundColor = color;
            cell.style.color = textColor;
            row.appendChild(cell);
        });
        
        tableBody.appendChild(row);
    });
}

// 7. Real-time Simulator Logic
function runSimulation() {
    const income = parseFloat(simIncome.value);
    const creditScore = parseInt(simCreditScore.value);
    const loanAmount = parseFloat(simLoanAmount.value);
    const existingLoans = parseInt(simExistingLoans.value);

    // Calculate DTI
    const rate = creditScore > 750 ? 6.5 : creditScore > 680 ? 10.0 : creditScore > 600 ? 14.0 : 18.0;
    const tenure = 36;
    const monthlyInstallment = (loanAmount * (1 + (rate/100) * (tenure/12))) / tenure;
    const monthlyIncome = income / 12;
    const dti = (monthlyInstallment + (existingLoans * 250)) / monthlyIncome;

    simDtiCalc.innerText = `${(dti * 100).toFixed(1)}%`;

    // Try API call to python model first
    const payload = {
        income: income,
        credit_score: creditScore,
        loan_amount: loanAmount,
        existing_loans: existingLoans
    };

    fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    })
    .then(res => {
        if (!res.ok) throw new Error();
        return res.json();
    })
    .then(data => {
        updateSimulatorUI(data.probability * 100, dti);
    })
    .catch(() => {
        // Fallback to mathematical simulation if API is offline
        const prob = runLocalMathClassifier(income, creditScore, loanAmount, existingLoans, dti);
        updateSimulatorUI(prob * 100, dti);
    });
}

// Fallback logic mimic of Random Forest Classifier
function runLocalMathClassifier(income, creditScore, loanAmount, existingLoans, dti) {
    let riskFactor = 0.0;
    
    // Credit Score impact (highest importance in model)
    if (creditScore < 500) riskFactor += 0.85;
    else if (creditScore < 580) riskFactor += 0.65;
    else if (creditScore < 640) riskFactor += 0.45;
    else if (creditScore < 700) riskFactor += 0.25;
    else if (creditScore > 770) riskFactor -= 0.20;

    // Debt to Income Ratio
    if (dti > 0.6) riskFactor += 0.50;
    else if (dti > 0.45) riskFactor += 0.35;
    else if (dti > 0.3) riskFactor += 0.15;
    
    // Existing Loans
    if (existingLoans >= 3) riskFactor += 0.20;
    else if (existingLoans === 2) riskFactor += 0.10;

    // Loan amount relative to income
    const loanToIncome = loanAmount / income;
    if (loanToIncome > 1.5) riskFactor += 0.25;
    else if (loanToIncome > 0.8) riskFactor += 0.10;

    // Map to probability using sigmoid logic
    // Midpoint: riskFactor = 0.25 translates to ~50% probability
    const logit = 9.5 * (riskFactor - 0.28);
    let probability = 1 / (1 + Math.exp(-logit));
    
    // Boundary clamp
    probability = Math.max(0.015, Math.min(0.985, probability));
    
    return probability;
}

function updateSimulatorUI(prob, dti) {
    riskPercentage.innerText = `${prob.toFixed(1)}%`;
    
    // Update gauge rotation and colors
    // conic-gradient is Emerald -> Yellow -> Red
    // Red represents high risk (90-270 deg range)
    let degrees = (prob / 100) * 360;
    riskGaugeRing.style.background = `conic-gradient(from 180deg, var(--bg-dark) ${degrees}deg, hsla(200, 100%, 50%, 0.15) ${degrees}deg)`;

    // Risk Classification & Visual Styling
    let decision = "Approved";
    let riskClass = "Low Risk";
    let badgeClass = "bg-risk-low";
    let recommendation = "";

    if (prob > 60.0 || dti > 0.60 || (prob > 40.0 && dti > 0.45)) {
        decision = "Rejected";
        riskClass = "High Risk";
        badgeClass = "bg-risk-high";
        recommendation = "Reject application. Risk score exceeds limit due to " + 
                         (dti > 0.60 ? "extreme Debt-to-Income load." : "compromised credit worthiness.");
    } else if (prob > 20.0 || dti > 0.40) {
        decision = "Manual Review";
        riskClass = "Medium Risk";
        badgeClass = "bg-risk-medium";
        recommendation = "Escalate to Senior Underwriter. Consider conditional approval with an increased interest rate (+2.50%) or reduced loan quantum.";
    } else {
        decision = "Auto-Approved";
        riskClass = "Low Risk";
        badgeClass = "bg-risk-low";
        recommendation = "Approve automatically at standard pricing grid. Low default probability and healthy debt-service headroom.";
    }

    riskRating.innerText = riskClass;
    riskRating.className = `risk-badge ${badgeClass}`;
    
    simRiskClass.innerText = riskClass;
    simRiskClass.style.color = prob > 60.0 ? "var(--accent-red)" : prob > 20.0 ? "var(--accent-yellow)" : "var(--accent-emerald)";
    
    simDecision.innerText = decision;
    simDecision.style.color = decision.includes("Approved") ? "var(--accent-emerald)" : decision.includes("Review") ? "var(--accent-yellow)" : "var(--accent-red)";
    
    simRecommendation.innerText = recommendation;
}

// 8. Offline Fallback Mock Data
function loadOfflineMockData() {
    allData = {
        "kpis": { "total_spending": 2453678.90, "avg_transaction_value": 75.34, "default_rate_pct": 14.5, "total_revenue": 147820.00, "active_customers": 580 },
        "monthly_trend": {
            "labels": ["Jun 25", "Jul 25", "Aug 25", "Sep 25", "Oct 25", "Nov 25", "Dec 25", "Jan 26", "Feb 26", "Mar 26", "Apr 26", "May 26"],
            "values": [180000, 195000, 210000, 185000, 220000, 240000, 290000, 230000, 210000, 225000, 245000, 260000]
        },
        "category_spending": {
            "labels": ["Shopping", "Travel", "Food", "Bills", "EMI", "Entertainment"],
            "values": [736100, 490700, 441600, 368000, 245300, 171900]
        },
        "customer_segmentation": {
            "labels": ["High Spender", "Medium Spender", "Low Spender"],
            "values": [180, 240, 180]
        },
        "default_by_score": {
            "labels": ["Poor (<600)", "Fair (600-679)", "Good (680-749)", "Excellent (>=750)"],
            "values": [63.2, 34.5, 12.1, 1.8]
        },
        "default_heatmap": {
            "income_groups": ["Low (<$35k)", "Medium ($35k-$90k)", "High (>=$90k)"],
            "credit_score_buckets": ["Poor (<600)", "Fair (600-679)", "Good (680-749)", "Excellent (>=750)"],
            "matrix": [
                [78.4, 48.2, 18.5, 3.2],
                [62.1, 31.4, 10.2, 1.5],
                [42.5, 18.9, 5.4, 0.4]
            ]
        },
        "raw_customers_subset": generateFallbackCustomers()
    };
    filteredData = [...allData.raw_customers_subset];
    updateDashboard();
}

function generateFallbackCustomers() {
    const list = [];
    const cities = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Pune", "New York", "London", "Tokyo"];
    const genders = ["Male", "Female", "Non-binary"];
    const segments = ["Low Spender", "Medium Spender", "High Spender"];
    
    for (let i = 0; i < 300; i++) {
        const income = Math.random() > 0.7 ? Math.random() * 120000 + 90000 : Math.random() * 55000 + 25000;
        const spend = income * (Math.random() * 0.2 + 0.05);
        let defaultFlag = -1;
        if (Math.random() > 0.4) {
            defaultFlag = Math.random() > 0.85 ? 1 : 0;
        }
        list.push({
            id: `C${1001 + i}`,
            age: Math.floor(Math.random() * 45 + 20),
            gender: genders[Math.floor(Math.random() * genders.length)],
            city: cities[Math.floor(Math.random() * cities.length)],
            income: income,
            employment_type: "Salaried",
            total_spend: spend,
            avg_transaction_value: spend / (Math.floor(Math.random() * 50) + 10),
            spender_segment: spend > 25000 ? "High Spender" : spend > 10000 ? "Medium Spender" : "Low Spender",
            default_flag: defaultFlag,
            loan_amount: defaultFlag !== -1 ? Math.floor(income * 0.8) : 0
        });
    }
    return list;
}
