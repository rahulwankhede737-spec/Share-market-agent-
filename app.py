def next_expiry(weekday):
    today = now_ist().date()
    days_ahead = (weekday - today.weekday()) % 7
    expiry_date = today + timedelta(days=days_ahead)
    return expiry_date.strftime("%d-%b-%Y")

import math

def option_premium(spot, strike, expiry_text, option_type):
    try:
        expiry_date = datetime.strptime(str(expiry_text)[:11], "%d-%b-%Y").date()
    except Exception:
        try:
            expiry_date = datetime.strptime(str(expiry_text)[:11], "%d-%b-%y").date()
        except Exception:
            expiry_date = now_ist().date() + timedelta(days=1)
    days_left = max((expiry_date - now_ist().date()).days, 0)
    time_left = max(days_left, 0.5) / 365
    vix_price, vix_change = get_change("^INDIAVIX")
    volatility = (vix_price or 13) / 100
    rate = 0.065
    d1 = (math.log(spot / strike) + (rate + volatility * volatility / 2) * time_left) / (volatility * math.sqrt(time_left))
    d2 = d1 - volatility * math.sqrt(time_left)
    def normal_cdf(x):
        return 0.5 * (1 + math.erf(x / math.sqrt(2)))
    if option_type == "CE":
        premium = spot * normal_cdf(d1) - strike * math.exp(-rate * time_left) * normal_cdf(d2)
    else:
        premium = strike * math.exp(-rate * time_left) * normal_cdf(-d2) - spot * normal_cdf(-d1)
    return round(max(premium, 1), 2)

EXPIRY_DAY = {
    "NIFTY": 1,
    "SENSEX": 3,
    "BANKNIFTY": 1,
    "MIDCAP NIFTY": 0,
    "FINNIFTY": 1,
}
