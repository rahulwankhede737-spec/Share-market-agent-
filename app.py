import streamlit as st
import yfinance as yf
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.title("Share Market Agent")

def abhi():
    return datetime.now(ZoneInfo("Asia/Kolkata"))

def rsi_nikalo(data):
    badlav = data["Close"].diff()
    fayda = badlav.where(badlav > 0, 0).tail(14).mean()
    nuksan = (-badlav.where(badlav < 0, 0)).tail(14).mean()
    if nuksan == 0:
        return 100
    return 100 - (100 / (1 + fayda / nuksan))

def atr_nikalo(d):
    hl = d["High"] - d["Low"]
    hc = (d["High"] - d["Close"].shift()).abs()
    lc = (d["Low"] - d["Close"].shift()).abs()
    return hl.combine(hc, max).combine(lc, max).tail(14).mean()

def trend_number(d):
    if len(d) < 10:
        return 0
    p = d["Close"].iloc[-1]
    ema = d["Close"].ewm(span=min(20, len(d))).mean().iloc[-1]
    purana = d["Close"].iloc[-5]
    number = 0
    number += 1 if p > ema else -1
    number += 1 if p > purana else -1
    return number

def badhat(symbol):
    d = yf.Ticker(symbol).history(period="5d")
    if len(d) < 2:
        return None, None
    return d["Close"].iloc[-1], (d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1) * 100

def news_number(naam):
    achhe = ["rise", "gain", "growth", "profit", "record", "high", "surge", "rally", "buy", "positive"]
    bure = ["fall", "drop", "loss", "decline", "low", "crash", "sell", "negative", "weak", "cut"]
    number = 0
    khabar = []
    try:
        for item in yf.Ticker(naam).news[:5]:
            title = item.get("content", {}).get("title", "") or item.get("title", "")
            if not title:
                continue
            khabar.append(title)
            t = title.lower()
            for shabd in achhe:
                if shabd in t:
                    number += 1
            for shabd in bure:
                if shabd in t:
                    number -= 1
    except Exception:
        pass
    return number, khabar[:3]

def long_term(s, d):
    p = d["Close"].iloc[-1]
    a200 = d["Close"].tail(200).mean()
    saal = (p / d["Close"].iloc[-250] - 1) * 100 if len(d) >= 250 else 0
    info = s.info
    pe = info.get("trailingPE") or 999
    roe = (info.get("returnOnEquity") or 0) * 100
    karza = info.get("debtToEquity") or 999
    bikri = (info.get("revenueGrowth") or 0) * 100
    munafa = (info.get("earningsGrowth") or 0) * 100
    size = (info.get("marketCap") or 0) / 10000000
    dividend = (info.get("dividendYield") or 0) * 100
    number = 0
    wajah = []
    if p > a200:
        number += 2
        wajah.append("200 din se upar, lamba trend sahi")
    if saal > 10:
        number += 1
        wajah.append("1 saal me " + str(round(saal, 1)) + "% badha")
    if roe > 15:
        number += 2
        wajah.append("Munafa achha ROE " + str(round(roe, 1)))
    if karza < 50:
        number += 1
        wajah.append("Karza kam hai")
    if bikri > 10:
        number += 1
        wajah.append("Bikri badh rahi hai " + str(round(bikri, 1)) + "%")
    if munafa > 10:
        number += 1
        wajah.append("Munafa badh raha hai " + str(round(munafa, 1)) + "%")
    if pe < 30:
        number += 1
        wajah.append("Daam sahi hai PE " + str(round(pe, 1)))
    if size > 50000:
        number += 1
        wajah.append("Badi sthir company hai")
    return number, p, wajah, saal, pe, roe, dividend

def nse_session():
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9"}
    session = requests.Session()
    session.get("https://www.nseindia.com", headers=headers, timeout=10)
    return session, headers

def oi_data(symbol):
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

def trade_banao(prakar, naam, side, entry, sl, t1, t2, expiry, execute=True, check_symbol=None):
    samay = abhi()
    pehchan = prakar + naam + side + samay.strftime("%Y-%m-%d")
    trade = {
        "pehchan": pehchan,
        "prakar": prakar,
        "naam": naam,
        "side": side,
        "entry": round(float(entry), 2),
        "sl": round(float(sl), 2),
        "t1": round(float(t1), 2),
        "t2": round(float(t2), 2),
        "bana": samay.strftime("%d-%m-%Y %I:%M %p"),
        "expiry": str(expiry),
        "execute": "EXECUTE KARO" if execute else "WAIT KARO, ABHI NAHI",
        "status": "CHAL RAHA HAI",
        "check_symbol": check_symbol,
    }
    if not any(t["pehchan"] == pehchan for t in st.session_state["trades"]):
        st.session_state["trades"].append(trade)
    st.write("Trade bana:", trade["bana"])
    st.write("Execution:", trade["execute"])
    st.write("Expiry:", trade["expiry"])
    st.write("Entry:", trade["entry"], "| SL:", trade["sl"], "| Target 1:", trade["t1"], "| Target 2:", trade["t2"])
    return trade

def status_check(trade):
    if trade["status"] in ["TARGET DONE", "SL DONE"]:
        return trade["status"]
    if not trade["check_symbol"]:
        return trade["status"]
    try:
        d = yf.Ticker(trade["check_symbol"]).history(period="5d", interval="15m")
        if d.empty:
            return trade["status"]
        high = d["High"].max()
        low = d["Low"].min()
        price = d["Close"].iloc[-1]
        if trade["side"] == "BUY":
            if high >= trade["t1"]:
                trade["status"] = "TARGET DONE"
            elif low <= trade["sl"]:
                trade["status"] = "SL DONE"
        else:
            if low <= trade["t1"]:
                trade["status"] = "TARGET DONE"
            elif high >= trade["sl"]:
                trade["status"] = "SL DONE"
        trade["abhi_price"] = round(float(price), 2)
    except Exception:
        pass
    return trade["status"]

def conclusion_dikhao(naam_i, trend, sahara1, rukawat1, max_sahara, max_rukawat):
    st.subheader(naam_i + " ka Conclusion")
    if trend == "POSITIVE":
        st.success(naam_i + " aaj POSITIVE hai. Kharidne ki taraf rehna hai.")
        st.write("Neeche mile to kharidna, upar " + str(round(rukawat1, 2)) + " par munafa bandh lena.")
        st.write(str(round(sahara1, 2)) + " ke neeche gaya to meri baat khatm, nikal jana.")
    elif trend == "NEGATIVE":
        st.error(naam_i + " aaj NEGATIVE hai. Kharidne ka din nahi hai.")
        st.write("Upar mile to bechne ki sochna, neeche " + str(round(sahara1, 2)) + " par munafa bandh lena.")
        st.write(str(round(rukawat1, 2)) + " ke upar band ho tabhi baat badlegi, usse pehle nahi.")
        st.write("Option lena hai to PUT ki taraf rehna, CALL me paisa fasenga.")
    else:
        st.info(naam_i + " aaj beech me ghumega. Bada trade mat karo.")
        st.write("Neeche " + str(round(max_sahara, 2)) + " ke paas kharidna, upar " + str(round(max_rukawat, 2)) + " ke paas bechna.")
        st.write("Beech me trade karoge to paisa ghisega, kinare ka intezaar karo.")

INDEX = [
    ("NIFTY", "^NSEI", "NIFTY", 50, ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "ITC", "LT", "SBIN", "BHARTIARTL", "AXISBANK"]),
    ("SENSEX", "^BSESN", None, 100, ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "ITC", "LT", "SBIN", "BHARTIARTL", "AXISBANK"]),
    ("BANKNIFTY", "^NSEBANK", "BANKNIFTY", 100, ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "IDFCFIRSTB"]),
    ("MIDCAP NIFTY", "^NSEMDCP50", "MIDCPNIFTY", 25, ["PERSISTENT", "COFORGE", "MPHASIS", "AUROPHARMA", "LUPIN", "MUTHOOTFIN", "PIIND", "VOLTAS", "CUMMINSIND", "POLYCAB"]),
    ("FINNIFTY", "NIFTY_FIN_SERVICE.NS", "FINNIFTY", 50, ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE", "BAJAJFINSV", "SBILIFE", "HDFCLIFE", "SHRIRAMFIN"]),
]

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs(["Aaj Ka Bazaar", "Best Trade", "Share Check", "Top Share", "Long Term", "Weekly Report"])

with tab0:
    st.write("Sirf NIFTY aur SENSEX, saari jaanch ke baad seedha conclusion")
    if st.button("Aaj Ka Bazaar Dikhao"):
        global_number = 0
        global_wajah = []
        vix, vix_b = badhat("^INDIAVIX")
        if vix:
            st.write("India VIX darr:", round(vix, 2), "|", round(vix_b, 2), "%")
            if vix < 13:
                global_number += 2
                global_wajah.append("VIX kam hai, darr kam hai")
            elif vix > 18:
                global_number -= 2
                global_wajah.append("VIX zyada hai, darr zyada hai")
            if vix_b > 5:
                global_number -= 1
                global_wajah.append("VIX tezi se badh raha hai")
            elif vix_b < -5:
                global_number += 1
                global_wajah.append("VIX ghat raha hai")
        for naam_g, sym in [("Rupya Dollar ke saamne", "USDINR=X"), ("Brent Crude tel", "BZ=F"), ("Dollar Index", "DX-Y.NYB"), ("US Bond Yield 10 saal", "^TNX")]:
            daam, b = badhat(sym)
            if b is None:
                continue
            st.write(naam_g + ":", round(daam, 2), "|", round(b, 2), "%")
            if b > 0.5:
                global_number -= 1
                global_wajah.append(naam_g + " badhna bura hai")
            elif b < -0.5:
                global_number += 1
                global_wajah.append(naam_g + " ghatna achha hai")
        try:
            fii, dii = fii_dii()
            st.write("Kal FII:", round(fii, 2), "crore", "kharida" if fii > 0 else "becha")
            st.write("Kal DII:", round(dii, 2), "crore", "kharida" if dii > 0 else "becha")
            global_number += 1 if fii + dii > 0 else -1 if fii + dii < 0 else 0
        except Exception:
            st.warning("FII DII data abhi nahi mila")
        st.write("Duniya ka asar number:", global_number)
        st.write("Wajah:", ", ".join(global_wajah) if global_wajah else "koi bada asar nahi")
        summary = []
        for naam_i, sym, oi_sym in [("NIFTY", "^NSEI", "NIFTY"), ("SENSEX", "^BSESN", None)]:
            try:
                s = yf.Ticker(sym)
                monthly = s.history(period="5y", interval="1mo")
                weekly = s.history(period="2y", interval="1wk")
                daily = s.history(period="1y", interval="1d")
                intra = s.history(period="5d", interval="15m")
                aaj = intra[intra.index.date == intra.index[-1].date()]
                spot = aaj["Close"].iloc[-1]
                m = trend_number(monthly)
                w = trend_number(weekly)
                dnum = trend_number(daily)
                ema9 = aaj["Close"].ewm(span=9).mean().iloc[-1]
                ema21 = aaj["Close"].ewm(span=21).mean().iloc[-1]
                min15 = 2 if ema9 > ema21 else -2
                min15 += 1 if spot > aaj["Open"].iloc[0] else -1
                vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum() if aaj["Volume"].sum() > 0 else aaj["Close"].mean()
                vwap_num = 1 if spot > vwap else -1
                kal = daily.iloc[-2]
                pivot = (kal["High"] + kal["Low"] + kal["Close"]) / 3
                rukawat1 = 2 * pivot - kal["Low"]
                rukawat2 = pivot + kal["High"] - kal["Low"]
                sahara1 = 2 * pivot - kal["High"]
                sahara2 = pivot - kal["High"] + kal["Low"]
                oi_num = 0
                oi_sahara = None
                oi_rukawat = None
                pcr = None
                if oi_sym:
                    try:
                        records = oi_data(oi_sym)
                        expiry = records["expiryDates"][0]
                        ce_oi = {}
                        pe_oi = {}
                        ce_badlav = 0
                        pe_badlav = 0
                        for row in records["data"]:
                            if row["expiryDate"] != expiry:
                                continue
                            strike = row["strikePrice"]
                            if "CE" in row:
                                ce_oi[strike] = row["CE"]["openInterest"]
                                ce_badlav += row["CE"]["changeinOpenInterest"]
                            if "PE" in row:
                                pe_oi[strike] = row["PE"]["openInterest"]
                                pe_badlav += row["PE"]["changeinOpenInterest"]
                        oi_rukawat = max(ce_oi, key=ce_oi.get)
                        oi_sahara = max(pe_oi, key=pe_oi.get)
                        pcr = sum(pe_oi.values()) / sum(ce_oi.values())
                        if pcr > 1:
                            oi_num += 2
                        elif pcr < 0.8:
                            oi_num -= 2
                        oi_num += 1 if pe_badlav > ce_badlav else -1
                    except Exception:
                        pass
                total = m + w + dnum + min15 + vwap_num + oi_num + global_number
                st.subheader(naam_i + " Spot " + str(round(spot, 2)))
                st.write("Monthly:", m, "| Weekly:", w, "| Daily:", dnum, "| 15min:", min15)
                st.write("VWAP:", round(vwap, 2), "| PCR:", round(pcr, 2) if pcr else "data nahi", "| OI Sahara:", oi_sahara if oi_sahara else "data nahi", "| OI Rukawat:", oi_rukawat if oi_rukawat else "data nahi")
                max_sahara = min(sahara2, oi_sahara) if oi_sahara and oi_sahara < spot else sahara2
                max_rukawat = max(rukawat2, oi_rukawat) if oi_rukawat and oi_rukawat > spot else rukawat2
                trend = "POSITIVE" if total >= 3 else "NEGATIVE" if total <= -3 else "BEECH ME RANGE WALA"
                summary.append((naam_i, trend, total, spot, max_sahara, max_rukawat, sahara1, sahara2, rukawat1, rukawat2, vwap))
            except Exception:
                st.warning(naam_i + " ka data nahi mila")
        st.subheader("AAKHRI FAISLA")
        for naam_i, trend, total, spot, max_sahara, max_rukawat, sahara1, sahara2, rukawat1, rukawat2, vwap in summary:
            if trend == "POSITIVE":
                st.success(naam_i + " Trend: POSITIVE | Number " + str(total))
            elif trend == "NEGATIVE":
                st.error(naam_i + " Trend: NEGATIVE | Number " + str(total))
            else:
                st.info(naam_i + " Trend: BEECH ME RANGE WALA | Number " + str(total))
            st.write(naam_i, "Range:", round(max_sahara, 2), "se", round(max_rukawat, 2))
            st.write(naam_i, "Support 1:", round(sahara1, 2), "| Support 2:", round(sahara2, 2), "| Max Support:", round(max_sahara, 2))
            st.write(naam_i, "Resistance 1:", round(rukawat1, 2), "| Resistance 2:", round(rukawat2, 2), "| Max Resistance:", round(max_rukawat, 2))
            conclusion_dikhao(naam_i, trend, sahara1, rukawat1, max_sahara, max_rukawat)
            st.write("---")

with tab1:
    if st.button("Best Trade Dikhao"):
        try:
            fii, dii = fii_dii()
            st.write("Kal FII:", round(fii, 2), "crore | DII:", round(dii, 2), "crore")
        except Exception:
            fii = 0
            dii = 0
        index_result = []
        for naam_i, sym, oi_sym, step, shares in INDEX:
            try:
                s = yf.Ticker(sym)
                monthly = s.history(period="5y", interval="1mo")
                weekly = s.history(period="2y", interval="1wk")
                daily = s.history(period="1y", interval="1d")
                intra = s.history(period="5d", interval="15m")
                aaj = intra[intra.index.date == intra.index[-1].date()]
                spot = aaj["Close"].iloc[-1]
                atr = atr_nikalo(daily)
                m = trend_number(monthly)
                w = trend_number(weekly)
                dnum = trend_number(daily)
                ema9 = aaj["Close"].ewm(span=9).mean().iloc[-1]
                ema21 = aaj["Close"].ewm(span=21).mean().iloc[-1]
                min15 = 2 if ema9 > ema21 else -2
                min15 += 1 if spot > aaj["Open"].iloc[0] else -1
                pe = s.info.get("trailingPE") or 999
                fund = 1 if pe < 25 else -1 if pe > 35 else 0
                news, khabar = news_number(sym)
                news = max(-2, min(2, news))
                oi_num = 0
                expiry = None
                chain = {}
                if oi_sym:
                    try:
                        records = oi_data(oi_sym)
                        expiry = records["expiryDates"][0]
                        ce_oi = {}
                        pe_oi = {}
                        ce_badlav = 0
                        pe_badlav = 0
                        for row in records["data"]:
                            if row["expiryDate"] != expiry:
                                continue
                            strike = row["strikePrice"]
                            if "CE" in row:
                                ce_oi[strike] = row["CE"]["openInterest"]
                                ce_badlav += row["CE"]["changeinOpenInterest"]
                                chain[("CE", strike)] = row["CE"]["lastPrice"]
                            if "PE" in row:
                                pe_oi[strike] = row["PE"]["openInterest"]
                                pe_badlav += row["PE"]["changeinOpenInterest"]
                                chain[("PE", strike)] = row["PE"]["lastPrice"]
                        pcr = sum(pe_oi.values()) / sum(ce_oi.values())
                        if pcr > 1:
                            oi_num += 2
                        elif pcr < 0.8:
                            oi_num -= 2
                        oi_num += 1 if pe_badlav > ce_badlav else -1
                    except Exception:
                        pass
                total = m + w + dnum + min15 + fund + news + oi_num + (1 if fii + dii > 0 else -1 if fii + dii < 0 else 0)
                index_result.append((abs(total), total, naam_i, sym, step, shares, spot, atr, expiry, chain))
                st.write(naam_i, "| Spot:", round(spot, 2), "| Monthly:", m, "Weekly:", w, "Daily:", dnum, "15min:", min15, "News:", news, "OI:", oi_num, "| Total:", total)
            except Exception:
                st.warning(naam_i + " ka data nahi mila")
        index_result.sort(reverse=True)
        for abs_total, total, naam_i, sym, step, shares, spot, atr, expiry, chain in index_result[:3]:
            if abs(total) < 3:
                st.info(naam_i + " me dum kam hai, WAIT KARO, trade mat karo")
                continue
            side = "BUY" if total > 0 else "SELL"
            if side == "BUY":
                st.success(naam_i + " " + side + " ki taraf hai")
            else:
                st.error(naam_i + " " + side + " ki taraf hai")
            best = None
            for n in shares:
                try:
                    s = yf.Ticker(n + ".NS")
                    din = s.history(period="6mo")
                    intra = s.history(period="5d", interval="15m")
                    aaj = intra[intra.index.date == intra.index[-1].date()]
                    if len(aaj) < 5 or din.empty:
                        continue
                    price = aaj["Close"].iloc[-1]
                    vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
                    ema9 = aaj["Close"].ewm(span=9).mean().iloc[-1]
                    ema21 = aaj["Close"].ewm(span=21).mean().iloc[-1]
                    rsi = rsi_nikalo(aaj)
                    satr = atr_nikalo(din)
                    score = 0
                    wajah = []
                    if side == "BUY":
                        if price > vwap:
                            score += 2
                            wajah.append("VWAP se upar")
                        if ema9 > ema21:
                            score += 2
                            wajah.append("15min trend upar")
                        if 55 <= rsi <= 70:
                            score += 1
                            wajah.append("RSI majboot")
                        if trend_number(din) > 0:
                            score += 1
                            wajah.append("Daily trend upar")
                    else:
                        if price < vwap:
                            score += 2
                            wajah.append("VWAP se neeche")
                        if ema9 < ema21:
                            score += 2
                            wajah.append("15min trend neeche")
                        if 30 <= rsi <= 45:
                            score += 1
                            wajah.append("RSI kamzor")
                        if trend_number(din) < 0:
                            score += 1
                            wajah.append("Daily trend neeche")
                    if best is None or score > best[0]:
                        best = (score, n, price, satr, wajah)
                except Exception:
                    continue
            aaj_tarikh = abhi().strftime("%d-%m-%Y")
            if best and best[0] >= 3:
                score, n, price, satr, wajah = best
                st.write("Best Share:", n, side, "| Number:", score, "/6 | Wajah:", ", ".join(wajah))
                if side == "BUY":
                    trade_banao("Intraday Share", n, side, price, price - 0.4 * satr, price + 0.6 * satr, price + satr, aaj_tarikh + " 3:30 PM", True, n + ".NS")
                    trade_banao("Swing Share", n, side, price, price - 1.5 * satr, price + 2 * satr, price + 3 * satr, (abhi() + timedelta(days=15)).strftime("%d-%m-%Y"), True, n + ".NS")
                else:
                    trade_banao("Intraday Share", n, side, price, price + 0.4 * satr, price - 0.6 * satr, price - satr, aaj_tarikh + " 3:30 PM", True, n + ".NS")
            else:
                st.info(naam_i + " me share majboot nahi, WAIT KARO")
            strike = round(spot / step) * step
            option_type = "CE" if side == "BUY" else "PE"
            premium = chain.get((option_type, strike)) or round(spot * 0.008, 2)
            st.write("Index Option: BUY", naam_i, strike, option_type)
            trade_banao("Index Option", naam_i + " " + str(strike) + " " + option_type, "BUY", premium, premium * 0.7, premium * 1.5, premium * 2, expiry if expiry else "data nahi", True, None)
            st.write("---")

with tab2:
    naam = st.text_input("Share ka naam likho", "RELIANCE")
    if st.button("Khojo"):
        options = []
        try:
            for r in yf.Search(naam, max_results=15).quotes:
                sym = r.get("symbol", "")
                if sym.endswith(".NS") or sym.endswith(".BO"):
                    options.append(r.get("longname", sym) + " (" + sym + ")")
        except Exception:
            pass
        seedha = naam.strip().upper().replace(" ", "") + ".NS"
        if not any(seedha in o for o in options):
            options.insert(0, naam.strip().upper() + " (" + seedha + ")")
        st.session_state["options"] = options
    ticker = naam.strip().upper().replace(" ", "") + ".NS"
    if "options" in st.session_state:
        chuna = st.selectbox("List me se share chuno", st.session_state["options"])
        ticker = chuna.split("(")[-1].replace(")", "")
    if st.button("Check Karo"):
        stock = yf.Ticker(ticker)
        data = stock.history(period="2y")
        intra = stock.history(period="5d", interval="15m")
        if data.empty:
            st.error("Share nahi mila")
        else:
            price = data["Close"].iloc[-1]
            atr = atr_nikalo(data)
            rsi = rsi_nikalo(data)
            st.write("Share:", ticker, "| Price:", round(price, 2), "| RSI:", round(rsi, 2), "| ATR:", round(atr, 2))
            graph = data.tail(365)[["Close"]].copy()
            graph.index = graph.index.tz_localize(None)
            st.line_chart(graph)
            if not intra.empty:
                aaj = intra[intra.index.date == intra.index[-1].date()]
                vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
                st.write("VWAP:", round(vwap, 2))
                if price > vwap:
                    st.success("Intraday BUY")
                    trade_banao("Intraday Share", ticker, "BUY", price, vwap, price + 0.5 * atr, price + atr, abhi().strftime("%d-%m-%Y") + " 3:30 PM", True, ticker)
                else:
                    st.warning("Intraday trend neeche, WAIT KARO")
                    trade_banao("Intraday Share", ticker, "SELL", price, price + 0.4 * atr, price - 0.6 * atr, price - atr, abhi().strftime("%d-%m-%Y") + " 3:30 PM", False, ticker)
            st.subheader("Swing")
            trade_banao("Swing Share", ticker, "BUY", price, price - 1.5 * atr, price + 2 * atr, price + 3 * atr, (abhi() + timedelta(days=15)).strftime("%d-%m-%Y"), price > data["Close"].tail(50).mean(), ticker)
            number, p, wajah, saal, pe, roe, dividend = long_term(stock, data)
            st.subheader("Long Term number " + str(number) + "/10")
            st.write("Wajah:", ", ".join(wajah) if wajah else "koi khaas majbooti nahi")
            trade_banao("Long Term Share", ticker, "BUY", price, price * 0.85, price * 1.25, price * 1.5, (abhi() + timedelta(days=365)).strftime("%d-%m-%Y"), number >= 7, ticker)

with tab3:
    if st.button("Top Share Dikhao"):
        shares = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "LT", "AXISBANK", "BHARTIARTL", "HINDUNILVR", "MARUTI", "TITAN", "SUNPHARMA", "NTPC"]
        result = []
        for n in shares:
            s = yf.Ticker(n + ".NS")
            d = s.history(period="1y")
            if d.empty:
                continue
            p = d["Close"].iloc[-1]
            atr = atr_nikalo(d)
            number = 0
            wajah = []
            if p > d["Close"].tail(50).mean():
                number += 2
                wajah.append("50 din se upar")
            if p > d["Close"].tail(200).mean():
                number += 2
                wajah.append("200 din se upar")
            r = rsi_nikalo(d)
            if 50 <= r <= 65:
                number += 2
                wajah.append("RSI sahi hai")
            info = s.info
            pe = info.get("trailingPE") or 999
            roe = (info.get("returnOnEquity") or 0) * 100
            if pe < 30:
                number += 2
                wajah.append("PE sahi hai")
            if roe > 15:
                number += 2
                wajah.append("ROE achha hai")
            if (info.get("debtToEquity") or 999) < 100:
                number += 1
                wajah.append("Karza kam hai")
            result.append((number, n, p, atr, wajah))
        result.sort(reverse=True)
        for number, n, p, atr, wajah in result[:4]:
            st.success(n + " | Price: " + str(round(p, 2)) + " | Number: " + str(number) + "/11")
            st.write("Wajah:", ", ".join(wajah))
            trade_banao("Swing Share", n, "BUY", p, p - 1.5 * atr, p + 2 * atr, p + 3 * atr, (abhi() + timedelta(days=15)).strftime("%d-%m-%Y"), number >= 7, n + ".NS")
            st.write("---")

with tab4:
    if st.button("Long Term Top Dikhao"):
        shares = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "LT", "AXISBANK", "BHARTIARTL", "HINDUNILVR", "MARUTI", "TITAN", "SUNPHARMA", "NTPC", "ASIANPAINT", "BAJFINANCE", "HCLTECH", "WIPRO", "ULTRACEMCO"]
        result = []
        for n in shares:
            s = yf.Ticker(n + ".NS")
            d = s.history(period="2y")
            if d.empty:
                continue
            number, p, wajah, saal, pe, roe, dividend = long_term(s, d)
            result.append((number, n, p, wajah))
        result.sort(reverse=True)
        for number, n, p, wajah in result[:4]:
            st.success(n + " | Price: " + str(round(p, 2)) + " | Long term number: " + str(number) + "/10")
            st.write("Wajah:", ", ".join(wajah))
            trade_banao("Long Term Share", n, "BUY", p, p * 0.85, p * 1.25, p * 1.5, (abhi() + timedelta(days=365)).strftime("%d-%m-%Y"), number >= 7, n + ".NS")
            st.write("---")

with tab5:
    st.write("Hafte bhar ke saare trade aur accuracy")
    if st.button("Report Dikhao"):
        trades = st.session_state["trades"]
        if not trades:
            st.info("Abhi koi trade nahi bana. Pehle Best Trade ya Top Share chalao")
        else:
            for trade in trades:
                status = status_check(trade)
                if status == "TARGET DONE":
                    st.success(trade["prakar"] + " " + trade["naam"] + " " + trade["side"] + " TARGET DONE")
                elif status == "SL DONE":
                    st.error(trade["prakar"] + " " + trade["naam"] + " " + trade["side"] + " SL DONE")
                else:
                    st.info(trade["prakar"] + " " + trade["naam"] + " " + trade["side"] + " CHAL RAHA HAI")
                st.write("Bana:", trade["bana"], "| Expiry:", trade["expiry"], "| Execution:", trade["execute"])
                st.write("Entry:", trade["entry"], "| SL:", trade["sl"], "| Target 1:", trade["t1"], "| Target 2:", trade["t2"], "| Abhi price:", trade.get("abhi_price", "data nahi"))
                st.write("---")
            target = len([t for t in trades if t["status"] == "TARGET DONE"])
            sl = len([t for t in trades if t["status"] == "SL DONE"])
            chal = len(trades) - target - sl
            st.subheader("Weekly Report")
            st.write("Total trade:", len(trades))
            st.write("Target Done:", target)
            st.write("SL Done:", sl)
            st.write("Chal rahe hain:", chal)
            if target + sl > 0:
                st.success("Accuracy: " + str(round(target / (target + sl) * 100, 1)) + "%")
            else:
                st.info("Accuracy abhi nahi niklegi, koi trade band nahi hua")
            for prakar in ["Intraday Share", "Swing Share", "Long Term Share", "Index Option"]:
                wale = [t for t in trades if t["prakar"] == prakar]
                if wale:
                    t_done = len([t for t in wale if t["status"] == "TARGET DONE"])
                    s_done = len([t for t in wale if t["status"] == "SL DONE"])
                    accuracy = str(round(t_done / (t_done + s_done) * 100, 1)) + "%" if t_done + s_done > 0 else "abhi nahi"
                    st.write(prakar, "| Total:", len(wale), "| Target:", t_done, "| SL:", s_done, "| Accuracy:", accuracy)
    if st.button("Report Saaf Karo"):
        st.session_state["trades"] = []
        st.write("Report saaf ho gayi")
