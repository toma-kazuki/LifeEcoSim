import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import json
import os

# ---------------------------------------
# Global Settings
# ---------------------------------------
start_age = 26
end_age = 90
years = np.arange(start_age, end_age + 1)

# ---------------------------------------
# Career Paths
# ---------------------------------------
CAREER_PATHS_FILE = "career_paths.json"

# Default career paths (in USD)
default_career_paths = {
    "Academia": [
        (26, 30, 40_000),
        (30, 35, 50_000),
        (35, 45, 70_000),
        (45, 90, 90_000),
    ],
    "Industry": [
        (26, 30, 60_000),
        (30, 35, 80_000),
        (35, 45, 120_000),
        (45, 90, 150_000),
    ],
    "Global": [
        (26, 35, 120_000),
        (35, 45, 180_000),
        (45, 90, 250_000),
    ],
}

def load_career_paths():
    """Load career paths from JSON file, or return defaults if file doesn't exist"""
    if os.path.exists(CAREER_PATHS_FILE):
        try:
            with open(CAREER_PATHS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Convert lists back to tuples
                career_paths = {}
                for name, periods in data.items():
                    career_paths[name] = [tuple(p) for p in periods]
                return career_paths
        except Exception as e:
            st.error(f"Error loading career paths: {e}")
            return default_career_paths.copy()
    return default_career_paths.copy()

def save_career_paths(career_paths):
    """Save career paths to JSON file"""
    try:
        # Convert tuples to lists for JSON serialization
        data = {name: [list(p) for p in periods] for name, periods in career_paths.items()}
        with open(CAREER_PATHS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        st.error(f"Error saving career paths: {e}")
        return False

# Load career paths at startup
career_paths = load_career_paths()

# ---------------------------------------
# Education cost model (in USD)
# ---------------------------------------
children = [{"birth_age": 31}, {"birth_age": 33}]

education_costs = {
    "kindergarten": (3, 6, 4_000),
    "elementary":   (6, 12, 3_500),
    "junior_high":  (12, 15, 4_000),
    "high_school":  (15, 18, 5_000),
    "university":   (18, 22, 9_000),
}

# ---------------------------------------
# Helper functions
# ---------------------------------------
def get_salary(age, career_name):
    """Get salary for given age from career path"""
    path = career_paths[career_name]
    for (s, e, pay) in path:
        if s <= age < e:
            return pay
    return path[-1][2]


def calc_loan_payment(principal, yearly_rate, years):
    """Calculate annual mortgage payment (equal principal and interest)"""
    return principal * yearly_rate / (1 - (1 + yearly_rate)**(-years))


def investment_growth(asset, yearly_return, volatility):
    """Investment return with random volatility"""
    shock = np.random.normal(yearly_return, volatility)
    return asset * (1 + shock)

# ---------------------------------------
# Single life simulation
# ---------------------------------------
def simulate_once(
    housing_mode="Rent",
    career="Industry",
    inflation=0.02,
    invest_return=0.05,
    invest_vol=0.10,
    return_details=False,
    cost_settings=None,
):
    # Default cost settings (in USD)
    if cost_settings is None:
        cost_settings = {
            "initial_cash": 20_000,
            "base_living_cost": 24_000,
            "insurance_cost": 3_000,
            "house_price": 400_000,
            "downpayment": 80_000,
            "annual_rent": 18_000,
            "car_cost": 30_000,
            "car_cycle": 10,
            "house_purchase_age": 35,
            "loan_years": 35,
            "loan_rate": 0.04,
        }
    
    cash = cost_settings["initial_cash"]
    loan_balance = 0
    annual_loan_payment = 0

    base_living_cost = cost_settings["base_living_cost"]
    insurance_cost = cost_settings["insurance_cost"]
    house_purchase_age = cost_settings["house_purchase_age"]
    house_price = cost_settings["house_price"]
    downpayment = cost_settings["downpayment"]
    loan_years = cost_settings["loan_years"]
    loan_rate = cost_settings["loan_rate"]

    car_cycle = cost_settings["car_cycle"]
    car_cost = cost_settings["car_cost"]

    assets = []
    # Optional per-year breakdown for visualization
    yearly_details = []

    for age in years:

        salary = get_salary(age, career)
        take_home = salary * 0.80   # After taxes (~80%)

        living_cost = base_living_cost * ((1 + inflation)**(age - start_age))

        edu_cost = 0
        if cost_settings and "education_costs" in cost_settings:
            edu_costs = cost_settings["education_costs"]
        else:
            edu_costs = education_costs
            
        for child in children:
            c_age = age - child["birth_age"]
            for (stage, (s, e, cost)) in edu_costs.items():
                if s <= c_age < e:
                    edu_cost += cost * ((1 + inflation)**(age - start_age))

        insurance_payment = insurance_cost if age >= 37 else 0

        # Track car spending separately so we can visualize it
        car_spend = 0

        # ---- Housing ----
        if housing_mode == "Rent":
            housing_cost = cost_settings["annual_rent"]
        else:
            housing_cost = 0

        # ---- Own home purchase ----
        if housing_mode == "Own" and age == house_purchase_age:
            cash -= downpayment
            loan_balance = house_price - downpayment
            annual_loan_payment = calc_loan_payment(
                loan_balance, loan_rate, loan_years
            )

        if housing_mode == "Own" and loan_balance > 0:
            interest = loan_balance * loan_rate
            principal = annual_loan_payment - interest
            loan_balance -= principal
            housing_cost = annual_loan_payment

        # ---- Car purchase ----
        if (age - start_age) % car_cycle == 0 and age != start_age:
            cash -= car_cost
            car_spend = car_cost

        # ---- Investment random growth ----
        cash_before_invest = cash
        cash = investment_growth(cash, invest_return, invest_vol)
        investment_gain = cash - cash_before_invest

        total_cost = living_cost + edu_cost + insurance_payment + housing_cost
        total_spent = total_cost + car_spend
        net_saving = take_home - total_spent
        cash += net_saving

        assets.append(cash)

        if return_details:
            yearly_details.append(
                {
                    "age": int(age),
                    "salary": float(salary),
                    "take_home": float(take_home),
                    "living_cost": float(living_cost),
                    "education_cost": float(edu_cost),
                    "insurance_payment": float(insurance_payment),
                    "housing_cost": float(housing_cost),
                    "car_spend": float(car_spend),
                    "total_spent": float(total_spent),
                    "net_saving": float(net_saving),
                    "investment_gain": float(investment_gain),
                    "assets": float(cash),
                }
            )

    assets_array = np.array(assets)
    if return_details:
        return assets_array, yearly_details
    return assets_array

# ---------------------------------------
# Monte Carlo simulation
# ---------------------------------------
def run_monte_carlo(N, **params):
    results = np.zeros((N, len(years)))
    for i in range(N):
        results[i] = simulate_once(**params)
    return results

# ================================================================
#                     Streamlit Web Application
# ================================================================
st.title("📈 Interactive Life-Cycle Simulator")
st.write("Rent/Own Home × Career Path × Investment Risk × Monte Carlo Simulation")

# ------------- Sidebar UI ------------
st.sidebar.header("Simulation Settings")

# Career path selection (reload to get latest)
career_paths = load_career_paths()
career = st.sidebar.selectbox("Career Path", list(career_paths.keys()))

# ------------- Career Path Designer (toggleable) ------------
with st.sidebar.expander("🎯 Career Path Designer (Create / Edit Plan)", expanded=False):
    # Input for career path name
    new_career_name = st.text_input("Career Path Name", placeholder="e.g., My Custom Path", key="career_name_input")

    # Initialize session state for periods being edited
    if "editing_periods" not in st.session_state:
        st.session_state.editing_periods = []

    # Display existing periods for editing
    if new_career_name and new_career_name in career_paths:
        st.info(f"Editing existing path: {new_career_name}")
        # Initialize editing_periods if not already set or if name changed
        if (
            not st.session_state.editing_periods
            or st.session_state.get("last_edited_name") != new_career_name
        ):
            st.session_state.editing_periods = career_paths[new_career_name].copy()
            st.session_state.last_edited_name = new_career_name
        existing_periods = st.session_state.editing_periods
    else:
        # New plan: when the name changes, start with an empty list once,
        # then keep appending periods without clearing on every rerun.
        if (
            new_career_name
            and st.session_state.get("last_edited_name") != new_career_name
        ):
            st.session_state.editing_periods = []
            st.session_state.last_edited_name = new_career_name
        existing_periods = st.session_state.editing_periods

    # Display current periods
    if existing_periods:
        st.write("**Income Periods:**")
        periods_to_edit = []

        for i, (orig_start, orig_end, orig_salary) in enumerate(existing_periods):
            col1, col2, col3, col4 = st.columns([2, 2, 3, 1])
            with col1:
                start = st.number_input(
                    f"Start {i+1}", min_value=start_age, max_value=90, value=orig_start, key=f"start_{i}"
                )
            with col2:
                end = st.number_input(
                    f"End {i+1}", min_value=start, max_value=90, value=orig_end, key=f"end_{i}"
                )
            with col3:
                sal = st.number_input(
                    f"Salary {i+1} ($)", min_value=0, value=orig_salary, step=1_000, format="%d", key=f"sal_{i}"
                )
            with col4:
                if st.button("🗑️", key=f"del_{i}"):
                    st.session_state.editing_periods.pop(i)
                    st.rerun()
            periods_to_edit.append((start, end, sal))

        # Update session state with edited values
        if periods_to_edit != existing_periods:
            st.session_state.editing_periods = periods_to_edit
            periods_to_edit = st.session_state.editing_periods
    else:
        periods_to_edit = []

    # Determine sensible default start age for new period:
    # by default, begin at the end of the last existing period (if any)
    if periods_to_edit:
        last_end_age = max(p[1] for p in periods_to_edit)
    elif existing_periods:
        last_end_age = max(p[1] for p in existing_periods)
    else:
        last_end_age = start_age

    # Add new period
    st.write("**Add New Period:**")
    col1, col2, col3 = st.columns(3)
    with col1:
        default_start = last_end_age
        new_start = st.number_input(
            "Start Age",
            min_value=start_age,
            max_value=90,
            value=default_start,
            key="new_start",
        )
    with col2:
        # Ensure default end age is at least one year after start age
        default_end = min(90, new_start + 5)
        default_end = max(default_end, new_start + 1)
        new_end = st.number_input(
            "End Age",
            min_value=new_start,
            max_value=90,
            value=default_end,
            key="new_end",
        )
    with col3:
        new_salary = st.number_input("Salary ($)", min_value=0, value=50_000, step=1_000, format="%d", key="new_salary")

    if st.button("➕ Add Period"):
        if new_start < new_end:
            new_period = (new_start, new_end, new_salary)
            st.session_state.editing_periods.append(new_period)
            st.session_state.editing_periods.sort(key=lambda x: x[0])  # Sort by start age
            st.rerun()
        else:
            st.error("Start age must be less than end age")

    # Save button
    if new_career_name:
        if st.button("💾 Save Career Path", type="primary"):
            if not st.session_state.editing_periods:
                st.error("Please add at least one income period")
            else:
                # Validate periods cover the age range
                periods_to_save = st.session_state.editing_periods.copy()
                periods_to_save.sort(key=lambda x: x[0])
                if periods_to_save[0][0] > start_age:
                    st.warning(
                        f"First period starts at {periods_to_save[0][0]}, but simulation starts at {start_age}"
                    )

                career_paths[new_career_name] = periods_to_save
                if save_career_paths(career_paths):
                    st.success(f"Career path '{new_career_name}' saved!")
                    st.session_state.editing_periods = []
                    st.session_state.last_edited_name = None
                    st.rerun()

    # Delete career path
    st.write("---")
    st.subheader("Delete Career Path")
    paths_to_delete = [p for p in career_paths.keys() if p not in default_career_paths.keys()]
    if paths_to_delete:
        delete_path = st.selectbox("Select path to delete", paths_to_delete, key="delete_select")
        if st.button("🗑️ Delete", key="delete_btn"):
            del career_paths[delete_path]
            if save_career_paths(career_paths):
                st.success(f"Career path '{delete_path}' deleted!")
                st.rerun()
    else:
        st.info("No custom career paths to delete")

# Remaining simulation controls
housing_mode = st.sidebar.radio("Housing Mode", ["Rent", "Own"])

# Group macro & investment controls behind a toggle
with st.sidebar.expander("📊 Inflation & Investment Settings", expanded=False):
    inflation = st.slider("Inflation Rate", 0.0, 0.05, 0.02, 0.005)
    invest_return = st.slider("Investment Return (mean)", 0.0, 0.10, 0.05, 0.005)
    invest_vol = st.slider("Investment Volatility", 0.0, 0.30, 0.10, 0.01)

N = st.sidebar.slider("Monte Carlo Trials", 10, 1000, 200, 10)

# ------------- Cost Settings ------------
st.sidebar.header("💰 Cost Settings")
with st.sidebar.expander("View/Edit Costs", expanded=False):
    initial_cash = st.number_input("Initial Cash ($)", min_value=0, value=20_000, step=1_000, format="%d")
    base_living_cost = st.number_input("Base Living Cost ($/year)", min_value=0, value=24_000, step=1_000, format="%d")
    insurance_cost = st.number_input("Insurance Cost ($/year)", min_value=0, value=3_000, step=100, format="%d")

    st.write("**Housing:**")
    house_price = st.number_input("House Price ($)", min_value=0, value=400_000, step=10_000, format="%d")
    downpayment = st.number_input("Down Payment ($)", min_value=0, value=80_000, step=5_000, format="%d")
    annual_rent = st.number_input("Annual Rent ($)", min_value=0, value=18_000, step=1_000, format="%d")
    house_purchase_age = st.number_input("House Purchase Age", min_value=start_age, max_value=end_age, value=35)
    loan_years = st.number_input("Loan Years", min_value=1, max_value=50, value=35)
    loan_rate = st.slider("Loan Interest Rate", 0.0, 0.10, 0.04, 0.001)

    st.write("**Car:**")
    car_cost = st.number_input("Car Cost ($)", min_value=0, value=30_000, step=1_000, format="%d")
    car_cycle = st.number_input("Car Replacement Cycle (years)", min_value=1, max_value=20, value=10)

    st.write("**Education (per child, per year):**")
    edu_kindergarten = st.number_input("Kindergarten ($)", min_value=0, value=4_000, step=100, format="%d")
    edu_elementary = st.number_input("Elementary ($)", min_value=0, value=3_500, step=100, format="%d")
    edu_junior_high = st.number_input("Junior High ($)", min_value=0, value=4_000, step=100, format="%d")
    edu_high_school = st.number_input("High School ($)", min_value=0, value=5_000, step=100, format="%d")
    edu_university = st.number_input("University ($)", min_value=0, value=9_000, step=100, format="%d")

    cost_settings = {
        "initial_cash": initial_cash,
        "base_living_cost": base_living_cost,
        "insurance_cost": insurance_cost,
        "house_price": house_price,
        "downpayment": downpayment,
        "annual_rent": annual_rent,
        "car_cost": car_cost,
        "car_cycle": car_cycle,
        "house_purchase_age": house_purchase_age,
        "loan_years": loan_years,
        "loan_rate": loan_rate,
        "education_costs": {
            "kindergarten": (3, 6, edu_kindergarten),
            "elementary": (6, 12, edu_elementary),
            "junior_high": (12, 15, edu_junior_high),
            "high_school": (15, 18, edu_high_school),
            "university": (18, 22, edu_university),
        },
    }

if st.button("Run Simulation"):

    params = dict(
        housing_mode=housing_mode,
        career=career,
        inflation=inflation,
        invest_return=invest_return,
        invest_vol=invest_vol,
        cost_settings=cost_settings,
    )

    # ----- Single Trial -----
    st.subheader("Single Simulation Trial")
    single, details = simulate_once(**params, return_details=True)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(years, single, linewidth=3)
    ax.axhline(0, color="red", linestyle="--", label="Zero assets")
    ax.set_xlabel("Age", fontsize=12)
    ax.set_ylabel("Net Assets (USD)", fontsize=12)
    ax.set_title("Net Assets Over Lifetime", fontsize=14, fontweight='bold')
    # Format y-axis with thousands/millions
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x/1000:.0f}K' if x < 1_000_000 else f'${x/1_000_000:.1f}M'))
    ax.grid(True, alpha=0.3)
    ax.legend()
    st.pyplot(fig)

    # ----- Spending Breakdown (Single Trial) -----
    st.subheader("Spending Breakdown by Category (Single Trial)")

    # Prepare data for plotting
    ages_plot = [d["age"] for d in details]
    living = np.array([d["living_cost"] for d in details])
    education = np.array([d["education_cost"] for d in details])
    insurance = np.array([d["insurance_payment"] for d in details])
    housing = np.array([d["housing_cost"] for d in details])
    car = np.array([d["car_spend"] for d in details])

    fig_spend, ax_spend = plt.subplots(figsize=(10, 5))
    ax_spend.stackplot(
        ages_plot,
        living,
        education,
        insurance,
        housing,
        car,
        labels=["Living", "Education", "Insurance", "Housing", "Car"],
        alpha=0.8,
    )
    ax_spend.set_xlabel("Age", fontsize=12)
    ax_spend.set_ylabel("Annual Spending (USD)", fontsize=12)
    ax_spend.set_title("Spending Breakdown by Category", fontsize=14, fontweight='bold')
    # Format y-axis with thousands
    ax_spend.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x/1000:.0f}K'))
    ax_spend.legend(loc="upper left", fontsize=9)
    ax_spend.grid(True, alpha=0.3)
    st.pyplot(fig_spend)

    # Show raw yearly details as a table
    st.subheader("Yearly Cash-Flow Details (Single Trial)")
    st.dataframe(details)

    # ----- Monte Carlo -----
    st.subheader(f"Monte Carlo ({N} trials) - Mean ± 1σ")

    results = run_monte_carlo(N, **params)
    mean_assets = results.mean(axis=0)
    std_assets = results.std(axis=0)
    upper = mean_assets + std_assets
    lower = mean_assets - std_assets

    fig2, ax2 = plt.subplots(figsize=(10, 5))
    ax2.plot(years, mean_assets, label="Mean", linewidth=2)
    ax2.fill_between(years, lower, upper, alpha=0.3, label="±1σ")
    ax2.axhline(0, color="red", linestyle="--", label="Zero assets")
    ax2.set_xlabel("Age", fontsize=12)
    ax2.set_ylabel("Net Assets (USD)", fontsize=12)
    ax2.set_title(f"Monte Carlo Simulation ({N} trials)", fontsize=14, fontweight='bold')
    # Format y-axis with thousands/millions
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x/1000:.0f}K' if x < 1_000_000 else f'${x/1_000_000:.1f}M'))
    ax2.grid(True, alpha=0.3)
    ax2.legend()
    st.pyplot(fig2)

