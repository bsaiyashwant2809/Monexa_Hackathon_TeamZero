import os
from flask import Flask, render_template, request, jsonify
import matplotlib.pyplot as plt
import io
import base64

# --- App Initialization ---
app = Flask(__name__)

# --- Mock Financial Data (This would be updated by Pathway) ---
initial_data = {
    "monthly_revenue": 500000,   # ₹5,00,000
    "monthly_expenses": 400000,  # ₹4,00,000
    "current_cash": 3000000,     # ₹30,00,000
    "cost_per_engineer": 80000   # Cost of one engineer per month
}

# --- Usage Counters (In-memory for this example) ---
usage_stats = {
    "scenarios_tested": 0,
    "reports_exported": 0
}

# --- Core Financial Logic ---
def calculate_forecast(hires, marketing, price_increase):
    """Simulates the financial outcome based on user inputs."""
    
    # 1. Calculate New Revenue
    price_multiplier = 1 + (price_increase / 100)
    new_revenue = initial_data["monthly_revenue"] * price_multiplier
    
    # 2. Calculate New Expenses
    new_hiring_cost = hires * initial_data["cost_per_engineer"]
    new_expenses = initial_data["monthly_expenses"] + new_hiring_cost + marketing
    
    # 3. Calculate Monthly Burn/Profit
    monthly_net = new_revenue - new_expenses
    
    # 4. Calculate Runway
    # If we are profitable, runway is infinite; otherwise, calculate months left.
    if monthly_net >= 0:
        runway_months = "Infinite (Profitable)"
    else:
        # Avoid division by zero
        if initial_data["current_cash"] <= 0:
            runway_months = 0
        else:
            runway_months = round(initial_data["current_cash"] / abs(monthly_net), 1)

    return {
        "new_revenue": new_revenue,
        "new_expenses": new_expenses,
        "monthly_net": monthly_net,
        "runway_months": runway_months
    }

# --- Chart Generation ---
def generate_chart(forecast_data):
    """Generates a simple bar chart of financial data and returns a base64 string."""
    
    # Set Matplotlib style for dark theme
    plt.style.use('dark_background') # THIS IS THE NEW LINE!
    
    labels = ['Revenue', 'Expenses', 'Monthly Net']
    values = [forecast_data['new_revenue'], forecast_data['new_expenses'], forecast_data['monthly_net']]
    
    fig, ax = plt.subplots(figsize=(8, 5)) # Adjust figure size for better appearance
    
    # Custom colors for the bars
    bar_colors = ['#28a745', '#dc3545', '#007bff'] # Green, Red, Blue
    
    bars = ax.bar(labels, values, color=bar_colors)
    ax.set_ylabel('Amount (₹)', color='#e0e0e0')
    ax.set_title('Financial Forecast', color='#e0e0e0')
    ax.tick_params(axis='x', colors='#e0e0e0') # X-axis tick labels
    ax.tick_params(axis='y', colors='#e0e0e0') # Y-axis tick labels
    ax.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ','))) # Format y-axis ticks with commas

    # Make grid lines subtle
    ax.grid(axis='y', linestyle='--', alpha=0.3, color='#a0a0a0')
    
    # Remove top and right spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#383838')
    ax.spines['bottom'].set_color('#383838')

    # Save plot to a bytes buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', transparent=True) # transparent=True is important for dark theme
    plt.close(fig)
    buf.seek(0)
    
    # Encode buffer to base64 and decode to utf-8
    image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    return f"data:image/png;base64,{image_base64}"


# --- API Endpoints / Routes ---
@app.route("/")
def index():
    """Renders the main UI page."""
    return render_template("index.html", usage=usage_stats)

@app.route("/simulate", methods=["POST"])
def simulate():
    """Handles the simulation request from the UI."""
    data = request.json
    
    # --- FLEXPRICE INTEGRATION POINT (BILL PER SCENARIO) ---
    print(f"BILLING EVENT: Simulating scenario. User ID: XYZ") 
    # flexprice.bill(user_id="XYZ", event="scenario_simulated")
    
    usage_stats["scenarios_tested"] += 1
    
    forecast = calculate_forecast(
        hires=int(data["hires"]),
        marketing=int(data["marketing"]),
        price_increase=float(data["priceIncrease"])
    )
    
    chart_image_b64 = generate_chart(forecast)

    return jsonify({
        "forecast": forecast,
        "usage": usage_stats,
        "chart": chart_image_b64
    })
    
@app.route("/export", methods=["POST"])
def export():
    """Handles the report export request."""
    data = request.json
    forecast = data['forecast']

    # --- FLEXPRICE INTEGRATION POINT (BILL PER REPORT) ---
    print(f"BILLING EVENT: Exporting report. User ID: XYZ")
    # flexprice.bill(user_id="XYZ", event="report_exported")

    usage_stats["reports_exported"] += 1
    
    # Generate a simple text report
    report = f"""
    --- Financial Scenario Report ---
    Generated on: {data['timestamp']}
    
    Inputs:
    - New Hires: {data['inputs']['hires']} engineers
    - Extra Marketing Spend: ₹{int(data['inputs']['marketing']):,}
    - Product Price Increase: {data['inputs']['priceIncrease']}%

    Forecasted Outcomes:
    - New Monthly Revenue: ₹{int(forecast['new_revenue']):,}
    - New Monthly Expenses: ₹{int(forecast['new_expenses']):,}
    - Monthly Net (Profit/Loss): ₹{int(forecast['monthly_net']):,}
    - Cash Runway: {forecast['runway_months']}
    """
    
    return jsonify({
        "report": report.strip(),
        "usage": usage_stats
    })

# --- Main execution ---
if __name__ == "__main__":
    app.run(debug=True)
