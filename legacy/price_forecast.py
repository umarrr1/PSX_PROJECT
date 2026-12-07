import math

def calculate_price_forecast(price, atr, direction,
                              confidence, days):
    """
    Correct price forecast using Square Root of Time.
    Based on random walk theory used in finance.
    
    Formula: move = ATR × √days × confidence_factor
    This is mathematically correct for stock forecasting.
    """
    conf_factor = confidence / 100

    # Realistic move using sqrt scaling
    move = atr * math.sqrt(days) * conf_factor * 0.9

    # Uncertainty range also scales with sqrt
    uncertainty = atr * math.sqrt(days)

    if direction == "UP":
        predicted = price + move
        low       = price - (uncertainty * 0.30)
        high      = price + (uncertainty * 1.20)
    else:
        predicted = price - move
        low       = price - (uncertainty * 1.20)
        high      = price + (uncertainty * 0.30)

    # Cap at realistic limits per horizon
    caps = {7: 0.08, 30: 0.18, 90: 0.35}
    cap  = caps.get(days, 0.35)

    max_up   = price * (1 + cap)
    max_down = price * (1 - cap)

    predicted = max(max_down, min(max_up, predicted))
    low       = max(price * 0.60, low)
    high      = min(price * 1.60, high)

    change     = predicted - price
    change_pct = (change / price) * 100

    return {
        'predicted_price'    : round(predicted, 2),
        'predicted_low'      : round(low, 2),
        'predicted_high'     : round(high, 2),
        'predicted_change'   : round(change, 2),
        'predicted_change_pct': round(change_pct, 2)
    }