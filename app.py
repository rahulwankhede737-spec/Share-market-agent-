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

naam = st.text_input("Share ka naam likho", "Prism")
ticker = None
if len(naam.strip()) >= 2:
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
    chuna = st.selectbox("List me se share chuno", options)
    ticker = chuna.split("(")[-1].replace(")", "")

if st.button("Check Karo"):
    stock = yf.Ticker(ticker)
    data = stock.history(period="2y")
    intra = stock.history(period="5d", interval="15m")
    if data.empty:
        st.error("Share nahi mila, list me se dusra chuno")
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
        st.subheader("Swing 5-15 din")
        st.write("Sahara:", round(data["Low"].tail(20).min(), 2))
        st.write("Rukawat:", round(data["High"].tail(20).max(), 2))
        st.write("SL:", round
