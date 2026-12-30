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
        st.error("Share nahi mila, naam sahi likho")
    else:
        price = data["Close"].iloc[-1]
        avg50 = data["Close"].tail(50).mean()
        avg200 = data["Close"].tail(200).mean()

        # Roz ki chaal (ATR)
        high_low = data["High"] - data["Low"]
        high_close = (data["High"] - data["Close"].shift()).abs()
        low_close = (data["Low"] - data["Close"].shift()).abs()
        tr = high_low.combine(high_close, max).combine(low_close, max)
        atr = tr.tail(14).mean()

        # RSI
        badlav = data["Close"].diff()
        fayda = badlav.where(badlav > 0, 0).tail(14).mean()
        nuksan = (-badlav.where(badlav < 0, 0)).tail(14).mean()
        rsi = 100 - (100 / (1 + fayda / nuksan)) if nuksan != 0 else 100

        st.write("Aaj ka price:", round(price, 2))
        st.write("50 din ka average:", round(avg50, 2))
        st.write("200 din ka average:", round(avg200, 2))
        st.write("Roz ki chaal (ATR):", round(atr, 2))
        st.write("RSI:", round(rsi, 2))

        if rsi < 30:
            st.success("RSI: Share bahut gir chuka hai, sasta mil raha hai")
        elif rsi > 70:
            st.warning("RSI: Share bahut badh chuka hai, mehenga hai")
        else:
            st.info("RSI: Beech me hai, na sasta na mehenga")

        # Graph
        graph = data.tail(365)[["Close"]].copy()
        graph.index = graph.index.tz_localize(None)
        st.line_chart(graph)

        # SWING
        sahara = data["Low"].tail(20).min()
        rukawat = data["High"].tail(20).max()

        st.subheader("Swing (5-15 din)")
        st.write("Sahara:", round(sahara, 2))
        st.write("Rukawat:", round(rukawat, 2))
        st.write("SL:", round(price - 1.5 * atr, 2))
        st.write("Target 1:", round(price + 2 * atr, 2))
        st.write("Target 2:", round(price + 3 * atr, 2))

        if price > avg50 and price > avg200:
            st.success("Swing: Trend upar hai, upar wale Target SL kaam ke hain")
        elif price < avg50 and price < avg200:
            st.warning("
