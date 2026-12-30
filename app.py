def create_trade(category, name, side, entry, sl, target1, target2, expiry, execute=True, check_symbol=None):
    generated = now_ist()
    trade_id = category + name + side + generated.strftime("%Y-%m-%d")
    for old_trade in st.session_state["trades"]:
        if old_trade["id"] == trade_id:
            trade = old_trade
            break
    else:
        trade = {
            "id": trade_id,
            "category": category,
            "name": name,
            "side": side,
            "entry": round(float(entry), 2),
            "sl": round(float(sl), 2),
            "target1": round(float(target1), 2),
            "target2": round(float(target2), 2),
            "generated_at": generated.strftime("%d-%m-%Y %I:%M %p"),
            "expiry": str(expiry),
            "execution": "EXECUTE" if execute else "WAIT - DO NOT EXECUTE YET",
            "status": "OPEN",
            "check_symbol": check_symbol,
        }
        st.session_state["trades"].append(trade)
    st.write("Generated At:", trade["generated_at"])
    st.write("Execution:", trade["execution"])
    st.write("Expiry:", trade["expiry"])
    st.write("Entry:", trade["entry"], "| Stop Loss:", trade["sl"], "| Target 1:", trade["target1"], "| Target 2:", trade["target2"])
    return trade
