import streamlit as st
import yfinance as yf
import requests
import math
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.title("Share Market Agent")
refresh = '<meta http-equiv="refresh" content="60">'
st.markdown(refresh, unsafe_allow_html=True)
st.write("Auto refresh: har 1 minute")

def now_ist():
    zone = ZoneInfo("Asia/Kolkata")
    return datetime.now(zone)

def get_rsi(data):
    change = data["Close"].diff()
    up = change.where(change > 0, 0)
    down = -change.where(change < 0, 0)
    gain = up.tail(14).mean()
    loss = down.tail(14).mean()
    if loss == 0:
        return 100
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def get_atr(d):
    hl = d["High"] - d["Low"]
    hc = (d["High"] - d["Close"].shift()).abs()
    lc = (d["Low"] - d["Close"].shift()).abs()
    tr = hl.combine(hc, max)
    tr = tr.combine(lc, max)
    return tr.tail(14).mean()

def trend_score(d):
    if len(d) < 10:
        return 0
    price = d["Close"].iloc[-1]
    span = min(20, len(d))
    ema = d["Close"].ewm(span=span).mean()
    ema = ema.iloc[-1]
    previous = d["Close"].iloc[-5]
    score = 0
    if price > ema:
        score += 1
    else:
        score -= 1
    if price > previous:
        score += 1
    else:
        score -= 1
    return score

def get_change(symbol):
    d = yf.Ticker(symbol).history(period="5d")
    if len(d) < 2:
        return None, None
    price = d["Close"].iloc[-1]
    old = d["Close"].iloc[-2]
    change = (price / old - 1) * 100
    return price, change

def news_score(symbol):
    positive = ["rise", "gain", "growth"]
    positive += ["profit", "record", "surge"]
    positive += ["rally", "buy", "positive"]
    negative = ["fall", "drop", "loss"]
    negative += ["decline", "crash", "sell"]
    negative += ["negative", "weak", "cut"]
    score = 0
    try:
        items = yf.Ticker(symbol).news[:5]
        for item in items:
            content = item.get("content", {})
            title = content.get("title", "")
            if not title:
                title = item.get("title", "")
            text = title.lower()
            for word in positive:
                if word in text:
                    score += 1
            for word in negative:
                if word in text:
                    score -= 1
    except Exception:
        pass
    return score

def long_term_score(stock, data):
    price = data["Close"].iloc[-1]
    avg200 = data["Close"].tail(200).mean()
    yearly = 0
    if len(data) >= 250:
        old = data["Close"].iloc[-250]
        yearly = (price / old - 1) * 100
    info = stock.info
    pe = info.get("trailingPE") or 999
    roe = info.get("returnOnEquity") or 0
    roe = roe * 100
    debt = info.get("debtToEquity") or 999
    revenue = info.get("revenueGrowth") or 0
    revenue = revenue * 100
    earnings = info.get("earningsGrowth") or 0
    earnings = earnings * 100
    cap = info.get("marketCap") or 0
    market_cap = cap / 10000000
    score = 0
    reasons = []
    if price > avg200:
        score += 2
        reasons.append("Above 200-day average")
    if yearly > 10:
        score += 1
        reasons.append("Up in one year")
    if roe > 15:
        score += 2
        reasons.append("Strong ROE")
    if debt < 50:
        score += 1
        reasons.append("Low debt")
    if revenue > 10:
        score += 1
        reasons.append("Revenue growing")
    if earnings > 10:
        score += 1
        reasons.append("Earnings growing")
    if pe < 30:
        score += 1
        reasons.append("Reasonable PE")
    if market_cap > 50000:
        score += 1
        reasons.append("Large company")
    result = (score, price, reasons)
    result += (yearly, pe, roe)
    return result

def nse_session():
    headers = {}
    headers["User-Agent"] = "Mozilla/5.0"
    headers["Accept-Language"] = "en-US"
    session = requests.Session()
    url = "https://www.nseindia.com"
    session.get(url, headers=headers, timeout=10)
    return session, headers

def option_chain(symbol):
    session, headers = nse_session()
    url = "https://www.nseindia.com/api/"
    url += "option-chain-indices?symbol="
    url += symbol
    reply = session.get(url, headers=headers)
    return reply.json()["records"]

def fii_dii():
    session, headers = nse_session()
    url = "https://www.nseindia.com/api/"
    url += "fiidiiTradeReact"
    reply = session.get(url, headers=headers)
    data = reply.json()
    fii = 0
    dii = 0
    for row in data:
        value = str(row["netValue"])
        value = value.replace(",", "")
        net = float(value)
        if "FII" in row["category"]:
            fii = net
        if "DII" in row["category"]:
            dii = net
    return fii, dii

def next_expiry(weekday):
    today = now_ist().date()
    ahead = (weekday - today.weekday()) % 7
    date = today + timedelta(days=ahead)
    return date.strftime("%d-%b-%Y")

def normal_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def option_premium(spot, strike, expiry, kind):
    try:
        text = str(expiry)[:11]
        date = datetime.strptime(text, "%d-%b-%Y")
        date = date.date()
    except Exception:
        date = now_ist().date()
        date = date + timedelta(days=1)
    today = now_ist().date()
    days = date - today
    days = days.days
    days = max(days, 0)
    time_left
