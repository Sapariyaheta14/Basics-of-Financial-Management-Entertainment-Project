import requests
from datetime import datetime
from bs4 import BeautifulSoup
from datetime import datetime
import pytz

def fetch_live_stock_price(symbol):
    url = f"https://query1.finance.yahoo.com/v7/finance/quote?symbols={symbol}"
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, headers=headers, timeout=5)
        data = response.json()

        if not data["quoteResponse"]["result"]:
            return None

        q = data["quoteResponse"]["result"][0]

        ist = pytz.timezone("Asia/Kolkata")

        trade_ts = q.get("regularMarketTime")
        trade_date = (
            datetime.fromtimestamp(trade_ts, ist).strftime("%Y-%m-%d")
            if trade_ts else "Last Trading Day"
        )

        from datetime import datetime

        return {
            "open": q.get("regularMarketOpen"),
            "high": q.get("dayHigh"),
            "low": q.get("dayLow"),
            "close": q.get("regularMarketPrice"),
            "timestamp": q.get("regularMarketTime")
        }



    except Exception:
        return None



# --------------------------------------------------
# COMPANY VALUATION (Screener.in – scraping)
# --------------------------------------------------
def fetch_company_valuation(screener_code):
    url = f"https://www.screener.in/company/{screener_code}/"
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "html.parser")

        eps = None
        pe = None

        for row in soup.find_all("tr"):
            cols = row.find_all("td")
            if len(cols) < 2:
                continue

            label = cols[0].get_text(strip=True).lower()
            value = cols[1].get_text(strip=True)

            if "eps" in label and eps is None:
                eps = value

            if "p/e" in label or "stock p/e" in label:
                pe = value

        return {
            "eps": eps if eps else "N/A",
            "pe_ratio": pe if pe else "N/A"
        }

    except Exception:
        return {
            "eps": "N/A",
            "pe_ratio": "N/A"
        }
