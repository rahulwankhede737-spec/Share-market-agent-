import streamlit as st
import yfinance as yf
import pandas as pd

st.title("Share Market Agent")
st.write("Long Term ke liye share check karo")

symbol = st.text_input("Share ka naam likho, jaise RELIANCE, TCS, INFY", "RELIANCE")

if st.button("Check Karo"):
    ticker = symbol.upper().strip() + ".NS"
    data = yf.download(ticker, period="2y", auto_adjust=True)
    if data.empty:
        st.error("Share nahi mila, naam sahi likho")
    else:
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        price = float(data["Close"].iloc[-1])
        ma50 = float(data["Close"].rolling(50).mean().iloc[-1])
        ma200 = float(data["Close"].rolling(200).mean().iloc[-1])
        st.write("Aaj ka Price: Rs", round(price, 2))
        st.write("50 din ka average:", round(ma50, 2))
        st.write("200 din ka average:", round(ma200, 2))
        st.line_chart(data["Close"])
        if price > ma200 and ma50 > ma200:
            st.success("Long Term: Trend upar hai, achha lag raha hai")
        elif price < ma200:
            st.warning("Long Term: Trend neeche hai, abhi rukna behtar hai")
        else:
            st.info("Long Term: Trend beech me hai, wait karo")
