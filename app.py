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
    ("MIDCAP NIFTY", "^NSEMDCP50", "MIDCPNIFTY", 25, ["PERSISTENT", "COFORGE", "MPHASIS", "AUROPHARMA", "LUPIN", "MUTHOOTFIN", "PIIND", "VOLTAS", "CUMMINSIND", "POLYCAB"]),
    ("FINNIFTY", "NIFTY_FIN_SERVICE.NS", "FINNIFTY", 50, ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE", "BAJAJFINSV", "SBILIFE", "HDFCLIFE", "SHRIRAMFIN"]),
]

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs(["Market Outlook", "Best Trade", "Stock Analysis", "Top Stocks", "Long Term", "Weekly Report"])

with tab0:
    st.write("NIFTY and SENSEX only. Complete analysis followed by a clear conclusion.")
    if st.button("Show Market Outlook"):
        global_score = 0
        global_reasons = []
        vix, vix_change = get_change("^INDIAVIX")
        if vix:
            st.write("India VIX:", round(vix, 2), "|", round(vix_change, 2), "%")
            if vix < 13:
                global_score += 2
                global_reasons.append("VIX is low, fear is limited")
            elif vix > 18:
                global_score -= 2
                global_reasons.append("VIX is high, fear is elevated")
            if vix_change > 5:
                global_score -= 1
                global_reasons.append("VIX is rising sharply")
            elif vix_change < -5:
                global_score += 1
                global_reasons.append("VIX is falling, sentiment is stabilising")
        for label, symbol in [("USD/INR", "USDINR=X"), ("Brent Crude", "BZ=F"), ("Dollar Index", "DX-Y.NYB"), ("US 10-Year Bond Yield", "^TNX")]:
            price, change = get_change(symbol)
            if change is None:
                continue
            st.write(label + ":", round(price, 2), "|", round(change, 2), "%")
            if change > 0.5:
                global_score -= 1
                global_reasons.append(label + " rising is negative for Indian markets")
            elif change < -0.5:
                global_score += 1
                global_reasons.append(label + " falling is positive for Indian markets")
        try:
            fii, dii = fii_dii()
            st.write("FII (Previous Day):", round(fii, 2), "crore", "Net Buy" if fii > 0 else "Net Sell")
            st.write("DII (Previous Day):", round(dii, 2), "crore", "Net Buy" if dii > 0 else "Net Sell")
            global_score += 1 if fii + dii > 0 else -1 if fii + dii < 0 else 0
        except Exception:
            st.warning("FII/DII data is currently unavailable.")
        st.write("Global Impact Score:", global_score)
        st.write("Key Factors:", ", ".join(global_reasons) if global_reasons else "No major global impact")
        summary = []
        for index_name, symbol, oi_symbol in [("NIFTY", "^NSEI", "NIFTY"), ("SENSEX", "^BSESN", None)]:
            try:
                stock = yf.Ticker(symbol)
                monthly = stock.history(period="5y", interval="1mo")
                weekly = stock.history(period="2y", interval="1wk")
                daily = stock.history(period="1y", interval="1d")
                intraday = stock.history(period="5d", interval="15m")
                today = intraday[intraday.index.date == intraday.index[-1].date()]
                spot = today["Close"].iloc[-1]
                monthly_score = trend_score(monthly)
                weekly_score = trend_score(weekly)
                daily_score = trend_score(daily)
                ema9 = today["Close"].ewm(span=9).mean().iloc[-1]
                ema21 = today["Close"].ewm(span=21).mean().iloc[-1]
                score_15m = 2 if ema9 > ema21 else -2
                score_15m += 1 if spot > today["Open"].iloc[0] else -1
                vwap = (today["Close"] * today["Volume"]).sum() / today["Volume"].sum() if today["Volume"].sum() > 0 else today["Close"].mean()
                vwap_score = 1 if spot > vwap else -1
                previous = daily.iloc[-2]
                pivot = (previous["High"] + previous["Low"] + previous["Close"]) / 3
                resistance1 = 2 * pivot - previous["Low"]
                resistance2 = pivot + previous["High"] - previous["Low"]
                support1 = 2 * pivot - previous["High"]
                support2 = pivot - previous["High"] + previous["Low"]
                oi_score = 0
                oi_support = None
                oi_resistance = None
                pcr = None
                if oi_symbol:
                    try:
                        records = option_chain(oi_symbol)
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
                                call_change += row["CE"]["changeinOpenInterest"]
                            if "PE" in row:
                                put_oi[strike] = row["PE"]["openInterest"]
                                put_change += row["PE"]["changeinOpenInterest"]
                        oi_resistance = max(call_oi, key=call_oi.get)
                        oi_support = max(put_oi, key=put_oi.get)
                        pcr = sum(put_oi.values()) / sum(call_oi.values())
                        if pcr > 1:
                            oi_score += 2
                        elif pcr < 0.8:
                            oi_score -= 2
                        oi_score += 1 if put_change > call_change else -1
                    except Exception:
                        pass
                total = monthly_score + weekly_score + daily_score + score_15m + vwap_score + oi_score + global_score
                st.subheader(index_name + " Spot " + str(round(spot, 2)))
                st.write("Monthly:", monthly_score, "| Weekly:", weekly_score, "| Daily:", daily_score, "| 15-Minute:", score_15m)
                st.write("VWAP:", round(vwap, 2), "| PCR:", round(pcr, 2) if pcr else "Unavailable", "| OI Support:", oi_support if oi_support else "Unavailable", "| OI Resistance:", oi_resistance if oi_resistance else "Unavailable")
                max_support = min(support2, oi_support) if oi_support and oi_support < spot else support2
                max_resistance = max(resistance2, oi_resistance) if oi_resistance and oi_resistance > spot else resistance2
                trend = "POSITIVE" if total >= 3 else "NEGATIVE" if total <= -3 else "RANGE-BOUND"
                summary.append((index_name, trend, total, max_support, max_resistance, support1, support2, resistance1, resistance2))
            except Exception:
                st.warning(index_name + " data is currently unavailable.")
        st.subheader("Final View")
        for index_name, trend, total, max_support, max_resistance, support1, support2, resistance1, resistance2 in summary:
            if trend == "POSITIVE":
                st.success(index_name + " Trend: POSITIVE | Score " + str(total))
            elif trend == "NEGATIVE":
                st.error(index_name + " Trend: NEGATIVE | Score " + str(total))
            else:
                st.info(index_name + " Trend: RANGE-BOUND | Score " + str(total))
            st.write(index_name, "Expected Range:", round(max_support, 2), "to", round(max_resistance, 2))
            st.write(index_name, "Support 1:", round(support1, 2), "| Support 2:", round(support2, 2), "| Maximum Support:", round(max_support, 2))
            st.write(index_name, "Resistance 1:", round(resistance1, 2), "| Resistance 2:", round(resistance2, 2), "| Maximum Resistance:", round(max_resistance, 2))
            show_conclusion(index_name, trend, support1, resistance1, max_support, max_resistance)
            st.write("---")
        st.write("Disclaimer: This is a technical assessment, not investment advice.")

with tab1:
    if st.button("Show Best Trade"):
        try:
            fii, dii = fii_dii()
            st.write("FII:", round(fii, 2), "crore | DII:", round(dii, 2), "crore")
        except Exception:
            fii = 0
            dii = 0
        results = []
        for index_name, symbol, oi_symbol, step, stocks in INDICES:
            try:
                stock = yf.Ticker(symbol)
                monthly = stock.history(period="5y", interval="1mo")
                weekly = stock.history(period="2y", interval="1wk")
                daily = stock.history(period="1y", interval="1d")
                intraday = stock.history(period="5d", interval="15m")
                today = intraday[intraday.index.date == intraday.index[-1].date()]
                spot = today["Close"].iloc[-1]
                monthly_score = trend_score(monthly)
                weekly_score = trend_score(weekly)
                daily_score = trend_score(daily)
                ema9 = today["Close"].ewm(span=9).mean().iloc[-1]
                ema21 = today["Close"].ewm(span=21).mean().iloc[-1]
                score_15m = 2 if ema9 > ema21 else -2
                score_15m += 1 if spot > today["Open"].iloc[0] else -1
                pe = stock.info.get("trailingPE") or 999
                fundamental = 1 if pe < 25 else -1 if pe > 35 else 0
                news, headlines = news_score(symbol)
                news = max(-2, min(2, news))
                oi_score = 0
                expiry = None
                chain = {}
                if oi_symbol:
                    try:
                        records = option_chain(oi_symbol)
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
                                call_change += row["CE"]["changeinOpenInterest"]
                                chain[("CE", strike)] = row["CE"]["lastPrice"]
                            if "PE" in row:
                                put_oi[strike] = row["PE"]["openInterest"]
                                put_change += row["PE"]["changeinOpenInterest"]
                                chain[("PE", strike)] = row["PE"]["lastPrice"]
                        pcr = sum(put_oi.values()) / sum(call_oi.values())
                        if pcr > 1:
                            oi_score += 2
                        elif pcr < 0.8:
                            oi_score -= 2
                        oi_score += 1 if put_change > call_change else -1
                    except Exception:
                        pass
                total = monthly_score + weekly_score + daily_score + score_15m + fundamental + news + oi_score + (1 if fii + dii > 0 else -1 if fii + dii < 0 else 0)
                results.append((abs(total), total, index_name, symbol, step, stocks, spot, expiry, chain))
                st.write(index_name, "| Spot:", round(spot, 2), "| Monthly:", monthly_score, "Weekly:", weekly_score, "Daily:", daily_score, "15-Minute:", score_15m, "News:", news, "OI:", oi_score, "| Total Score:", total)
            except Exception:
                st.warning(index_name + " data is currently unavailable.")
        results.sort(reverse=True)
        nifty_sensex = [r for r in results if r[2] in ("NIFTY", "SENSEX")]
        for abs_total, total, index_name, symbol, step, stocks, spot, expiry, chain in nifty_sensex:
            if not expiry:
                expiry = next_expiry(EXPIRY_DAY.get(index_name, 1))
            side = "BUY" if total > 0 else "SELL"
            strong = abs(total) >= 3
            if side == "BUY":
                st.success(index_name + " bias is " + side + " | Score " + str(total))
            else:
                st.error(index_name + " bias is " + side + " | Score " + str(total))
            if not strong:
                st.info(index_name + " lacks conviction. The trade is shown below, but please WAIT. Do not place an order.")
            best = None
            for name in stocks:
                try:
                    stock = yf.Ticker(name + ".NS")
                    daily = stock.history(period="6mo")
                    intraday = stock.history(period="5d", interval="15m")
                    today = intraday[intraday.index.date == intraday.index[-1].date()]
                    if len(today) < 5 or daily.empty:
                        continue
                    price = today["Close"].iloc[-1]
                    vwap = (today["Close"] * today["Volume"]).sum() / today["Volume"].sum()
                    ema9 = today["Close"].ewm(span=9).mean().iloc[-1]
                    ema21 = today["Close"].ewm(span=21).mean().iloc[-1]
                    rsi = get_rsi(today)
                    stock_atr = get_atr(daily)
                    score = 0
                    reasons = []
                    if side == "BUY":
                        if price > vwap:
                            score += 2
                            reasons.append("Trading above VWAP")
                        if ema9 > ema21:
                            score += 2
                            reasons.append("15-minute trend is positive")
                        if 55 <= rsi <= 70:
                            score += 1
                            reasons.append("RSI shows strength")
                        if trend_score(daily) > 0:
                            score += 1
                            reasons.append("Daily trend is positive")
                    else:
                        if price < vwap:
                            score += 2
                            reasons.append("Trading below VWAP")
                        if ema9 < ema21:
                            score += 2
                            reasons.append("15-minute trend is negative")
                        if 30 <= rsi <= 45:
                            score += 1
                            reasons.append("RSI shows weakness")
                        if trend_score(daily) < 0:
                            score += 1
                            reasons.append("Daily trend is negative")
                    if best is None or score > best[0]:
                        best = (score, name, price, stock_atr, reasons)
                except Exception:
                    continue
            today_date = now_ist().strftime("%d-%m-%Y")
            if best and best[0] >= 3:
                score, name, price, stock_atr, reasons = best
                st.write("Best Stock:", name, side, "| Score:", score, "/6 | Reasons:", ", ".join(reasons))
                if side == "BUY":
                    create_trade("Intraday Stock", name, side, price, price - 0.4 * stock_atr, price + 0.6 * stock_atr, price + stock_atr, today_date + " 3:30 PM", strong, name + ".NS")
                    create_trade("Swing Stock", name, side, price, price - 1.5 * stock_atr, price + 2 * stock_atr, price + 3 * stock_atr, (now_ist() + timedelta(days=15)).strftime("%d-%m-%Y"), strong, name + ".NS")
                else:
                    create_trade("Intraday Stock", name, side, price, price + 0.4 * stock_atr, price - 0.6 * stock_atr, price - stock_atr, today_date + " 3:30 PM", strong, name + ".NS")
            else:
                st.info("No strong stock found in " + index_name + ". WAIT.")
            strike = round(spot / step) * step
            option_type = "CE" if side == "BUY" else "PE"
            premium = chain.get((option_type, strike)) or option_premium(spot, strike, expiry, option_type)
            st.write("Current Expiry Option: BUY", index_name, strike, option_type, "| Expiry:", expiry)
            create_trade("Index Option", index_name + " " + str(strike) + " " + option_type, "BUY", premium, premium * 0.7, premium * 1.5, premium * 2, expiry, strong, None)
            st.write("---")
        st.write("Disclaimer: Options carry the risk of complete capital loss. Always maintain a stop loss.")

with tab2:
    stock_name = st.text_input("Enter stock name", "RELIANCE")
    if st.button("Search"):
        options = []
        try:
            for result in yf.Search(stock_name, max_results=15).quotes:
                symbol = result.get("symbol", "")
                if symbol.endswith(".NS") or symbol.endswith(".BO"):
                    options.append(result.get("longname", symbol) + " (" + symbol + ")")
        except Exception:
            pass
        direct = stock_name.strip().upper().replace(" ", "") + ".NS"
        if not any(direct in option for option in options):
            options.insert(0, stock_name.strip().upper() + " (" + direct + ")")
        st.session_state["options"] = options
    ticker = stock_name.strip().upper().replace(" ", "") + ".NS"
    if "options" in st.session_state:
        selected = st.selectbox("Select stock from the list", st.session_state["options"])
        ticker = selected.split("(")[-1].replace(")", "")
    if st.button("Analyse"):
        stock = yf.Ticker(ticker)
        data = stock.history(period="2y")
        intraday = stock.history(period="5d", interval="15m")
        if data.empty:
            st.error("Stock not found. Please search and select from the list.")
        else:
            price = data["Close"].iloc[-1]
            atr = get_atr(data)
            rsi = get_rsi(data)
            st.write("Stock:", ticker, "| Price:", round(price, 2), "| RSI:", round(rsi, 2), "| ATR:", round(atr, 2))
            chart = data.tail(365)[["Close"]].copy()
            chart.index = chart.index.tz_localize(None)
            st.line_chart(chart)
            if not intraday.empty:
                today = intraday[intraday.index.date == intraday.index[-1].date()]
                vwap = (today["Close"] * today["Volume"]).sum() / today["Volume"].sum()
                st.write("VWAP:", round(vwap, 2))
                if price > vwap:
                    st.success("Intraday Bias: BUY")
                    create_trade("Intraday Stock", ticker, "BUY", price, vwap, price + 0.5 * atr, price + atr, now_ist().strftime("%d-%m-%Y") + " 3:30 PM", True, ticker)
                else:
                    st.warning("Intraday trend is negative. WAIT.")
                    create_trade("Intraday Stock", ticker, "SELL", price, price + 0.4 * atr, price - 0.6 * atr, price - atr, now_ist().strftime("%d-%m-%Y") + " 3:30 PM", False, ticker)
            st.subheader("Swing Trade")
            create_trade("Swing Stock", ticker, "BUY", price, price - 1.5 * atr, price + 2 * atr, price + 3 * atr, (now_ist() + timedelta(days=15)).strftime("%d-%m-%Y"), price > data["Close"].tail(50).mean(), ticker)
            score, current_price, reasons, yearly, pe, roe = long_term_score(stock, data)
            st.subheader("Long-Term Score: " + str(score) + "/10")
            st.write("Reasons:", ", ".join(reasons) if reasons else "No significant strength identified")
            create_trade("Long-Term Stock", ticker, "BUY", price, price * 0.85, price * 1.25, price * 1.5, (now_ist() + timedelta(days=365)).strftime("%d-%m-%Y"), score >= 7, ticker)

with tab3:
    if st.button("Show Top Stocks"):
        stocks = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "LT", "AXISBANK", "BHARTIARTL", "HINDUNILVR", "MARUTI", "TITAN", "SUNPHARMA", "NTPC"]
        results = []
        for name in stocks:
            stock = yf.Ticker(name + ".NS")
            data = stock.history(period="1y")
            if data.empty:
                continue
            price = data["Close"].iloc[-1]
            atr = get_atr(data)
            score = 0
            reasons = []
            if price > data["Close"].tail(50).mean():
                score += 2
                reasons.append("Above 50-day average")
            if price > data["Close"].tail(200).mean():
                score += 2
                reasons.append("Above 200-day average")
            rsi = get_rsi(data)
            if 50 <= rsi <= 65:
                score += 2
                reasons.append("RSI is in a healthy zone")
            info = stock.info
            pe = info.get("trailingPE") or 999
            roe = (info.get("returnOnEquity") or 0) * 100
            if pe < 30:
                score += 2
                reasons.append("Reasonable PE valuation")
            if roe > 15:
                score += 2
                reasons.append("Strong ROE")
            if (info.get("debtToEquity") or 999) < 100:
                score += 1
                reasons.append("Low debt")
            results.append((score, name, price, atr, reasons))
        results.sort(reverse=True)
        for score, name, price, atr, reasons in results[:4]:
            st.success(name + " | Price: " + str(round(price, 2)) + " | Score: " + str(score) + "/11")
            st.write("Reasons:", ", ".join(reasons))
            create_trade("Swing Stock", name, "BUY", price, price - 1.5 * atr, price + 2 * atr, price + 3 * atr, (now_ist() + timedelta(days=15)).strftime("%d-%m-%Y"), score >= 7, name + ".NS")
            st.write("---")

with tab4:
    if st.button("Show Long-Term Picks"):
        stocks = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "LT", "AXISBANK", "BHARTIARTL", "HINDUNILVR", "MARUTI", "TITAN", "SUNPHARMA", "NTPC", "ASIANPAINT", "BAJFINANCE", "HCLTECH", "WIPRO", "ULTRACEMCO"]
        results = []
        for name in stocks:
            stock = yf.Ticker(name + ".NS")
            data = stock.history(period="2y")
            if data.empty:
                continue
            score, price, reasons, yearly, pe, roe = long_term_score(stock, data)
            results.append((score, name, price, reasons))
        results.sort(reverse=True)
        for score, name, price, reasons in results[:4]:
            st.success(name + " | Price: " + str(round(price, 2)) + " | Long-Term Score: " + str(score) + "/10")
            st.write("Reasons:", ", ".join(reasons))
            create_trade("Long-Term Stock", name, "BUY", price, price * 0.85, price * 1.25, price * 1.5, (now_ist() + timedelta(days=365)).strftime("%d-%m-%Y"), score >= 7, name + ".NS")
            st.write("---")

with tab5:
    st.write("All trades generated this week with performance accuracy.")
    if st.button("Show Report"):
        trades = st.session_state["trades"]
        if not trades:
            st.info("No trades generated yet. Please run Best Trade or Top Stocks first.")
        else:
            for trade in trades:
                status = check_status(trade)
                if status == "TARGET ACHIEVED":
                    st.success(trade["category"] + " " + trade["name"] + " " + trade["side"] + " - TARGET ACHIEVED")
                elif status == "STOP LOSS HIT":
                    st.error(trade["category"] + " " + trade["name"] + " " + trade["side"] + " - STOP LOSS HIT")
                else:
                    st.info(trade["category"] + " " + trade["name"] + " " + trade["side"] + " - OPEN")
                st.write("Generated At:", trade["generated_at"], "| Expiry:", trade["expiry"], "| Execution:", trade["execution"])
                st.write("Entry:", trade["entry"], "| Stop Loss:", trade["sl"], "| Target 1:", trade["target1"], "| Target 2:", trade["target2"], "| Current Price:", trade.get("current_price", "Unavailable"))
                st.write("---")
            target_count = len([t for t in trades if t["status"] == "TARGET ACHIEVED"])
            sl_count = len([t for t in trades if t["status"] == "STOP LOSS HIT"])
            open_count = len(trades) - target_count - sl_count
            st.subheader("Weekly Performance Report")
            st.write("Total Trades:", len(trades))
            st.write("Target Achieved:", target_count)
            st.write("Stop Loss Hit:", sl_count)
            st.write("Open Trades:", open_count)
            if target_count + sl_count > 0:
                st.success("Accuracy: " + str(round(target_count / (target_count + sl_count) * 100, 1)) + "%")
            else:
                st.info("Accuracy cannot be calculated yet. No trade has closed.")
            for category in ["Intraday Stock", "Swing Stock", "Long-Term Stock", "Index Option"]:
                category_trades = [t for t in trades if t["category"] == category]
                if category_trades:
                    targets = len([t for t in category_trades if t["status"] == "TARGET ACHIEVED"])
                    stop_losses = len([t for t in category_trades if t["status"] == "STOP LOSS HIT"])
                    accuracy = str(round(targets / (targets + stop_losses) * 100, 1)) + "%" if targets + stop_losses > 0 else "Not available yet"
                    st.write(category, "| Total:", len(category_trades), "| Target:", targets, "| Stop Loss:", stop_losses, "| Accuracy:", accuracy)
    if st.button("Clear Report"):
        st.session_state["trades"] = []
        st.write("Report cleared successfully.")
