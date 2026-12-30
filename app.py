import streamlit as st
import yfinance as yf
import requests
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
    dividend = (info.get("dividendYield") or 0) * 100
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
    return score, price, reasons, yearly, pe, roe, dividend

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

if "trades" not in st.session_state:
    st.session_state["trades"] = []

def create_trade(category, name, side, entry, sl, target1, target2, expiry, execute=True, check_symbol=None):
    generated = now_ist()
    trade_id = category + name + side + generated.strftime("%Y-%m-%d")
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
        "execution": "
