import pandas as pd
import numpy as np
import os

from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error

from streamlit_autorefresh import st_autorefresh

# 🔁 Auto refresh every 5 minutes (300000 ms)
st_autorefresh(
    interval=300000,  # 5 minutes
    key="live_stock_refresh"
)

# --------------------------------------------------
# LOAD STOCK DATA
# --------------------------------------------------
def load_stock_data(company_folder="pvr"):
    MODELS_DIR = os.path.dirname(os.path.abspath(__file__))
    DASHBOARD_DIR = os.path.dirname(MODELS_DIR)
    PROJECT_ROOT = os.path.dirname(DASHBOARD_DIR)

    DATA_DIR = os.path.join(PROJECT_ROOT, "data", company_folder)
    STOCK_FILE = os.path.join(DATA_DIR, f"{company_folder}_stock.csv")

    if not os.path.exists(STOCK_FILE):
        raise FileNotFoundError(f"Stock file not found at: {STOCK_FILE}")

    df = pd.read_csv(STOCK_FILE)
    df.columns = df.columns.str.strip()

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    if "Price" in df.columns:
        df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    elif "Close" in df.columns:
        df["Price"] = pd.to_numeric(df["Close"], errors="coerce")
    else:
        raise ValueError("No Price / Close column found")

    df = df.sort_values("Date").dropna()
    return df


# --------------------------------------------------
# MAIN PREDICTION FUNCTION
# --------------------------------------------------
def get_prediction_data(company_folder="pvr"):
    df = load_stock_data(company_folder)

    # ---------------- FEATURE ENGINEERING ----------------
    df["Log_Price"] = np.log(df["Price"])

    df["Lag_1"] = df["Log_Price"].shift(1)
    df["Lag_5"] = df["Log_Price"].shift(5)
    df["MA_5"] = df["Log_Price"].rolling(5).mean()
    df["MA_10"] = df["Log_Price"].rolling(10).mean()

    df = df.dropna()

    X = df[["Lag_1", "Lag_5", "MA_5", "MA_10"]]
    y = df["Log_Price"]

    # ---------------- TIME-BASED SPLIT ----------------
    split_idx = int(len(df) * 0.8)

    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    dates_test = df["Date"].iloc[split_idx:]
    actual_test_price = np.exp(y_test)

    # ---------------- RIDGE REGRESSION ----------------
    ridge = Ridge(alpha=1.0)
    ridge.fit(X_train, y_train)
    ridge_pred_log = ridge.predict(X_test)
    ridge_pred_price = np.exp(ridge_pred_log)

    ridge_rmse = np.sqrt(mean_squared_error(actual_test_price, ridge_pred_price))
    ridge_mae = mean_absolute_error(actual_test_price, ridge_pred_price)
    ridge_mape = np.mean(
        np.abs((actual_test_price - ridge_pred_price) / actual_test_price)
    ) * 100

    # ---------------- RANDOM FOREST (OPTIMIZED) ----------------
    rf = RandomForestRegressor(
        n_estimators=300,
        max_depth=8,
        min_samples_leaf=5,
        random_state=42
    )
    rf.fit(X_train, y_train)
    rf_pred_log = rf.predict(X_test)
    rf_pred_price = np.exp(rf_pred_log)

    rf_rmse = np.sqrt(mean_squared_error(actual_test_price, rf_pred_price))
    rf_mae = mean_absolute_error(actual_test_price, rf_pred_price)
    rf_mape = np.mean(
        np.abs((actual_test_price - rf_pred_price) / actual_test_price)
    ) * 100

    # ---------------- MODEL SELECTION ----------------
    if rf_rmse < ridge_rmse:
        best_model = "Random Forest"
        final_log_pred = rf_pred_log[-1]
    else:
        best_model = "Ridge Regression"
        final_log_pred = ridge_pred_log[-1]

    predicted_price = np.exp(final_log_pred)
    current_price = df["Price"].iloc[-1]

    # ---------------- INVESTMENT DECISION ----------------
    if predicted_price > current_price * 1.02:
        decision = "BUY"
    elif predicted_price < current_price * 0.98:
        decision = "SELL"
    else:
        decision = "HOLD"

    # ---------------- TIME-BASED FORECAST ----------------
    day_prediction = predicted_price

    week_prediction = np.exp(
        np.mean(rf_pred_log[-5:]) if best_model == "Random Forest"
        else np.mean(ridge_pred_log[-5:])
    )

    month_prediction = np.exp(
        np.mean(rf_pred_log[-21:]) if best_model == "Random Forest"
        else np.mean(ridge_pred_log[-21:])
    )

    # ---------------- OHLC ----------------
    ohlc_prediction = {
        "Open": day_prediction * 0.995,
        "High": day_prediction * 1.02,
        "Low": day_prediction * 0.98,
        "Close": day_prediction
    }

    return {
        "dates": dates_test,
        "actual_prices": actual_test_price,

        "ridge_predictions": ridge_pred_price,
        "rf_predictions": rf_pred_price,

        "ridge_rmse": ridge_rmse,
        "rf_rmse": rf_rmse,

        "ridge_mae": ridge_mae,
        "rf_mae": rf_mae,

        "ridge_mape": ridge_mape,
        "rf_mape": rf_mape,

        "best_model": best_model,
        "decision": decision,

        "day_prediction": day_prediction,
        "week_prediction": week_prediction,
        "month_prediction": month_prediction,

        "ohlc_prediction": ohlc_prediction
    }
