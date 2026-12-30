import streamlit as st
import yfinance as yf
import requests
import math
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.title("Share Market Agent")

def now_ist():
    return datetime.now(ZoneInfo("Asia/Kolkata"))

def get_rsi(data):
    change = data["Close"].diff()
    gain = change.where(change > 0, 0).tail(14).mean()
    loss = (-change.where(change < 0, 0)).tail(14).mean()
    if loss == 0:
        return 100
    return 100 - (100 / (1 + gain / loss))

def get_atr(d):
    hl = d["High"] - d["Low"]
    hc = (d["High"] - d["Close"].shift()).abs()
    lc = (d["Low"] - d["Close"].shift()).abs()
    return hl.combine(hc, max).combine(lc, max).tail(14).mean()

def trend_score(d):
    if len(d) < 10:
        return 0
    price = d["Close"].iloc[-1]
    ema = d["Close"].ewm(span=min(20, len(d))).mean().iloc[-1]
    previous = d["Close"].iloc[-5]
    score = 0
    score += 1 if price > ema else -1
    score += 1 if price > previous else -1
    return score

def get_change(symbol):
    d = yf.Ticker(symbol).history(period="5d")
    if len(d) < 2:
        return None, None
    return d["Close"].iloc[-1], (d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1) * 100

def news_score(symbol):
    positive = ["rise", "gain", "growth", "profit", "record", "high", "surge", "rally", "buy", "positive"]
    negative = ["fall", "drop", "loss", "decline", "low", "crash", "sell", "negative", "weak", "cut"]
    score = 0
    headlines = []
    try:
        for item in yf.Ticker(symbol).news[:5]:
            title = item.get("content", {}).get("title", "") or item.get("title", "")
            if not title:
                continue
            headlines.append(title)
            text = title.lower()
            for word in positive:
                if word in text:
                    score += 1
            for word in negative:
                if word in text:
                    score -= 1
    except Exception:
        pass
    return score, headlines[:3]

def long_term_score(stock, data):
    price = data["Close"].iloc[-1]
    avg200 = data["Close"].tail(200).mean()
    yearly = (price / data["Close"].iloc[-250] - 1) * 100 if len(data) >= 250 else 0
    info = stock.info
    pe = info.get("trailingPE") or 999
    roe = (info.get("returnOnEquity") or 0) * 100
    debt = info.get("debtToEquity") or 999
    revenue = (info.get("revenueGrowth") or 0) * 100
    earnings = (info.get("earningsGrowth") or 0) * 100
    market_cap = (info.get("marketCap") or 0) / 10000000
    score = 0
    reasons = []
    if price > avg200:
        score += 2
        reasons.append("Above 200-day average, long-term trend is positive")
    if yearly > 10:
        score += 1
        reasons.append("Up " + str(round(yearly, 1)) + "% in one year")
    if roe > 15:
        score += 2
        reasons.append("Strong profitability, ROE " + str(round(roe, 1)))
    if debt < 50:
        score += 1
        reasons.append("Low debt")
    if revenue > 10:
        score += 1
        reasons.append("Revenue growing at " + str(round(revenue, 1)) + "%")
    if earnings > 10:
        score += 1
        reasons.append("Earnings growing at " + str(round(earnings, 1)) + "%")
    if pe < 30:
        score += 1
        reasons.append("Reasonable valuation, PE " + str(round(pe, 1)))
    if market_cap > 50000:
        score += 1
        reasons.append("Large and stable company")
    return score, price, reasons, yearly, pe, roe

def nse_session():
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9"}
    session = requests.Session()
    session.get("https://www.nseindia.com", headers=headers, timeout=10)
    return session, headers

def option_chain(symbol):
    session, headers = nse_session()
    url = "https://www.nseindia.com/api/option-chain-indices?symbol=" + symbol
    return session.get(url, headers=headers, timeout=10).json()["records"]

def fii_dii():
    session, headers = nse_session()
    url = "https://www.nseindia.com/api/fiidiiTradeReact"
    data = session.get(url, headers=headers, timeout=10).json()
    fii = 0
    dii = 0
    for row in data:
        net = float(str(row["netValue"]).replace(",", ""))
        if "FII" in row["category"]:
            fii = net
        if "DII" in row["category"]:
            dii = net
    return fii, dii

def next_expiry(weekday):
    today = now_ist().date()
    days_ahead = (weekday - today.weekday()) % 7
    expiry_date = today + timedelta(days=days_ahead)
    return expiry_date.strftime("%d-%b-%Y")

def option_premium(spot, strike, expiry_text, option_type):
    try:
        expiry_date = datetime.strptime(str(expiry_text)[:11], "%d-%b-%Y").date()
    except Exception:
        try:
            expiry_date = datetime.strptime(str(expiry_text)[:11], "%d-%b-%y").date()
        except Exception:
            expiry_date = now_ist().date() + timedelta(days=1)
    days_left = max((expiry_date - now_ist().date()).days, 0)
    time_left = max(days_left, 0.5) / 365
    vix_price, vix_change = get_change("^INDIAVIX")
    volatility = (vix_price or 13) / 100
    rate = 0.065
    d1 = (math.log(spot / strike) + (rate + volatility * volatility / 2) * time_left) / (volatility * math.sqrt(time_left))
    d2 = d1 - volatility * math.sqrt(time_left)
    def normal_cdf(x):
        return 0.5 * (1 + math.erf(x / math.sqrt(2)))
    if option_type == "CE":
        premium = spot * normal_cdf(d1) - strike * math.exp(-rate * time_left) * normal_cdf(d2)
    else:
        premium = strike * math.exp(-rate * time_left) * normal_cdf(-d2) - spot * normal_cdf(-d1)
    return round(max(premium, 1), 2)

EXPIRY_DAY = {
    "NIFTY": 1,
    "SENSEX": 3,
    "BANKNIFTY": 1,
    "MIDCAP NIFTY": 0,
    "FINNIFTY": 1,
}

if "trades" not in st.session_state:
    st.session_state["trades"] = []

def create_trade(category, name, side, entry, sl, target1, target2, expiry, execute=True, check_symbol=None):
    generated = now_ist()
    trade_id = category + name + side + generated.strftime("%Y-%m-%d")
    trade = None
    for old_trade in st.session_state["trades"]:
        if old_trade["id"] == trade_id:
            trade = old_trade
            break
    if trade is None:
        trade = {
            "id": trade_id,
            "category": category,
            "name": name,
            "side": side,
            "entry": round(float(entry), 2),
            "sl": round(float(sl), 2),
            "target1": round(float(target1), 2),
            "target2": round(float(target2), 2),
            "generated_at": generated.strftime("%d-%m-%Y %I:%M %p"),
            "expiry": str(expiry),
            "execution": "EXECUTE" if execute else "WAIT - DO NOT EXECUTE YET",
            "status": "OPEN",
            "check_symbol": check_symbol,
        }
        st.session_state["trades"].append(trade)
    st.write("Generated At:", trade["generated_at"])
    st.write("Execution:", trade["execution"])
    st.write("Expiry:", trade["expiry"])
    st.write("Entry:", trade["entry"], "| Stop Loss:", trade["sl"], "| Target 1:", trade["target1"], "| Target 2:", trade["target2"])
    return trade

def check_status(trade):
    if trade["status"] in ["TARGET ACHIEVED", "STOP LOSS HIT"]:
        return trade["status"]
    if not trade["check_symbol"]:
        return trade["status"]
    try:
        data = yf.Ticker(trade["check_symbol"]).history(period="5d", interval="15m")
        if data.empty:
            return trade["status"]
        high = data["High"].max()
        low = data["Low"].min()
        price = data["Close"].iloc[-1]
        if trade["side"] == "BUY":
            if high >= trade["target1"]:
                trade["status"] = "TARGET ACHIEVED"
            elif low <= trade["sl"]:
                trade["status"] = "STOP LOSS HIT"
        else:
            if low <= trade["target1"]:
                trade["status"] = "TARGET ACHIEVED"
            elif high >= trade["sl"]:
                trade["status"] = "STOP LOSS HIT"
        trade["current_price"] = round(float(price), 2)
    except Exception:
        pass
    return trade["status"]

def show_conclusion(index_name, trend, support1, resistance1, max_support, max_resistance):
    st.subheader(index_name + " - Conclusion")
    if trend == "POSITIVE":
        st.success(index_name + " is POSITIVE for today. The bias is to buy.")
        st.write("Buy on dips and book profit near " + str(round(resistance1, 2)) + ".")
        st.write("Below " + str(round(support1, 2)) + ", this view is invalidated. Exit the position.")
    elif trend == "NEGATIVE":
        st.error(index_name + " is NEGATIVE for today. This is not a day to buy.")
        st.write("Sell on rallies and book profit near " + str(round(support1, 2)) + ".")
        st.write("Only a close above " + str(round(resistance1, 2)) + " will change this view.")
        st.write("For options, the bias is towards PUT. Avoid CALL positions.")
    else:
        st.info(index_name + " is expected to remain range-bound today. Avoid aggressive trades.")
        st.write("Buy near support at " + str(round(max_support, 2)) + " and sell near resistance at " + str(round(max_resistance, 2)) + ".")
        st.write("Trading in the middle of the range will only erode capital. Wait for the extremes.")

INDICES = [
    ("NIFTY", "^NSEI", "NIFTY", 50, ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "ITC", "LT", "SBIN", "BHARTIARTL", "AXISBANK"]),
    ("SENSEX", "^BSESN", None, 100, ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "ITC", "LT", "SBIN", "BHARTIARTL", "AXISBANK"]),
    ("BANKNIFTY", "^NSEBANK", "BANKNIFTY", 100, ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "IDFCFIRSTB"]),
    ("MIDCAP NIFTY", "^NSEMDCP50", "MIDCPNIFTY", 25, ["PERSISTENT", "COFORGE", "MPHASIS", "AUROPHARMA", "LUPIN", "MUTHOOTFIN", "PIIND", "VOLTAS", "C
