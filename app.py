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

        st.write("Aaj ka price:", round(price, 2))
        st.write("50 din ka average:", round(avg50, 2))
        st.write("200 din ka average:", round(avg200, 2))
        st.write("Roz ki chaal (ATR):", round(atr, 2))
        st.line_chart(data["Close"])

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
            st.warning("Swing: Trend neeche hai, abhi kharidna risky hai")
            st.write("Upar ka trend tab aayega jab price iske upar band ho:", round(avg50, 2))
        else:
            st.info("Swing: Trend mila-jula hai, ruk kar dekho")

        # INTRADAY
        st.subheader("Intraday (aaj ke liye)")
        if intra.empty:
            st.write("Intraday data nahi mila, market band ho sakta hai")
        else:
            aaj = intra[intra.index.date == intra.index[-1].date()]
            din_high = aaj["High"].max()
            din_low = aaj["Low"].min()
            vwap = (aaj["Close"] * aaj["Volume"]).sum() / aaj["Volume"].sum()

            st.write("Aaj ka High:", round(din_high, 2))
            st.write("Aaj ka Low:", round(din_low, 2))
            st.write("VWAP:", round(vwap, 2))

            if price > vwap:
                st.success("Intraday: Price VWAP ke upar hai, upar ka trend hai")
                st.write("SL:", round(vwap, 2))
                st.write("Target 1:", round(price + 0.5 * atr, 2))
                st.write("Target 2:", round(price + atr, 2))
            else:
                st.warning("Intraday: Price VWAP ke neeche hai, neeche ka trend hai")
                st.write("Kharidna risky hai, rukna behtar hai")
                st.write("SL (kharida hai to):", round(din_low, 2))
                st.write("Upar rukawat:", round(vwap, 2))
