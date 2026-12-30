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

def long_term(naam, s, d):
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
