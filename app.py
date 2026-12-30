import streamlit as st
import yfinance as yf

st.title("Share Market Agent")
symbol = st.text_input("Share ka naam likho", "RELIANCE")

if st.button("Check Karo"):
    ticker = symbol.strip().upper() + ".NS"
    stock = yf.Ticker(ticker)
    data = stock.history(period="2y")
    intra = stock.history(period="5d", interval="15m")
    if data.empty:
        st.error("Share nahi mila")
    else:
        price = data["Close"].iloc[-1]
        avg50 = data["Close"].tail(50).mean()
        avg200 = data["Close"].tail(200).mean()
        hl = data["High"] - data["Low"]
        hc = (data["High"] - data["Close"].shift()).abs()
        lc = (data["Low"] - data["Close"].shift()).abs()
        tr = hl.combine(hc, max).combine(lc, max)
        atr = tr.tail(14).mean()
        badlav = data["Close"].diff()
        fayda = badlav.where(badlav > 0, 0).tail(14).mean()
        nuksan = (-badlav.where(badlav < 0, 0)).tail(14).mean()
        rsi = 100 - (100 / (1 + fayda / nuksan)) if nuksan != 0 else 100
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
        st.write("SL:", round(price - 1.5 * atr, 2))
        st.write("Target 1:", round(price + 2 * atr, 2))
        st.write("Target 2:", round(price + 3 * atr, 2))
        if price > avg50 and price > avg200:
            st.success("Swing: Trend upar hai")
        elif price < avg50 and price < avg200:
            st.warning("Swing: Trend neeche hai, risky hai")
            st.write("Upar trend ke liye price iske upar band ho:", round(avg50, 2))
        else:
            st.info("Swing: Trend mila-jula hai")
        st.subheader("Intraday aaj ke liye")
        if intra.empty:
            st.write("Intraday data nahi mila")
        else:
            aaj = intra[intra.index.date == intra.index[-1].date()]
            din_high = aaj["High"].max()
            din_low = aaj["Low"].min()
            vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()
            st.write("Aaj ka High:", round(din_high, 2))
            st.write("Aaj ka Low:", round(din_low, 2))
            st.write("VWAP:", round(vwap, 2))
            if price > vwap:
                st.success("Intraday: Trend upar hai")
                st.write("SL:", round(vwap, 2))
                st.write("Target 1:", round(price + 0.5 * atr, 2))
                st.write("Target 2:", round(price + atr, 2))
            else:
                st.warning("Intraday: Trend neeche hai")
                st.write("Kharidna risky hai")
                st.write("SL kharida hai to:", round(din_low, 2))
                st.write("Upar rukawat:", round(vwap, 2))
