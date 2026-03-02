import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import os
import sys
import seaborn as sns
from services.stock_api import fetch_live_stock_price


from models.stock_prediction import get_prediction_data
from services.news_api import fetch_company_news
from services.stock_api import fetch_company_valuation
from streamlit_autorefresh import st_autorefresh

#from services.news_api import fetch_indian_financial_news


st.markdown("""
<style>

/* ===== GLOBAL BACKGROUND ===== */
html, body, [class*="css"] {
    background-color: #f4f5f7 !important;
    color: #1f2937;
    font-family: 'Inter', 'Segoe UI', sans-serif;
}

/* ===== MAIN CONTAINER ===== */
.block-container {
    padding-top: 1rem !important;
    padding-bottom: 1rem !important;
    max-width: 1400px;
}

/* ===== HEADINGS ===== */
h1, h2, h3 {
    color: #111827;
    font-weight: 600;
}

/* ===== METRIC CARDS ===== */
[data-testid="metric-container"] {
    background-color: #ffffff;
    border-radius: 14px;
    padding: 16px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.06);
    border: 1px solid #e5e7eb;
}

/* Metric label */
[data-testid="metric-container"] label {
    color: #6b7280;
    font-size: 14px;
}

/* Metric value */
[data-testid="metric-container"] div {
    font-size: 22px;
    font-weight: 600;
    color: #111827;
}

/* ===== TABS ===== */
button[data-baseweb="tab"] {
    background-color: transparent;
    color: #6b7280;
    font-weight: 500;
    padding: 10px 16px;
}

button[data-baseweb="tab"]:hover {
    color: #111827;
}

button[data-baseweb="tab"][aria-selected="true"] {
    border-bottom: 3px solid #2563eb;
    color: #111827;
    font-weight: 600;
}

/* ===== DATAFRAMES ===== */
[data-testid="stDataFrame"] {
    background-color: #ffffff;
    border-radius: 12px;
    border: 1px solid #e5e7eb;
}

/* ===== CHART CONTAINERS ===== */
.stPlotlyChart, .stPyplot {
    background-color: #ffffff;
    border-radius: 14px;
    padding: 12px;
    border: 1px solid #e5e7eb;
}

/* ===== BUTTONS ===== */
.stButton > button {
    background-color: #2563eb;
    color: white;
    border-radius: 10px;
    padding: 8px 18px;
    font-weight: 500;
    border: none;
}

.stButton > button:hover {
    background-color: #1d4ed8;
}

/* ===== RADIO & SELECT ===== */
.stRadio, .stSelectbox {
    background-color: #ffffff;
    border-radius: 12px;
    padding: 12px;
    border: 1px solid #e5e7eb;
}

/* ===== NEWS TICKER ===== */
marquee {
    background-color: #ffffff;
    border-radius: 12px;
    padding: 10px;
    border: 1px solid #e5e7eb;
    color: #dc2626;
    font-weight: 500;
}

/* ===== HIDE STREAMLIT BRANDING ===== */
footer {visibility: hidden;}
header {visibility: hidden;}

</style>
""", unsafe_allow_html=True)


from streamlit_autorefresh import st_autorefresh

st_autorefresh(
    interval=300000,  # 5 minutes
    key="live_refresh"
)


# --------------------------------------------------
# BASE PATH
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)


#from services.news_api import fetch_indian_financial_news

# --------------------------------------------------
# HELPER FUNCTION: LATEST CLOSE FROM CSV (SINGLE SOURCE OF TRUTH)
# --------------------------------------------------



def render_news_ticker(company_name):
    news = fetch_company_news(company_name)

    if not news:
        st.warning("Live company news unavailable")
        return

    headlines = " 🔴 ".join([item["title"] for item in news[:8]])

    st.markdown(
        f"""
        <marquee behavior="scroll" direction="left" scrollamount="6"
        style="font-size:16px; color:#ff4b4b; font-weight:600;">
        📰 {headlines}
        </marquee>
        """,
        unsafe_allow_html=True
    )



def get_fallback_snapshot(company_folder):
    """
    Uses last available row from historical CSV
    """
    try:
        path = os.path.join(
            BASE_DIR, "..", "data", company_folder, f"{company_folder}_stock.csv"
        )

        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()

        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

        # Detect close/price column
        if "Close" in df.columns:
            price_col = "Close"
        elif "Price" in df.columns:
            price_col = "Price"
        else:
            return None

        df[price_col] = pd.to_numeric(df[price_col], errors="coerce")
        df = df.dropna().sort_values("Date")

        latest = df.iloc[-1]

        return {
            "open": latest.get("Open", latest[price_col]),
            "high": latest.get("High", latest[price_col]),
            "low": latest.get("Low", latest[price_col]),
            "close": latest[price_col],
            "trade_date": latest["Date"].strftime("%Y-%m-%d"),
            "source": "Historical (CSV)"
        }


    except Exception:
        return None

from datetime import datetime

def render_company_snapshot(company_folder):
    SYMBOL_MAP = {
        "pvr": "PVRINOX.NS",
        "dishtv": "DISHTV.NS",
        "suntv": "SUNTV.NS",
        "zee": "ZEEL.NS",
        "balaji": "BALAJITELE.NS",
        "saregama": "SAREGAMA.NS"
    }

    symbol = SYMBOL_MAP.get(company_folder)
    live = fetch_live_stock_price(symbol)

    checked_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ---------------- LIVE DATA ----------------
    if live and live.get("close"):
        data = {
            "open": live.get("open"),
            "high": live.get("high"),
            "low": live.get("low"),
            "close": live.get("close"),
            "trade_date": datetime.fromtimestamp(
                live.get("timestamp")
            ).strftime("%Y-%m-%d") if live.get("timestamp") else "N/A",
            "source": "Live (Yahoo Finance)"
        }

    # ---------------- FALLBACK ----------------
    else:
        fallback = get_fallback_snapshot(company_folder)
        if fallback:
            data = fallback
        else:
            data = {
                "open": None,
                "high": None,
                "low": None,
                "close": None,
                "trade_date": "N/A",
                "source": "Unavailable"
            }

    def safe(val):
        try:
            return f"₹ {float(val):,.2f}"
        except:
            return "N/A"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📈 Open", safe(data["open"]))
    c2.metric("⬆️ High", safe(data["high"]))
    c3.metric("⬇️ Low", safe(data["low"]))
    c4.metric("📉 Close", safe(data["close"]))

    st.caption(
        f"Data Source: {data['source']} | "
        f"Trade Date: {data['trade_date']} | "
        f"Live Checked: {checked_time}"
    )
          
    

def get_latest_close_from_api(company_folder):
    SYMBOL_MAP = {
        "pvr": "PVRINOX.NS",
        "dishtv": "DISHTV.NS",
        "suntv": "SUNTV.NS",
        "zee": "ZEEL.NS",
        "balaji": "BALAJITELE.NS",
        "saregama": "SAREGAMA.NS"
    }

    symbol = SYMBOL_MAP.get(company_folder)
    live = fetch_live_stock_price(symbol)

    if live and live.get("close"):
        try:
            return float(live["close"])
        except:
            return None

    return None


def get_current_price(company_folder):
    """
    Returns latest price from Yahoo, else CSV fallback
    """
    SYMBOL_MAP = {
        "pvr": "PVRINOX.NS",
        "dishtv": "DISHTV.NS",
        "suntv": "SUNTV.NS",
        "zee": "ZEEL.NS",
        "balaji": "BALAJITELE.NS",
        "saregama": "SAREGAMA.NS"
    }

    symbol = SYMBOL_MAP.get(company_folder)
    live = fetch_live_stock_price(symbol)

    # 1️⃣ Yahoo price
    if live and live.get("close"):
        try:
            return float(live["close"])
        except:
            pass

    # 2️⃣ CSV fallback
    try:
        path = os.path.join(
            BASE_DIR, "..", "data", company_folder, f"{company_folder}_stock.csv"
        )
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()

        price_col = "Close" if "Close" in df.columns else "Price"
        return float(df[price_col].iloc[-1])
    except:
        return None

    # --------------------------------------------------
# COMPANY SELECTION
# --------------------------------------------------
COMPANIES = {
    "PVR INOX Limited ": "pvr",
    "Dish TV India Ltd": "dishtv",
    "Sun TV Network Ltd": "suntv",
    "Zee Entertainment Enterprises": "zee",
    "Balaji Telefilms Ltd": "balaji",
    "Saregama India Ltd ": "saregama"
}

COMPANY_META = {
    "pvr": {
        "screener_code": "PVRINOX",
        "ipo_price": 225
    },

    "zee": {
        "screener_code": "ZEEL",
        "ipo_price": 245
    },
    "suntv": {
        "screener_code": "SUNTV",
        "ipo_price": 875
    },
    "balaji": {
        "screener_code": "BALAJITELE",
        "ipo_price": 115
    },
    "saregama": {
        "screener_code": "SAREGAMA",
        "ipo_price": 160
    },
    "dishtv": {
        "screener_code": "DISHTV",
        "ipo_price": 66
    }
}


selected_company = st.selectbox(
    "Select Company",
    list(COMPANIES.keys()),
    label_visibility="collapsed"
)


company_folder = COMPANIES[selected_company]


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(
    BASE_DIR,
    "..",
    "data",
    company_folder
)


# ---------------------------
# DATA DIRECTORY (IMPORTANT)
# ---------------------------
DATA_DIR = os.path.join(BASE_DIR, "..", "data", company_folder)


# 🔍 DEBUG (NOW IT WORKS)
#st.write("📂 DATA_DIR:", DATA_DIR)
#st.write("📁 Files in DATA_DIR:", os.listdir(DATA_DIR))

# --------------------------------------------------
# DATA LOADERS
# --------------------------------------------------


@st.cache_data
def load_income_expenditure(company_folder):
    path = os.path.join(BASE_DIR, "..", "data", company_folder, "income_expenditure.csv")
    return pd.read_csv(path)


@st.cache_data
def load_ratios(company_folder):
    path = os.path.join(BASE_DIR, "..", "data", company_folder, "financial_ratios.csv")
    return pd.read_csv(path)




# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="PVR INOX Limited Dashboard",
    layout="wide"
)

st.title("Company Financial Analysis & Stock Price Prediction")
st.subheader(f"{selected_company} | Entertainment Sector")

render_news_ticker(selected_company)


col1, col2 = st.columns(2)
with col1:
     st.subheader("📌 Company Snapshot")
     render_company_snapshot(company_folder)
with col2:
    st.subheader("📊 Market Valuation Metrics")

    meta = COMPANY_META.get(company_folder)
    valuation = fetch_company_valuation(meta["screener_code"]) if meta else None
    current_price = get_current_price(company_folder)

    if valuation:
        c1, c2, c3 = st.columns(3)

        # EPS
        eps = valuation["eps"]
        try:
            eps_val = float(eps)
            eps_display = f"{eps_val:.2f}"
        except:
            eps_val = None
            eps_display = "N/A"

        # P/E CALCULATION (FINAL)
        # EPS
        eps = valuation["eps"]
        try:
            eps_val = float(eps)
        except:
            eps_val = None

        current_price = get_current_price(company_folder)

        if eps_val is not None and eps_val > 0 and current_price:
            pe_display = round(current_price / eps_val, 2)
            pe_note = ""
        else:
            pe_display = "N/A"
            pe_note = "Not meaningful due to negative or zero earnings"

        c1.metric("📈 EPS", eps if eps else "N/A")
        c2.metric("📉 P/E Ratio", pe_display)
        c3.metric("🚀 IPO Price", f"₹ {meta['ipo_price']}")

        if pe_note:
            st.caption(f"ℹ️ {pe_note}.")





# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------
#pelu slidebar
#section = st.sidebar.radio(
#    "Go to",
#    [
#        "Financial Overview",
#      # "Ratio Analysis",
#        "Stock Price Prediction",
#        "Sectoral Analysis",
#        "Final Recommendation"
#    ]
#)
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Financial Overview & Ratio Analysis",
  #  "📈 Ratio Analysis",
    "📉 Stock Price Prediction",
    "🏭 Sector Analysis",
    "✅ Final Recommendation"
])





# --------------------------------------------------
# FINANCIAL OVERVIEW
# --------------------------------------------------

#if section == "Financial Overview":
with tab1:
    col1, col2, col3 = st.columns(3)
    df_income = load_income_expenditure(company_folder)
    #st.dataframe(df_income, width="stretch")

    df = df_income.copy()
    df.iloc[:, 1:] = df.iloc[:, 1:].apply(pd.to_numeric, errors="coerce")

    total_income = df[df.iloc[:, 0].str.lower() == "total income"].iloc[0, 1:]

    selected_rows = df[
        df.iloc[:, 0].str.contains(
            "cost|employee|finance|other|expense|profit",
            case=False,
            na=False
        )   
    ]

    numeric_data = selected_rows.iloc[:, 1:].apply(
        pd.to_numeric, errors="coerce"
    )
    df_income.iloc[:, 0] = (
    df_income.iloc[:, 0]
    .astype(str)
    .str.strip()
    .str.replace(r"\s+", " ", regex=True))

    
        
    with col1:
        st.subheader("📈 Financial Performance Trend")

        metric_col = df_income.columns[0]
        years = df_income.columns[1:]

        revenue = df_income[
            df_income[metric_col].str.contains("Total income", case=False, na=False)
        ].iloc[0, 1:] \
        .astype(str) \
        .str.replace(",", "", regex=True) \
        .astype(float)


        expenses = df_income[
            df_income[metric_col].str.contains("Total expense", case=False, na=False)
        ].iloc[0, 1:] \
        .astype(str) \
        .str.replace(",", "", regex=True) \
        .astype(float)


        pat = df_income[
            df_income[metric_col].str.contains("Profit after tax", case=False, na=False)
        ].iloc[0, 1:] \
        .astype(str) \
        .str.replace(",", "", regex=True) \
        .astype(float)



        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(years, revenue, marker="o", label="Revenue")
        ax.plot(years, expenses, marker="o", label="Expenses")
        ax.plot(years, pat, marker="o", label="Profit After Tax")

        ax.set_xlabel("Year")
        ax.set_ylabel("₹ Crores")
        ax.set_title("Revenue, Expenses & PAT Trend")
        ax.legend()
        ax.grid(True)

        st.pyplot(fig, use_container_width=True)

    with col2:
        common_size = selected_rows.copy()
        common_size.iloc[:, 1:] = numeric_data.div(
            total_income.values
        ) * 100

        st.subheader("📊 Common-Size Income Statement")
         #st.dataframe(common_size.round(2), width="stretch")

        #st.subheader("📊 Common-Size Income Statement")

        df_cs = df_income.copy()
        df_cs.iloc[:, 1:] = (
        df_cs.iloc[:, 1:]
        .astype(str)
        .apply(lambda x: x.str.replace(",", "", regex=True))
        .astype(float)
    )


        total_income = df_cs[df_cs.iloc[:, 0] == "Total income net of P&E"].iloc[0, 1:]

        components = [
            "Total expense net of P&E",
            "Compensation to employees",
            "Selling & distribution expenses",
            "Other income",
            "Profit after tax"
        ]

        selected = df_cs[df_cs.iloc[:, 0].isin(components)]

        common_size = selected.copy()
        common_size.iloc[:, 1:] = (selected.iloc[:, 1:].div(total_income)) * 100
        fig, ax = plt.subplots(figsize=(12, 6))
        years = common_size.columns[1:]
        x = range(len(years))
        bar_width = 0.15

        for i, (_, row) in enumerate(common_size.iterrows()):
            ax.bar(
                [p + i * bar_width for p in x],
                row.iloc[1:],
                width=bar_width,
                label=row.iloc[0]
            )

        ax.set_xticks([p + bar_width * 2 for p in x])
        ax.set_xticklabels(years)
        ax.set_ylabel("% of Total Income")
        ax.set_title("Common-Size Income Statement")
 #       ax.set_ylim(0, 100)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_facecolor("#FAFAFA")

        ax.legend()

        st.pyplot(fig, use_container_width=True)
    with col3:
        df_ratios = load_ratios(company_folder)
    #st.dataframe(df_ratios, width="stretch")
    
        st.subheader("📈 Key Financial Ratios Trend")

        years = df_ratios.columns[1:]

        ratios = {
            "Current Ratio(Times)": "Current Ratio",
            "Net Profit Margin(%)": "Net Profit Margin",
            "Operating Profit Margin(%)": "Operating Margin",
            "Return on Equity(%)": "ROE"
        }

        fig, ax = plt.subplots(figsize=(9, 5))

        for key, label in ratios.items():
            row = df_ratios[df_ratios.iloc[:, 0] == key]
            if not row.empty:
                ax.plot(years, row.iloc[0, 1:].astype(float), marker="o", label=label)

        ax.set_title("Financial Ratio Trend Analysis")
        ax.set_xlabel("Year")
        ax.set_ylabel("Ratio Value")
        ax.legend()
        ax.grid(True)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.set_facecolor("#FAFAFA")

        st.pyplot(fig, use_container_width=True)
        
# --------------------------------------------------
# RATIO ANALYSIS
# --------------------------------------------------

#elif st.tabs == "Ratio Analysis":
#with tab2:
 #   col1, col2 = st.columns(2)
    
   # with col2:
#        summary = []

 #       for key, label in ratios.items():
  #          row = df_ratios[df_ratios.iloc[:, 0] == key]
   #         if not row.empty:
    #            summary.append({
     #               "Ratio": label,
      #              "Latest Value": round(float(row.iloc[0, -1]), 2)
       #         })

        ##st.dataframe(pd.DataFrame(summary), width="stretch")
        #st.markdown("""
        ### 📘 Ratio Interpretation & Formula Guide

        #🔹 **Current Ratio**  
        ##📊 Measures short-term liquidity and solvency.

        #🔹 **Net Profit Margin (NPM)**  
        #🧮 Formula: *(Net Profit / Revenue) × 100*  
        #📊 Indicates profitability after all expenses.

        #🔹 **Operating Profit Margin (OPM)**  
        #🧮 Formula: *(Operating Profit / Revenue) × 100*  
        #📊 Shows operational efficiency.

        #🔹 **Return on Equity (ROE)**  
        #🧮 Formula: *(Net Profit / Shareholders’ Equity) × 100*  
        #📊 Reflects how effectively equity capital is used.
 #       """)
#
# --------------------------------------------------
# STOCK PRICE PREDICTION
# --------------------------------------------------

#elif st.tabs == "Stock Price Prediction":
with tab2:

    # --------------------------------------------------
    # LOAD PREDICTION DATA
    # --------------------------------------------------
    from models.stock_prediction import get_prediction_data
    prediction_data = get_prediction_data(company_folder=company_folder)

    dates = prediction_data["dates"]
    actual = prediction_data["actual_prices"]
    ridge_pred = prediction_data["ridge_predictions"]
    rf_pred = prediction_data["rf_predictions"]

    ridge_rmse = prediction_data["ridge_rmse"]
    rf_rmse = prediction_data["rf_rmse"]
    decision = prediction_data["decision"]

    # --------------------------------------------------
    # HORIZON SELECTOR
    # --------------------------------------------------
    horizon = st.radio(
        "Select Forecast Horizon",
        ["Day", "Week", "Month"],
        horizontal=True
    )



    # --------------------------------------------------
    # GRID LAYOUT
    # --------------------------------------------------
    col1, col2 = st.columns(2)
    # --------------------------------------------------
    # COLUMN 1 – ACTUAL VS PREDICTED
    # --------------------------------------------------
    with col1:
        st.subheader("📊 Actual vs Predicted Prices")

        fig, ax = plt.subplots(figsize=(9, 5))
        ax.plot(dates, actual, label="Actual", marker="o")

        if horizon == "Day":
            ax.plot(dates, ridge_pred, label="Ridge (Daily)", linestyle="--")
            ax.plot(dates, rf_pred, label="Random Forest (Daily)", linestyle="--")

        elif horizon == "Week":
            ax.plot(dates[-5:], ridge_pred[-5:], label="Ridge (Weekly)", linestyle="--")
            ax.plot(dates[-5:], rf_pred[-5:], label="Random Forest (Weekly)", linestyle="--")

        else:  # Month
            ax.plot(dates[-21:], ridge_pred[-21:], label="Ridge (Monthly)", linestyle="--")
            ax.plot(dates[-21:], rf_pred[-21:], label="Random Forest (Monthly)", linestyle="--")

        ax.set_ylabel("Price (₹)")
        ax.set_title("Stock Price Prediction")
        ax.legend()
        ax.grid(True)

        st.pyplot(fig, use_container_width=True)
        st.subheader("🔥 Model Error Heatmap")

        heatmap_data = pd.DataFrame(
            {
                "Ridge Regression": [ridge_rmse],
                "Random Forest": [rf_rmse]
            },
            index=["RMSE"]
        )

        fig, ax = plt.subplots(figsize=(5, 2))
        sns.heatmap(
            heatmap_data,
            annot=True,
            cmap="Reds",
            fmt=".2f",
            linewidths=0.5,
            cbar=True,
            ax=ax
        )

        ax.set_title("Lower Error = Better Model")
        st.pyplot(fig, use_container_width=True)
    with col2:
        import plotly.graph_objects as go

        st.subheader("🕯️ OHLC Candlestick Chart")

        # Load full stock data for candlestick
        stock_df = pd.read_csv(
            os.path.join(BASE_DIR, "..", "data", company_folder, f"{company_folder}_stock.csv")
        )

        stock_df.columns = stock_df.columns.str.strip()
        stock_df["Date"] = pd.to_datetime(stock_df["Date"], errors="coerce")

        # Clean numeric columns
        for col in ["Open", "High", "Low", "Close", "Price"]:
            if col in stock_df.columns:
                stock_df[col] = pd.to_numeric(stock_df[col], errors="coerce")

        stock_df = stock_df.dropna()

        # Use Close if Price not available
        if "Close" not in stock_df.columns and "Price" in stock_df.columns:
            stock_df["Close"] = stock_df["Price"]

        # Candlestick chart
        fig = go.Figure(
            data=[
                go.Candlestick(
                    x=stock_df["Date"],
                    open=stock_df["Open"],
                    high=stock_df["High"],
                    low=stock_df["Low"],
                    close=stock_df["Close"],
                    name="Actual OHLC"
                )
            ]
        )

        # Overlay predicted close (next day)
        fig.add_hline(
            y=prediction_data["day_prediction"],
            line_dash="dash",
            line_color="green",
            annotation_text="Predicted Close (Next Day)",
            annotation_position="top right"
        )

        fig.update_layout(
            title="Candlestick Chart with Predicted Close",
            xaxis_title="Date",
            yaxis_title="Price (₹)",
            height=500,
            template="plotly_white"
        )

        st.plotly_chart(fig, use_container_width=True)
            # --------------------------------------------------
        # COLUMN 3 – ERROR METRICS TABLE
        # --------------------------------------------------
        st.subheader("📉 Error Metrics")

        error_df = pd.DataFrame({
            "Model": ["Ridge Regression", "Random Forest"],
            "RMSE": [ridge_rmse, rf_rmse],
            "MAE": [prediction_data["ridge_mae"], prediction_data["rf_mae"]],
            "MAPE (%)": [prediction_data["ridge_mape"], prediction_data["rf_mape"]]
        })

        st.dataframe(error_df.round(2), use_container_width=True)

    # --------------------------------------------------
    # COLUMN 2 – ERROR HEATMAP
    # --------------------------------------------------
      


    col1, col2, col3 = st.columns(3)
    with col1:
        # --------------------------------------------------
        # PREDICTION ACCURACY CONFIDENCE
        # --------------------------------------------------
        st.subheader("🎯 Prediction Accuracy Confidence")

        best_mape = (
            prediction_data["rf_mape"]
            if prediction_data["best_model"] == "Random Forest"
            else prediction_data["ridge_mape"]
        )

        if best_mape <= 2:
            st.success(f"🟢 Excellent Accuracy (MAPE = {best_mape:.2f}%)")
        elif best_mape <= 5:
            st.warning(f"🟡 Acceptable Accuracy (MAPE = {best_mape:.2f}%)")
        else:
            st.error(f"🔴 Low Accuracy (MAPE = {best_mape:.2f}%)")

    with col2:
        # --------------------------------------------------
        # DAY / WEEK / MONTH NUMERIC FORECAST
        # --------------------------------------------------
        st.subheader("⏳ Time-based Price Forecast")

        f1, f2, f3 = st.columns(3)

        f1.metric("📅 Next Day", f"₹ {prediction_data['day_prediction']:.2f}")
        f2.metric("📆 Next Week", f"₹ {prediction_data['week_prediction']:.2f}")
        f3.metric("🗓 Next Month", f"₹ {prediction_data['month_prediction']:.2f}")
    with col3:
        # --------------------------------------------------
        # FINAL INVESTMENT SIGNAL
        # --------------------------------------------------
        st.subheader("📌 Investment Signal")

        if decision == "BUY":
            st.success("🟢 BUY — Strong upward momentum expected")
        elif decision == "SELL":
            st.error("🔴 SELL — Downside risk detected")
        else:
            st.warning("🟡 HOLD — Price likely to consolidate")

        # ---------------- FINAL DEBUG (CONFIRM EXECUTION) ---
    st.subheader("📅 Date-wise Prediction Analysis")

    # Convert dates to string for dropdown
    date_str = dates.dt.strftime("%Y-%m-%d")

    selected_date = st.selectbox(
        "Select a Date (Test Period)",
        date_str
    )

    # Get index of selected date
    idx = list(date_str).index(selected_date)
        # Choose prediction based on best model
    if prediction_data["best_model"] == "Random Forest":
        predicted_price = rf_pred[idx]
    else:
        predicted_price = ridge_pred[idx]

    actual_price = actual.iloc[idx]
    error_pct = abs(actual_price - predicted_price) / actual_price * 100
    if predicted_price > actual_price * 1.02:
        signal = "BUY"
    elif predicted_price < actual_price * 0.98:
        signal = "SELL"
    else:
        signal = "HOLD"
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("📌 Actual Price", f"₹ {actual_price:,.2f}")
    c2.metric("🤖 Predicted Price", f"₹ {predicted_price:,.2f}")
    c3.metric("📉 Error (%)", f"{error_pct:.2f}%")

    if signal == "BUY":
        c4.success("🟢 BUY")
    elif signal == "SELL":
        c4.error("🔴 SELL")
    else:
        c4.warning("🟡 HOLD")




# --------------------------------------------------
# SECTORAL ANALYSIS
# --------------------------------------------------


#elif st.tabs == "Sectoral Analysis":
with tab3:
        
    col1, col2 = st.columns(2)    
    with col1:
        st.subheader("🇮🇳 Entertainment Sector & Indian Economy")

        st.markdown("""
        The **Indian Entertainment & Media (E&M) sector** is closely linked to India’s
        macroeconomic growth, digital infrastructure expansion, and rising disposable income.

        **Economic Linkages**
        - Growth in GDP and urban consumption directly boosts advertising and media spending  
        - Affordable mobile data and smartphone penetration drive OTT and digital content consumption  
        - Rising middle-class income supports subscription-based entertainment models  
        - Government focus on Digital India enables wider content distribution

        As the economy expands, discretionary spending on entertainment increases,
        making the sector **cyclically aligned but structurally growing**.
        """)

        colA, colB, colC = st.columns(3)

        with colA:
            st.subheader("📈 Key Trends")
            st.markdown("""
            - Shift from traditional TV to OTT platforms  
            - Growth of regional and vernacular content  
            - Increasing mobile gaming and esports adoption  
            - Data-driven and targeted digital advertising  
            """)

        with colB:
            st.subheader("🚀 Growth Drivers")
            st.markdown("""
            - Low-cost mobile data and high smartphone penetration  
            - Expansion into Tier-2 and Tier-3 cities  
            - Rising digital ad spend by brands  
            - Subscription + ad-based hybrid revenue models  
            """)

        with colC:
            st.subheader("⚠️ Key Risks")
            st.markdown("""
            - High content production and acquisition costs  
            - Volatility in advertising revenues during slowdowns  
            - Intense competition among OTT platforms  
            - Regulatory and content censorship risks  
            """)


        
    with col2:
        st.subheader("📈 Company-wise Revenue Comparison")

        sector_revenue = []

        for company_name, folder in COMPANIES.items():
            try:
                path = os.path.join(BASE_DIR, "..", "data", folder, "income_expenditure.csv")
                df = pd.read_csv(path)

                # Clean column names
                df.columns = df.columns.str.strip()

                # Clean first column (metric names)
                df.iloc[:, 0] = (
                    df.iloc[:, 0]
                    .astype(str)
                    .str.strip()
                    .str.lower()
                )

                # Detect revenue row (universal for Prowess)
                revenue_row = df[
                    df.iloc[:, 0].str.contains(
                        "total income|revenue|income from operations",
                        case=False,
                        na=False
                    )
                ]

                if revenue_row.empty:
                    raise ValueError("Revenue row not found")

                # ✅ CORRECT way to extract latest value
                raw_value = revenue_row.iloc[0, -1]

                revenue = float(
                    str(raw_value)
                    .replace(",", "")
                    .strip()
                )

                sector_revenue.append({
                    "Company": company_name,
                    "Revenue": revenue
                })

            except Exception as e:
                st.warning(f"⚠️ {company_name} skipped: {e}")

        # ----------- BAR CHART -----------
        if sector_revenue:
            df_sector = pd.DataFrame(sector_revenue)

            fig, ax = plt.subplots(figsize=(11, 5))

            ax.bar(
                df_sector["Company"],
                df_sector["Revenue"],
                color="#2AA198"
            )

            ax.set_ylabel("Revenue (₹ Crores)")
            ax.set_title("Revenue Comparison – Entertainment Sector")

            plt.xticks(rotation=30)
            ax.grid(axis="y", linestyle="--", alpha=0.6)

            st.pyplot(fig)
        st.subheader("🏢 Comparative Positioning of Entertainment Companies")

        comparison_df = pd.DataFrame({
            "Company": list(COMPANIES.keys()),
            "Market Position": [
                "Mid-cap, digital gaming focused",
                "Small-cap, traditional broadcasting",
                "Large-cap, regional TV dominance",
                "Large-cap, diversified media & OTT",
                "Small-cap, content production focused",
                "Mid-cap, music & IP monetization"
            ],
            "Risk Profile": [
                "Medium",
                "High",
                "Low",
                "Medium",
                "High",
                "Medium"
            ],
            "Growth Orientation": [
                "High growth",
                "Low growth",
                "Stable",
                "Moderate growth",
                "High risk-high reward",
                "Steady growth"
            ]
        })

        st.dataframe(comparison_df, use_container_width=True)


# --------------------------------------------------
# FINAL RECOMMENDATION
# --------------------------------------------------

#elif st.tabs == "Final Recommendation":
with tab4:
    col1, col2 = st.columns(2)    

    # ==================================================
    # FINAL RECOMMENDATION (CSV-BASED | EXAM SAFE)
    # ==================================================

    # Load prediction data
    prediction_data = get_prediction_data(company_folder=company_folder)

    # --------------------------------------------------
    # LOAD PRICE DATA FROM CSV (SINGLE SOURCE OF TRUTH)
    # --------------------------------------------------
    price_path = os.path.join(
        BASE_DIR, "..", "data", company_folder, f"{company_folder}_stock.csv"
    )

    df_price = pd.read_csv(price_path)
    df_price.columns = df_price.columns.str.strip()

    # Ensure Date exists and is datetime
    df_price["Date"] = pd.to_datetime(df_price["Date"], errors="coerce")

    # Prefer Close over Price ALWAYS
    if "Close" in df_price.columns:
        df_price["Close"] = pd.to_numeric(df_price["Close"], errors="coerce")
        price_series = df_price[["Date", "Close"]]
    elif "Price" in df_price.columns:
        df_price["Price"] = pd.to_numeric(df_price["Price"], errors="coerce")
        price_series = df_price[["Date", "Price"]].rename(columns={"Price": "Close"})
    else:
        st.error("No valid price column found in CSV")
        st.stop()

    # Drop junk and SORT BY DATE
    price_series = price_series.dropna().sort_values("Date")

    # ✅ TRUE last trading close

    latest_close = float(price_series["Close"].iloc[-1])
    prices = price_series["Close"]


   # st.write("DEBUG → Final CSV latest close:", latest_close)

    # --------------------------------------------------
    # TABLE 5: SHORT TERM PERFORMANCE (MANDATORY)
    # --------------------------------------------------
     
    with col1:
        day_ago = prices.iloc[-2] if len(prices) >= 2 else None
        week_ago = prices.iloc[-6] if len(prices) >= 6 else None
        month_ago = prices.iloc[-22] if len(prices) >= 22 else None

        def pct_change(old, new):
            if old is None:
                return "N/A"
            return round(((new - old) / old) * 100, 2)

        day_pct = pct_change(day_ago, latest_close)
        week_pct = pct_change(week_ago, latest_close)
        month_pct = pct_change(month_ago, latest_close)

        if isinstance(month_pct, float) and month_pct > 0:
            trend = "Uptrend"
        elif isinstance(month_pct, float) and month_pct < 0:
            trend = "Downtrend"
        else:
            trend = "Sideways"

        st.subheader("📋: Short Term Performance")

        table5 = pd.DataFrame([{
            "Company": selected_company,
            "1 Day %": day_pct,
            "1 Week %": week_pct,
            "1 Month %": month_pct,
            "Trend": trend
        }])

        st.dataframe(table5, use_container_width=True)


        # --------------------------------------------------
        # FINAL BUY / SELL / HOLD LOGIC (MANDATORY)
        # --------------------------------------------------
        predicted_price = prediction_data["day_prediction"]

        expected_return = ((predicted_price - latest_close) / latest_close) * 100

        if expected_return > 2:
            final_signal = "BUY"
        elif expected_return < -2:
            final_signal = "SELL"
        else:
            final_signal = "HOLD"

        st.subheader("📌 Final Investment Recommendation")

        c1, c2, c3 = st.columns(3)

        c1.metric("Latest Close", f"₹ {latest_close:,.2f}")
        c2.metric("Predicted Price", f"₹ {predicted_price:,.2f}")
        c3.metric("Expected Return %", f"{expected_return:.2f}%")

        if final_signal == "BUY":
            st.success("🟢 BUY – Expected return greater than +2%")
        elif final_signal == "SELL":
            st.error("🔴 SELL – Expected return lower than −2%")
        else:
            st.warning("🟡 HOLD – Expected return within ±2% range")

        # --------------------------------------------------
        # TABLE 6: FINAL RECOMMENDATION SUMMARY (MANDATORY)
        # --------------------------------------------------
        st.subheader("📋 Table 6: Final Recommendation Summary")

        table6 = pd.DataFrame([{
            "Company": selected_company,
            "Latest Close": round(latest_close, 2),
            "Predicted Price": round(predicted_price, 2),
            "Expected Return %": round(expected_return, 2),
            "Signal": final_signal,
            "Model Used": prediction_data["best_model"]
        }])

        st.dataframe(table6, use_container_width=True)

    # --------------------------------------------------
    # EXPLANATION (BFM / VIVA SAFE)
    # --------------------------------------------------
    with col2:
        st.info("""
        **Models Used**
        • Ridge Regression (baseline linear model)  
        • Random Forest (non-linear ensemble model)

        **Decision Logic**
        • BUY if Expected Return > +2%  
        • SELL if Expected Return < −2%  
        • HOLD if Expected Return within ±2%

        **Price Handling**
        • NSE historical closing price used as base  
        • Ensures consistency across dashboard and report  
        • Avoids live market noise and holiday issues  
        """)

        st.subheader("📌 Model Assumptions")
        st.markdown("""
        - Historical prices capture short-term market patterns  
        - No major external shocks assumed during prediction period  
        - Forecasts based only on technical price features  
        - Market conditions assumed stable in short term  
        - Data sourced from NSE historical stock prices  
        """)
