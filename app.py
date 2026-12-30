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
    if p > ema:
        number += 1
    else:
        number -= 1
    if p > purana:
        number += 1
    else:
        number -= 1
    return number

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

tab1, tab2, tab3, tab4 = st.tabs(["Best Trade", "Share Check", "Top Share", "Long Term"])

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
                if spot > aaj["Open"].iloc[0]:
                    min15 += 1
                else:
                    min15 -= 1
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
                index_result.append((abs(total), total, naam_i, sym, oi_sym, step, shares, spot, atr, m, w, dnum, min15, fund, news, oi_num, sahara, rukawat, expiry, chain, khabar, pe))
                st.write(naam_i, "| Spot:", round(spot, 2), "| Monthly:", m, "Weekly:", w, "Daily:", dnum, "15min:", min15, "Fundamental PE:", round(pe, 1) if pe != 999 else "data nahi", "News:", news, "OI:", oi_num, "| Total:", total)
                for k in khabar:
                    st.write("News:", k)
            except Exception:
                st.warning(naam_i + " ka data nahi mila")
        index_result.sort(reverse=True)
        st.subheader("Sabse majboot index ke trade")
        for item in index_result[:3]:
            abs_total, total, naam_i, sym, oi_sym, step, shares, spot, atr, m, w, dnum, min15, fund, news, oi_num, sahara, rukawat, expiry, chain, khabar, pe = item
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
                    st.write("Swing me SELL sirf intraday rakho, delivery me short nahi hota")
            else:
                st.info(naam_i + " me koi share majboot nahi mila")
            strike = round(spot / step) * step
            option_type = "CE" if side == "BUY" else "PE"
            premium = chain.get((option_type, strike)) or round(spot * 0.008, 2)
            st.write("Index Option: BUY", naam_i, strike, option_type, "| Expiry:", expiry if expiry else "data nahi")
            st.write("Premium Entry lagbhag:", round(premium, 2))
            st.write("Option SL:", round(premium * 0.7, 2), "| Target 1:", round(premium * 1.5, 2), "| Target 2:", round(premium * 2, 2))
            st.write("Index SL level:", round(sahara if side == "BUY" and sahara else rukawat if side == "SELL" and rukawat else spot - 0.4 * atr if side == "BUY" else spot + 0.4 * atr, 2))
            st.write("Index Target level:", round(rukawat if side == "BUY" and rukawat else sahara if side == "SELL" and sahara else spot + 0.6 * atr if side == "BUY" else spot - 0.6 * atr, 2))
            st.write("---")
        st.write("Ye chart, OI, news aur FII DII ka hisab hai, munafe ki guarantee nahi. Option me paisa pura doob sakta hai, SL jarur lagana, 3:15 baje se pehle intraday band kar dena.")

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
            st.write("Roz ki chaal ATR:", round(atr, 2))
            st.write("RSI:", round(rsi, 2))
            graph = data.tail(365)[["Close"]].copy()
            graph.index = graph.index.tz_localize(None)
            st.line_chart(graph)
            kal = data.iloc[-2]
            pivot = (kal["High"] + kal["Low"] + kal["Close"]) / 3
            st.subheader("Aaj ke level Pivot")
            st.write("Pivot:", round(pivot, 2), "| Rukawat 1:", round(2 * pivot - kal["Low"], 2), "| Sahara 1:", round(2 * pivot - kal["High"], 2))
            st.subheader("Intraday")
            if not intra.empty:
                aaj = intra[intra.index.date == intra.index[-1].date()]
                vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
                st.write("High:", round(aaj["High"].max(), 2), "| Low:", round(aaj["Low"].min(), 2), "| VWAP:", round(vwap, 2))
                if price > vwap:
                    st.success("Trend upar hai")
                    st.write("SL:", round(vwap, 2), "| Target 1:", round(price + 0.5 * atr, 2), "| Target 2:", round(price + atr, 2))
                else:
                    st.warning("Trend neeche hai, kharidna risky hai")
            st.subheader("Swing 5-15 din")
            st.write("Sahara:", round(data["Low"].tail(20).min(), 2), "| Rukawat:", round(data["High"].tail(20).max(), 2))
            st.write("SL:", round(price - 1.5 * atr, 2), "| Target 1:", round(price + 2 * atr, 2), "| Target 2:", round(price + 3 * atr, 2))
            st.subheader("Long Term 1-3 saal")
            number, p, wajah, saal, pe, roe, dividend = long_term(stock, data)
            st.write("1 saal ki badhat:", round(saal, 1), "% | PE:", round(pe, 1) if pe != 999 else "data nahi", "| ROE:", round(roe, 1), "| Dividend:", round(dividend, 2), "%")
            st.write("Long term number:", number, "/10 | Wajah:", ", ".join(wajah) if wajah else "koi khaas majbooti nahi")
            if number >= 7:
                st.success("Long Term: Majboot hai")
            elif number >= 4:
                st.info("Long Term: Beech me hai")
            else:
                st.warning("Long Term: Kamzor hai")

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