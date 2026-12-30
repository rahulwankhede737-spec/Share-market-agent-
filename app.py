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
    time_left = max(days, 0.5) / 365
    vix, change = get_change("^INDIAVIX")
    vol = (vix or 13) / 100
    rate = 0.065
    part = math.log(spot / strike)
    part += (rate + vol * vol / 2) * time_left
    d1 = part / (vol * math.sqrt(time_left))
    d2 = d1 - vol * math.sqrt(time_left)
    discount = math.exp(-rate * time_left)
    if kind == "CE":
        premium = spot * normal_cdf(d1)
        premium -= strike * discount * normal_cdf(d2)
    else:
        premium = strike * discount
        premium = premium * normal_cdf(-d2)
        premium -= spot * normal_cdf(-d1)
    return round(max(premium, 1), 2)

EXPIRY_DAY = {}
EXPIRY_DAY["NIFTY"] = 1
EXPIRY_DAY["SENSEX"] = 3
EXPIRY_DAY["BANKNIFTY"] = 1
EXPIRY_DAY["MIDCAP NIFTY"] = 0
EXPIRY_DAY["FINNIFTY"] = 1

if "trades" not in st.session_state:
    st.session_state["trades"] = []

def make_trade(category, name, side, entry,
               sl, target1, target2, expiry,
               execute=True, symbol=None):
    generated = now_ist()
    trade_id = category + name + side
    trade_id += generated.strftime("%Y-%m-%d")
    trade = None
    for old in st.session_state["trades"]:
        if old["id"] == trade_id:
            trade = old
    if trade is None:
        trade = {}
        trade["id"] = trade_id
        trade["category"] = category
        trade["name"] = name
        trade["side"] = side
        trade["entry"] = round(float(entry), 2)
        trade["sl"] = round(float(sl), 2)
        trade["target1"] = round(float(target1), 2)
        trade["target2"] = round(float(target2), 2)
        fmt = "%d-%m-%Y %I:%M %p"
        trade["generated_at"] = generated.strftime(fmt)
        trade["expiry"] = str(expiry)
        if execute:
            trade["execution"] = "EXECUTE"
        else:
            trade["execution"] = "WAIT"
        trade["status"] = "OPEN"
        trade["check_symbol"] = symbol
        st.session_state["trades"].append(trade)
    st.write("Generated At:", trade["generated_at"])
    st.write("Execution:", trade["execution"])
    st.write("Expiry:", trade["expiry"])
    st.write("Entry:", trade["entry"])
    st.write("Stop Loss:", trade["sl"])
    st.write("Target 1:", trade["target1"])
    st.write("Target 2:", trade["target2"])
    return trade

def check_status(trade):
    if trade["status"] == "TARGET ACHIEVED":
        return trade["status"]
    if trade["status"] == "STOP LOSS HIT":
        return trade["status"]
    if not trade["check_symbol"]:
        return trade["status"]
    try:
        ticker = yf.Ticker(trade["check_symbol"])
        data = ticker.history(period="5d",
                              interval="15m")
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

for trade in st.session_state["trades"]:
    old_status = trade["status"]
    new_status = check_status(trade)
    if new_status != old_status:
        if new_status == "TARGET ACHIEVED":
            msg = "ALERT: " + trade["name"]
            msg += " ka TARGET ho gaya"
            st.success(msg)
        if new_status == "STOP LOSS HIT":
            msg = "ALERT: " + trade["name"]
            msg += " ka SL hit ho gaya"
            st.error(msg)
            def index_data(symbol):
    stock = yf.Ticker(symbol)
    monthly = stock.history(period="5y",
                            interval="1mo")
    weekly = stock.history(period="2y",
                           interval="1wk")
    daily = stock.history(period="1y",
                          interval="1d")
    intra = stock.history(period="5d",
                          interval="15m")
    last_day = intra.index[-1].date()
    today = intra[intra.index.date == last_day]
    return stock, monthly, weekly, daily, today

def oi_data(symbol):
    score = 0
    expiry = None
    chain = {}
    support = None
    resistance = None
    pcr = None
    if not symbol:
        return score, expiry, chain, support, resistance, pcr
    try:
        records = option_chain(symbol)
        expiry = records["expiryDates"][0]
        call_oi = {}
        put_oi = {}
        call_change = 0
        put_change = 0
        for row in records["data"]:
            if row["expiryDate"] != expiry:
                continue
            strike = row["strikePrice"]
            if "CE" in row:
                call_oi[strike] = row["CE"]["openInterest"]
                change = row["CE"]["changeinOpenInterest"]
                call_change += change
                price = row["CE"]["lastPrice"]
                chain[("CE", strike)] = price
            if "PE" in row:
                put_oi[strike] = row["PE"]["openInterest"]
                change = row["PE"]["changeinOpenInterest"]
                put_change += change
                price = row["PE"]["lastPrice"]
                chain[("PE", strike)] = price
        resistance = max(call_oi, key=call_oi.get)
        support = max(put_oi, key=put_oi.get)
        pcr = sum(put_oi.values())
        pcr = pcr / sum(call_oi.values())
        if pcr > 1:
            score += 2
        elif pcr < 0.8:
            score -= 2
        if put_change
