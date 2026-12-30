import streamlit as st
import yfinance as yf

st.title("Share Market Agent")

def rsi_nikalo(data):
    badlav = data["Close"].diff()
    fayda = badlav.where(badlav > 0, 0).tail(14).mean()
    nuksan = (-badlav.where(badlav < 0, 0)).tail(14).mean()
    if nuksan == 0:
        return 100
    return 100 - (100 / (1 + fayda / nuksan))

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
        hl = data["High"] - data["Low"]
        hc = (data["High"] - data["Close"].shift()).abs()
        lc = (data["Low"] - data["Close"].shift()).abs()
        atr = hl.combine(hc, max).combine(lc, max).tail(14).mean()
        rsi = rsi_nikalo(data)
        st.write("Share:", ticker)
        st.write("Aaj ka price:", round(price, 2))
        st.write("50 din ka average:", round(avg50, 2))
        st.write("200 din ka average:", round(avg200, 2))
        st.write("Roz ki chaal ATR:", round(atr, 2))
        st.write("RSI:", round(rsi, 2))
        if rsi < 30:
            st.success("RSI: Share sasta mil raha hai")
        elif rsi > 70:
            st.warning("RSI: Share mehenga hai")
        else:
            st.info("RSI: Beech me hai")
        graph = data.tail(365)[["Close"]].copy()
        graph.index = graph.index.tz_localize(None)
        st.line_chart(graph)
        st.subheader("Intraday aaj ke liye")
        if intra.empty:
            st.write("Intraday data nahi mila")
        else:
            aaj = intra[intra.index.date == intra.index[-1].date()]
            vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
            st.write("Aaj ka High:", round(aaj["High"].max(), 2))
            st.write("Aaj ka Low:", round(aaj["Low"].min(), 2))
            st.write("VWAP:", round(vwap, 2))
            if price > vwap:
                st.success("Intraday: Trend upar hai")
                st.write("SL:", round(vwap, 2))
                st.write("Target 1:", round(price + 0.5 * atr, 2))
                st.write("Target 2:", round(price + atr, 2))
            else:
                st.warning("Intraday: Trend neeche hai, kharidna risky hai")
                st.write("Upar rukawat:", round(vwap, 2))
        st.subheader("Swing 5-15 din")
        st.write("Sahara:", round(data["Low"].tail(20).min(), 2))
        st.write("Rukawat:", round(data["High"].tail(20).max(), 2))
        st.write("SL:", round(price - 1.5 * atr, 2))
        st.write("Target 1:", round(price + 2 * atr, 2))
        st.write("Target 2:", round(price + 3 * atr, 2))
        if price > avg50 and price > avg200:
            st.success("Swing: Trend upar hai")
        elif price < avg50 and price < avg200:
            st.warning("Swing: Trend neeche hai, risky hai")
        else:
            st.info("Swing: Trend mila-jula hai")
        st.subheader("Long Term 1-3 saal")
        number, p, wajah, saal, pe, roe, dividend = long_term(stock, data)
        st.write("1 saal ki badhat:", round(saal, 1), "%")
        st.write("PE daam:", round(pe, 1) if pe != 999 else "data nahi")
        st.write("ROE munafa:", round(roe, 1))
        st.write("Dividend:", round(dividend, 2), "%")
        st.write("Long term number:", number, "/10")
        st.write("Wajah:", ", ".join(wajah) if wajah else "koi khaas majbooti nahi")
        if number >= 7:
            st.success("Long Term: Majboot hai, lambi race ke liye sahi lagta hai")
        elif number >= 4:
            st.info("Long Term: Beech me hai, thoda ruk kar dekho")
        else:
            st.warning("Long Term: Kamzor hai, lambi race ke liye risky hai")

st.subheader("Aaj ke sabse achhe 4 share")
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

st.subheader("Long term ke sabse achhe 4 share")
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
