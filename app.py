import streamlit as st
import yfinance as yf
import requests

st.title("Share Market Agent")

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

INDEX = [
    ("NIFTY", "^NSEI", "NIFTY", 50, ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "ITC", "LT", "SBIN", "BHARTIARTL", "AXISBANK"]),
    ("SENSEX", "^BSESN", None, 100, ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "ITC", "LT", "SBIN", "BHARTIARTL", "AXISBANK"]),
    ("BANKNIFTY", "^NSEBANK", "BANKNIFTY", 100, ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "IDFCFIRSTB"]),
    ("MIDCAP NIFTY", "^NSEMDCP50", "MIDCPNIFTY", 25, ["PERSISTENT", "COFORGE", "MPHASIS", "AUROPHARMA", "LUPIN", "MUTHOOTFIN", "PIIND", "VOLTAS", "CUMMINSIND", "POLYCAB"]),
    ("FINNIFTY", "NIFTY_FIN_SERVICE.NS", "FINNIFTY", 50, ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE", "BAJAJFINSV", "SBILIFE", "HDFCLIFE", "SHRIRAMFIN"]),
]

tab0, tab1, tab2, tab3, tab4 = st.tabs(["Aaj Ka Bazaar", "Best Trade", "Share Check", "Top Share", "Long Term"])

with tab0:
    st.write("Sirf NIFTY aur SENSEX, saari jaanch ke baad trend, range, support, resistance")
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
                global_wajah.append("VIX ghat raha hai, shaanti aa rahi hai")
        for naam_g, sym in [("Rupya Dollar ke saamne", "USDINR=X"), ("Brent Crude tel", "BZ=F"), ("Dollar Index", "DX-Y.NYB"), ("US Bond Yield 10 saal", "^TNX")]:
            daam, b = badhat(sym)
            if b is None:
                continue
            st.write(naam_g + ":", round(daam, 2), "|", round(b, 2), "%")
            if b > 0.5:
                global_number -= 1
                global_wajah.append(naam_g + " badhna Bharat ke bazaar ke liye bura hai")
            elif b < -0.5:
                global_number += 1
                global_wajah.append(naam_g + " ghatna Bharat ke bazaar ke liye achha hai")
        try:
            fii, dii = fii_dii()
            st.write("Kal FII:", round(fii, 2), "crore", "kharida" if fii > 0 else "becha")
            st.write("Kal DII:", round(dii, 2), "crore", "kharida" if dii > 0 else "becha")
            global_number += 1 if fii + dii > 0 else -1 if fii + dii < 0 else 0
            global_wajah.append("FII DII milakar " + ("kharid rahe hain" if fii + dii > 0 else "bech rahe hain"))
        except Exception:
            st.warning("FII DII data abhi nahi mila")
        st.write("Duniya ka asar number:", global_number)
        st.write("Wajah:", ", ".join(global_wajah) if global_wajah else "koi bada asar nahi")
        st.write("---")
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
                atr = atr_nikalo(daily)
                m = trend_number(monthly)
                w = trend_number(weekly)
                dnum = trend_number(daily)
                ema9 = aaj["Close"].ewm(span=9).mean().iloc[-1]
                ema21 = aaj["Close"].ewm(span=21).mean().iloc[-1]
                min15 = 2 if ema9 > ema21 else -2
                min15 += 1 if spot > aaj["Open"].iloc[0] else -1
                if aaj["Volume"].sum() > 0:
                    vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
                else:
                    vwap = aaj["Close"].mean()
                vwap_num = 1 if spot > vwap else -1
                kal = daily.iloc[-2]
                pivot = (kal["High"] + kal["Low"] + kal["Close"]) / 3
                rukawat1 = 2 * pivot - kal["Low"]
                rukawat2 = pivot + kal["High"] - kal["Low"]
                rukawat3 = kal["High"] + 2 * (pivot - kal["Low"])
                sahara1 = 2 * pivot - kal["High"]
                sahara2 = pivot - kal["High"] + kal["Low"]
                sahara3 = kal["Low"] - 2 * (kal["High"] - pivot)
                oi_num = 0
                oi_sahara = None
                oi_rukawat = None
                pcr = None
                max_pain = None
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
                        st.write(naam_i, "OI data nahi mila")
                total = m + w + dnum + min15 + vwap_num + oi_num + global_number
                bada_trend = m + w + dnum
                st.subheader(naam_i + " Spot " + str(round(spot, 2)))
                st.write("Monthly:", m, "| Weekly:", w, "| Daily:", dnum, "| 15min:", min15)
                st.write("VWAP:", round(vwap, 2), "| VWAP se", "upar hai" if spot > vwap else "neeche hai")
                st.write("OI number:", oi_num, "| PCR:", round(pcr, 2) if pcr else "data nahi", "| OI Sahara:", oi_sahara if oi_sahara else "data nahi", "| OI Rukawat:", oi_rukawat if oi_rukawat else "data nahi")
                st.write("Pivot:", round(pivot, 2), "| ATR roz ki chaal:", round(atr, 2))
                st.write("Aaj ka High:", round(aaj["High"].max(), 2), "| Aaj ka Low:", round(aaj["Low"].min(), 2))
                max_sahara = min(sahara2, oi_sahara) if oi_sahara and oi_sahara < spot else sahara2
                max_rukawat = max(rukawat2, oi_rukawat) if oi_rukawat and oi_rukawat > spot else rukawat2
                if total >= 3:
                    trend = "POSITIVE"
                elif total <= -3:
                    trend = "NEGATIVE"
                else:
                    trend = "BEECH ME RANGE WALA"
                summary.append((naam_i, trend, total, bada_trend, spot, max_sahara, max_rukawat, sahara1, sahara2, sahara3, rukawat1, rukawat2, rukawat3, vwap))
                st.write("---")
            except Exception:
                st.warning(naam_i + " ka data nahi mila")
        st.subheader("AAKHRI FAISLA - Trend Range Support Resistance")
        for naam_i, trend, total, bada_trend, spot, max_sahara, max_rukawat, sahara1, sahara2, sahara3, rukawat1, rukawat2, rukawat3, vwap in summary:
            if trend == "POSITIVE":
                st.success(naam_i + " Trend: POSITIVE | Total number " + str(total))
            elif trend == "NEGATIVE":
                st.error(naam_i + " Trend: NEGATIVE | Total number " + str(total))
            else:
                st.info(naam_i + " Trend: BEECH ME RANGE WALA | Total number " + str(total))
            st.write(naam_i, "Bada trend Monthly Weekly Daily:", "upar hai" if bada_trend > 0 else "neeche hai" if bada_trend < 0 else "beech me hai")
            st.write(naam_i, "Spot:", round(spot, 2), "| VWAP:", round(vwap, 2))
            st.write(naam_i, "Aaj ki Range:", round(max_sahara, 2), "se", round(max_rukawat, 2))
            st.write(naam_i, "Support 1:", round(sahara1, 2), "| Support 2:", round(sahara2, 2), "| Max Support:", round(max_sahara, 2))
            st.write(naam_i, "Resistance 1:", round(rukawat1, 2), "| Resistance 2:", round(rukawat2, 2), "| Max Resistance:", round(max_rukawat, 2))
            if trend == "POSITIVE":
                st.write(naam_i, "VWAP ke upar kharidne ki taraf rehna, Resistance par munafa bandhna, Support 1 ke neeche hisab khatm")
            elif trend == "NEGATIVE":
                st.write(naam_i, "VWAP ke neeche bechne ki taraf rehna, Support par munafa bandhna, Resistance 1 ke upar hisab khatm")
            else:
                st.write(naam_i, "Support ke paas kharidna, Resistance ke paas bechna, beech me trade mat karna")
            st.write("---")
        st.write("Ye hisab hai, bazaar khabar par palat sakta hai. Range ke bahar band ho to purana hisab khatm samjho.")

with tab1:
    st.write("Pehle index ki jaanch hogi, phir best share aur option milega")
    if st.button("Best Trade Dikhao"):
        try:
            fii, dii = fii_dii()
            st.write("Kal FII:", round(fii, 2), "crore", "kharida" if fii > 0 else "becha")
            st.write("Kal DII:", round(dii, 2), "crore", "kharida" if dii > 0 else "becha")
        except Exception:
            fii = 0
            dii = 0
            st.warning("FII DII data abhi nahi mila")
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
                info = s.info
                pe = info.get("trailingPE") or 999
                fund = 1 if pe < 25 else -1 if pe > 35 else 0
                news, khabar = news_number(sym)
                news = max(-2, min(2, news))
                oi_num = 0
                sahara = None
                rukawat = None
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
                        rukawat = max(ce_oi, key=ce_oi.get)
                        sahara = max(pe_oi, key=pe_oi.get)
                        pcr = sum(pe_oi.values()) / sum(ce_oi.values())
                        if pcr > 1:
                            oi_num += 2
                        elif pcr < 0.8:
                            oi_num -= 2
                        oi_num += 1 if pe_badlav > ce_badlav else -1
                    except Exception:
                        pass
                fii_num = 1 if fii + dii > 0 else -1 if fii + dii < 0 else 0
                total = m + w + dnum + min15 + fund + news + oi_num + fii_num
                index_result.append((abs(total), total, naam_i, sym, oi_sym, step, shares, spot, atr, sahara, rukawat, expiry, chain))
                st.write(naam_i, "| Spot:", round(spot, 2), "| Monthly:", m, "Weekly:", w, "Daily:", dnum, "15min:", min15, "PE:", round(pe, 1) if pe != 999 else "data nahi", "News:", news, "OI:", oi_num, "| Total:", total)
                for k in khabar:
                    st.write("News:", k)
            except Exception:
                st.warning(naam_i + " ka data nahi mila")
        index_result.sort(reverse=True)
        st.subheader("Sabse majboot index ke trade")
        for item in index_result[:3]:
            abs_total, total, naam_i, sym, oi_sym, step, shares, spot, atr, sahara, rukawat, expiry, chain = item
            if abs(total) < 3:
                st.info(naam_i + " me dum kam hai, trade chhodo")
                continue
            side = "BUY" if total > 0 else "SELL"
            if side == "BUY":
                st.success(naam_i + " BUY ki taraf hai | Total number " + str(total))
            else:
                st.error(naam_i + " SELL ki taraf hai | Total number " + str(total))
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
                    swing_trend = trend_number(din)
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
                            wajah.append("RSI majboot " + str(round(rsi, 1)))
                        if swing_trend > 0:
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
                            wajah.append("RSI kamzor " + str(round(rsi, 1)))
                        if swing_trend < 0:
                            score += 1
                            wajah.append("Daily trend neeche")
                    if best is None or score > best[0]:
                        best = (score, n, price, satr, wajah)
                except Exception:
                    continue
            if best and best[0] >= 3:
                score, n, price, satr, wajah = best
                st.write("Best Share:", n, side, "| Number:", score, "/6")
                st.write("Wajah:", ", ".join(wajah))
                st.write("Intraday Entry:", round(price, 2))
                if side == "BUY":
                    st.write("Intraday SL:", round(price - 0.4 * satr, 2), "| Target 1:", round(price + 0.6 * satr, 2), "| Target 2:", round(price + satr, 2))
                    st.write("Swing SL:", round(price - 1.5 * satr, 2), "| Swing Target 1:", round(price + 2 * satr, 2), "| Swing Target 2:", round(price + 3 * satr, 2))
                else:
                    st.write("Intraday SL:", round(price + 0.4 * satr, 2), "| Target 1:", round(price - 0.6 * satr, 2), "| Target 2:", round(price - satr, 2))
            else:
                st.info(naam_i + " me koi share majboot nahi mila")
            strike = round(spot / step) * step
            option_type = "CE" if side == "BUY" else "PE"
            premium = chain.get((option_type, strike)) or round(spot * 0.008, 2)
            st.write("Index Option: BUY", naam_i, strike, option_type, "| Expiry:", expiry if expiry else "data nahi")
            st.write("Premium Entry lagbhag:", round(premium, 2))
            st.write("Option SL:", round(premium * 0.7, 2), "| Target 1:", round(premium * 1.5, 2), "| Target 2:", round(premium * 2, 2))
            st.write("---")
        st.write("Ye hisab hai, munafe ki guarantee nahi. Option me paisa pura doob sakta hai, SL jarur lagana.")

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
            st.error("Share nahi mila, pehle Khojo dabakar list me se chuno")
        else:
            price = data["Close"].iloc[-1]
            avg50 = data["Close"].tail(50).mean()
            avg200 = data["Close"].tail(200).mean()
            atr = atr_nikalo(data)
            rsi = rsi_nikalo(data)
            st.write("Share:", ticker)
            st.write("Aaj ka price:", round(price, 2))
            st.write("50 din ka average:", round(avg50, 2))
            st.write("200 din ka average:", round(avg200, 2))
            st.write("ATR:", round(atr, 2), "| RSI:", round(rsi, 2))
            graph = data.tail(365)[["Close"]].copy()
            graph.index = graph.index.tz_localize(None)
            st.line_chart(graph)
            kal = data.iloc[-2]
            pivot = (kal["High"] + kal["Low"] + kal["Close"]) / 3
            st.write("Pivot:", round(pivot, 2), "| Rukawat 1:", round(2 * pivot - kal["Low"], 2), "| Sahara 1:", round(2 * pivot - kal["High"], 2))
            if not intra.empty:
                aaj = intra[intra.index.date == intra.index[-1].date()]
                vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
                st.write("Intraday High:", round(aaj["High"].max(), 2), "| Low:", round(aaj["Low"].min(), 2), "| VWAP:", round(vwap, 2))
                if price > vwap:
                    st.success("Intraday trend upar hai")
                    st.write("SL:", round(vwap, 2), "| Target 1:", round(price + 0.5 * atr, 2), "| Target 2:", round(price + atr, 2))
                else:
                    st.warning("Intraday trend neeche hai, kharidna risky hai")
            st.write("Swing Sahara:", round(data["Low"].tail(20).min(), 2), "| Rukawat:", round(data["High"].tail(20).max(), 2))
            st.write("Swing SL:", round(price - 1.5 * atr, 2), "| Target 1:", round(price + 2 * atr, 2), "| Target 2:", round(price + 3 * atr, 2))
            number, p, wajah, saal, pe, roe, dividend = long_term(stock, data)
            st.write("Long Term number:", number, "/10 | 1 saal:", round(saal, 1), "% | PE:", round(pe, 1) if pe != 999 else "data nahi", "| ROE:", round(roe, 1))
            st.write("Wajah:", ", ".join(wajah) if wajah else "koi khaas majbooti nahi")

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
            a50 = d["Close"].tail(50).mean()
            a200 = d["Close"].tail(200).mean()
            r = rsi_nikalo(d)
            info = s.info
            pe = info.get("trailingPE") or 999
            roe = (info.get("returnOnEquity") or 0) * 100
            karza = info.get("debtToEquity") or 999
            number = 0
            wajah = []
            if p > a50:
                number += 2
                wajah.append("50 din se upar")
            if p > a200:
                number += 2
                wajah.append("200 din se upar")
            if 50 <= r <= 65:
                number += 2
                wajah.append("RSI sahi hai")
            if pe < 30:
                number += 2
                wajah.append("Daam sahi hai PE " + str(round(pe, 1)))
            if roe > 15:
                number += 2
                wajah.append("Munafa achha ROE " + str(round(roe, 1)))
            if karza < 100:
                number += 1
                wajah.append("Karza kam hai")
            result.append((number, n, p, r, wajah))
        result.sort(reverse=True)
        for number, n, p, r, wajah in result[:4]:
            st.success(n + " | Price: " + str(round(p, 2)) + " | RSI: " + str(round(r, 2)) + " | Number: " + str(number) + "/11")
            st.write("Wajah:", ", ".join(wajah))
        st.write("Ye hisab hai, kharidne ki salah nahi.")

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
        st.write("Ye hisab hai, kharidne ki salah nahi. Paisa lagane se pehle khud jaanch karo.")
