import numpy as np
import pandas as pd


def find_pivot_highs(prices, order=5):
    pivots = []
    for i in range(order, len(prices) - order):
        window = prices[i-order:i+order+1]
        if prices[i] == max(window):
            pivots.append((i, float(prices[i])))
    return pivots


def find_pivot_lows(prices, order=5):
    pivots = []
    for i in range(order, len(prices) - order):
        window = prices[i-order:i+order+1]
        if prices[i] == min(window):
            pivots.append((i, float(prices[i])))
    return pivots


def detect_patterns(df, window=60):
    recent   = df.tail(window).copy()
    dates    = recent.index.tolist()
    close    = recent['Close'].values.astype(float)
    high     = recent['High'].values.astype(float)
    low      = recent['Low'].values.astype(float)
    open_    = recent['Open'].values.astype(float)
    n        = len(close)
    patterns = []

    if n < 20:
        return patterns

    p_highs = find_pivot_highs(close)
    p_lows  = find_pivot_lows(close)

    # DOUBLE TOP
    if len(p_highs) >= 2:
        h1_idx, h1_val = p_highs[-2]
        h2_idx, h2_val = p_highs[-1]
        similarity = abs(h1_val - h2_val) / h1_val
        if similarity < 0.03 and h2_idx > h1_idx + 5:
            between  = close[h1_idx:h2_idx]
            neckline = float(min(between))
            target   = neckline - (h1_val - neckline)
            patterns.append({
                'name'        : 'Double Top',
                'type'        : 'Reversal',
                'signal'      : 'BEARISH',
                'icon'        : '🔴',
                'reliability' : '73%',
                'description' : (
                    'Price tested the same resistance level twice and failed. '
                    'Forms an M-shape. Second peak shows sellers are stronger.'),
                'what_it_means': (
                    f'Resistance at PKR {h1_val:.2f}. '
                    f'Neckline at PKR {neckline:.2f}. '
                    f'Target if neckline breaks: PKR {target:.2f}.'),
                'source'      : 'Bulkowski (2005) — 73% bearish success rate',
                'positions'   : {
                    'peak1_date'   : dates[h1_idx],
                    'peak2_date'   : dates[h2_idx],
                    'peak1_price'  : h1_val,
                    'peak2_price'  : h2_val,
                    'resistance'   : max(h1_val, h2_val),
                    'neckline'     : neckline,
                    'target'       : target,
                    'stop_loss'    : max(h1_val, h2_val) * 1.02,
                    'support'      : neckline,
                    'pattern_start': dates[max(0, h1_idx-3)],
                    'pattern_end'  : dates[-1]
                }
            })

    # DOUBLE BOTTOM
    if len(p_lows) >= 2:
        l1_idx, l1_val = p_lows[-2]
        l2_idx, l2_val = p_lows[-1]
        similarity = abs(l1_val - l2_val) / l1_val
        if similarity < 0.03 and l2_idx > l1_idx + 5:
            between  = close[l1_idx:l2_idx]
            neckline = float(max(between))
            target   = neckline + (neckline - l1_val)
            patterns.append({
                'name'        : 'Double Bottom',
                'type'        : 'Reversal',
                'signal'      : 'BULLISH',
                'icon'        : '🟢',
                'reliability' : '78%',
                'description' : (
                    'Price tested the same support level twice and bounced. '
                    'Forms a W-shape. Buyers defended support twice.'),
                'what_it_means': (
                    f'Support at PKR {l1_val:.2f}. '
                    f'Neckline at PKR {neckline:.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Bulkowski (2005) — 78% bullish success rate',
                'positions'   : {
                    'trough1_date' : dates[l1_idx],
                    'trough2_date' : dates[l2_idx],
                    'trough1_price': l1_val,
                    'trough2_price': l2_val,
                    'support'      : min(l1_val, l2_val),
                    'neckline'     : neckline,
                    'target'       : target,
                    'stop_loss'    : min(l1_val, l2_val) * 0.98,
                    'resistance'   : neckline,
                    'pattern_start': dates[max(0, l1_idx-3)],
                    'pattern_end'  : dates[-1]
                }
            })

    # HEAD AND SHOULDERS
    if len(p_highs) >= 3:
        ls_idx,   ls_val   = p_highs[-3]
        head_idx, head_val = p_highs[-2]
        rs_idx,   rs_val   = p_highs[-1]
        left_ok  = head_val > ls_val * 1.02
        right_ok = head_val > rs_val * 1.02
        similar  = abs(ls_val - rs_val) / ls_val < 0.05
        if left_ok and right_ok and similar:
            neckline = float(min(close[ls_idx:rs_idx]))
            target   = neckline - (head_val - neckline)
            patterns.append({
                'name'        : 'Head and Shoulders',
                'type'        : 'Reversal',
                'signal'      : 'BEARISH',
                'icon'        : '🔴',
                'reliability' : '83%',
                'description' : (
                    'Three peaks — middle (head) is highest, '
                    'two sides (shoulders) at similar levels. '
                    'Most reliable bearish reversal pattern.'),
                'what_it_means': (
                    f'Head at PKR {head_val:.2f}. '
                    f'Neckline at PKR {neckline:.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Bulkowski (2005) — 83%. CMT Level 1.',
                'positions'   : {
                    'left_shoulder_date'  : dates[ls_idx],
                    'head_date'           : dates[head_idx],
                    'right_shoulder_date' : dates[rs_idx],
                    'left_shoulder_price' : ls_val,
                    'head_price'          : head_val,
                    'right_shoulder_price': rs_val,
                    'resistance'          : head_val,
                    'neckline'            : neckline,
                    'target'              : target,
                    'stop_loss'           : head_val * 1.02,
                    'support'             : neckline,
                    'pattern_start'       : dates[max(0, ls_idx-3)],
                    'pattern_end'         : dates[-1]
                }
            })

    # INVERSE HEAD AND SHOULDERS
    if len(p_lows) >= 3:
        ls_idx,   ls_val   = p_lows[-3]
        head_idx, head_val = p_lows[-2]
        rs_idx,   rs_val   = p_lows[-1]
        left_ok  = head_val < ls_val * 0.98
        right_ok = head_val < rs_val * 0.98
        similar  = abs(ls_val - rs_val) / ls_val < 0.05
        if left_ok and right_ok and similar:
            neckline = float(max(close[ls_idx:rs_idx]))
            target   = neckline + (neckline - head_val)
            patterns.append({
                'name'        : 'Inverse Head and Shoulders',
                'type'        : 'Reversal',
                'signal'      : 'BULLISH',
                'icon'        : '🟢',
                'reliability' : '79%',
                'description' : (
                    'Three troughs — middle (head) is lowest. '
                    'Downtrend is exhausted. Strong reversal signal.'),
                'what_it_means': (
                    f'Head at PKR {head_val:.2f}. '
                    f'Neckline at PKR {neckline:.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Bulkowski (2005) — 79% bullish',
                'positions'   : {
                    'left_shoulder_date'  : dates[ls_idx],
                    'head_date'           : dates[head_idx],
                    'right_shoulder_date' : dates[rs_idx],
                    'left_shoulder_price' : ls_val,
                    'head_price'          : head_val,
                    'right_shoulder_price': rs_val,
                    'support'             : head_val,
                    'neckline'            : neckline,
                    'target'              : target,
                    'stop_loss'           : head_val * 0.98,
                    'resistance'          : neckline,
                    'pattern_start'       : dates[max(0, ls_idx-3)],
                    'pattern_end'         : dates[-1]
                }
            })

    # ASCENDING TRIANGLE
    if len(p_highs) >= 2 and len(p_lows) >= 2:
        rh = [v for _, v in p_highs[-3:]]
        rl = [v for _, v in p_lows[-3:]]
        flat_top    = len(rh) >= 2 and (max(rh)-min(rh))/max(rh) < 0.02
        rising_lows = (len(rl) >= 2 and
                       all(rl[i] < rl[i+1] for i in range(len(rl)-1)))
        if flat_top and rising_lows:
            resistance = max(rh)
            support    = min(rl)
            target     = resistance + (resistance - support)
            patterns.append({
                'name'        : 'Ascending Triangle',
                'type'        : 'Continuation',
                'signal'      : 'BULLISH',
                'icon'        : '🟢',
                'reliability' : '72%',
                'description' : (
                    'Flat resistance + rising support. '
                    'Buyers stepping in at higher prices. '
                    'Breakout above resistance expected.'),
                'what_it_means': (
                    f'Resistance: PKR {resistance:.2f}. '
                    f'Target: PKR {target:.2f}. '
                    f'Stop: PKR {support:.2f}.'),
                'source'      : 'StockCharts ChartSchool. Bulkowski 72%.',
                'positions'   : {
                    'resistance'   : resistance,
                    'support'      : support,
                    'target'       : target,
                    'stop_loss'    : support * 0.98,
                    'neckline'     : resistance,
                    'pattern_start': dates[max(0, n-30)],
                    'pattern_end'  : dates[-1]
                }
            })

    # DESCENDING TRIANGLE
    if len(p_highs) >= 2 and len(p_lows) >= 2:
        rh = [v for _, v in p_highs[-3:]]
        rl = [v for _, v in p_lows[-3:]]
        flat_bottom   = len(rl) >= 2 and (max(rl)-min(rl))/max(rl) < 0.02
        falling_highs = (len(rh) >= 2 and
                         all(rh[i] > rh[i+1] for i in range(len(rh)-1)))
        if flat_bottom and falling_highs:
            support    = min(rl)
            resistance = max(rh)
            target     = support - (resistance - support)
            patterns.append({
                'name'        : 'Descending Triangle',
                'type'        : 'Continuation',
                'signal'      : 'BEARISH',
                'icon'        : '🔴',
                'reliability' : '72%',
                'description' : (
                    'Flat support + falling resistance. '
                    'Sellers entering at lower prices. '
                    'Breakdown below support expected.'),
                'what_it_means': (
                    f'Support: PKR {support:.2f}. '
                    f'Target: PKR {target:.2f}. '
                    f'Stop: PKR {resistance:.2f}.'),
                'source'      : 'StockCharts ChartSchool. Bulkowski 72%.',
                'positions'   : {
                    'resistance'   : resistance,
                    'support'      : support,
                    'target'       : target,
                    'stop_loss'    : resistance * 1.02,
                    'neckline'     : support,
                    'pattern_start': dates[max(0, n-30)],
                    'pattern_end'  : dates[-1]
                }
            })

    # BULLISH FLAG
    if n >= 20:
        pole_c = close[-20:-10]
        flag_c = close[-10:]
        pole_rise = (pole_c[-1] - pole_c[0]) / pole_c[0]
        flag_move = (flag_c[-1] - flag_c[0]) / flag_c[0]
        if pole_rise > 0.05 and -0.04 < flag_move < 0.00:
            pole_height = pole_c[-1] - pole_c[0]
            target      = float(close[-1]) + pole_height
            patterns.append({
                'name'        : 'Bullish Flag',
                'type'        : 'Continuation',
                'signal'      : 'BULLISH',
                'icon'        : '🟢',
                'reliability' : '67%',
                'description' : (
                    'Sharp rise (flagpole) then slight pullback (flag). '
                    'Bulls resting before next move up.'),
                'what_it_means': (
                    f'Pole high: PKR {float(max(pole_c)):.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Bulkowski (2005) — 67% upward breakout.',
                'positions'   : {
                    'flag_start'   : dates[-10],
                    'flag_end'     : dates[-1],
                    'pole_high'    : float(max(pole_c)),
                    'flag_low'     : float(min(flag_c)),
                    'resistance'   : float(max(pole_c)),
                    'support'      : float(min(flag_c)),
                    'target'       : target,
                    'stop_loss'    : float(min(flag_c)) * 0.97,
                    'neckline'     : float(max(pole_c)),
                    'pattern_start': dates[-20],
                    'pattern_end'  : dates[-1]
                }
            })

    # BEARISH FLAG
    if n >= 20:
        pole_c = close[-20:-10]
        flag_c = close[-10:]
        pole_fall = (pole_c[-1] - pole_c[0]) / pole_c[0]
        flag_rise = (flag_c[-1] - flag_c[0]) / flag_c[0]
        if pole_fall < -0.05 and 0.00 < flag_rise < 0.04:
            pole_drop = pole_c[0] - pole_c[-1]
            target    = float(close[-1]) - pole_drop
            patterns.append({
                'name'        : 'Bearish Flag',
                'type'        : 'Continuation',
                'signal'      : 'BEARISH',
                'icon'        : '🔴',
                'reliability' : '67%',
                'description' : (
                    'Sharp fall (flagpole) then slight bounce (flag). '
                    'Bears resting before next move down.'),
                'what_it_means': (
                    f'Pole low: PKR {float(min(pole_c)):.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Bulkowski (2005) — 67% downward breakout.',
                'positions'   : {
                    'flag_start'   : dates[-10],
                    'flag_end'     : dates[-1],
                    'pole_low'     : float(min(pole_c)),
                    'flag_high'    : float(max(flag_c)),
                    'resistance'   : float(max(flag_c)),
                    'support'      : float(min(pole_c)),
                    'target'       : target,
                    'stop_loss'    : float(max(flag_c)) * 1.03,
                    'neckline'     : float(min(pole_c)),
                    'pattern_start': dates[-20],
                    'pattern_end'  : dates[-1]
                }
            })

    # CANDLESTICK PATTERNS
    if n >= 2:
        lo  = float(open_[-1])
        lc  = float(close[-1])
        lh  = float(high[-1])
        ll  = float(low[-1])
        bdy = abs(lc - lo)
        rng = lh - ll
        lwr = min(lo, lc) - ll
        upr = lh - max(lo, lc)

        # HAMMER
        if rng > 0 and bdy < rng*0.30 and lwr > rng*0.60 and upr < rng*0.10:
            target    = lc + (lc - ll) * 2
            stop_loss = ll * 0.99
            patterns.append({
                'name'        : 'Hammer',
                'type'        : 'Reversal',
                'signal'      : 'BULLISH',
                'icon'        : '🟢',
                'reliability' : '60%',
                'description' : (
                    'Small body with long lower wick. '
                    'Price fell but buyers pushed it back up. '
                    'Strong rejection of lower prices.'),
                'what_it_means': (
                    f'Rejection at PKR {ll:.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Nison (1991) — Japanese Candlestick Charting',
                'positions'   : {
                    'candle_high'  : lh,
                    'candle_low'   : ll,
                    'candle_open'  : lo,
                    'candle_close' : lc,
                    'support'      : ll,
                    'resistance'   : lh,
                    'target'       : target,
                    'stop_loss'    : stop_loss,
                    'neckline'     : lc,
                    'pattern_start': dates[-5],
                    'pattern_end'  : dates[-1]
                }
            })

        # SHOOTING STAR
        elif rng > 0 and bdy < rng*0.30 and upr > rng*0.60 and lwr < rng*0.10:
            target    = lc - (lh - lc) * 2
            stop_loss = lh * 1.01
            patterns.append({
                'name'        : 'Shooting Star',
                'type'        : 'Reversal',
                'signal'      : 'BEARISH',
                'icon'        : '🔴',
                'reliability' : '59%',
                'description' : (
                    'Small body with long upper wick. '
                    'Price rose but sellers pushed it back down. '
                    'Strong rejection of higher prices.'),
                'what_it_means': (
                    f'Rejection at PKR {lh:.2f}. '
                    f'Target: PKR {target:.2f}.'),
                'source'      : 'Nison (1991) — Japanese Candlestick Charting',
                'positions'   : {
                    'candle_high'  : lh,
                    'candle_low'   : ll,
                    'candle_open'  : lo,
                    'candle_close' : lc,
                    'support'      : ll,
                    'resistance'   : lh,
                    'target'       : target,
                    'stop_loss'    : stop_loss,
                    'neckline'     : lc,
                    'pattern_start': dates[-5],
                    'pattern_end'  : dates[-1]
                }
            })

        # DOJI
        elif rng > 0 and bdy < rng * 0.05:
            patterns.append({
                'name'        : 'Doji',
                'type'        : 'Indecision',
                'signal'      : 'NEUTRAL',
                'icon'        : '🟡',
                'reliability' : '55%',
                'description' : (
                    'Open equals close. Neither side won. '
                    'Market is at a turning point.'),
                'what_it_means': (
                    f'Price at PKR {lc:.2f}. '
                    'Watch next candle for direction confirmation.'),
                'source'      : 'Nison (1991) — Japanese Candlestick Charting',
                'positions'   : {
                    'candle_high'  : lh,
                    'candle_low'   : ll,
                    'candle_open'  : lo,
                    'candle_close' : lc,
                    'support'      : ll,
                    'resistance'   : lh,
                    'target'       : lc,
                    'stop_loss'    : ll * 0.98,
                    'neckline'     : lc,
                    'pattern_start': dates[-5],
                    'pattern_end'  : dates[-1]
                }
            })

        # BULLISH ENGULFING
        if n >= 2:
            po = float(open_[-2])
            pc = float(close[-2])
            if pc < po and lc > lo and lo < pc and lc > po:
                target    = lc + (lc - lo) * 1.5
                stop_loss = ll * 0.99
                patterns.append({
                    'name'        : 'Bullish Engulfing',
                    'type'        : 'Reversal',
                    'signal'      : 'BULLISH',
                    'icon'        : '🟢',
                    'reliability' : '63%',
                    'description' : (
                        'Large green candle swallows previous red candle. '
                        'Buyers overwhelmed sellers. Strong shift.'),
                    'what_it_means': (
                        f'Entry PKR {lc:.2f}. '
                        f'Target: PKR {target:.2f}. '
                        f'Stop: PKR {stop_loss:.2f}.'),
                    'source'      : 'Nison (1991). CMT Association.',
                    'positions'   : {
                        'candle_high'  : lh,
                        'candle_low'   : ll,
                        'support'      : ll,
                        'resistance'   : lh,
                        'target'       : target,
                        'stop_loss'    : stop_loss,
                        'neckline'     : lc,
                        'pattern_start': dates[-5],
                        'pattern_end'  : dates[-1]
                    }
                })
            elif pc > po and lc < lo and lo > pc and lc < po:
                target    = lc - (lo - lc) * 1.5
                stop_loss = lh * 1.01
                patterns.append({
                    'name'        : 'Bearish Engulfing',
                    'type'        : 'Reversal',
                    'signal'      : 'BEARISH',
                    'icon'        : '🔴',
                    'reliability' : '63%',
                    'description' : (
                        'Large red candle swallows previous green candle. '
                        'Sellers overwhelmed buyers. Strong shift.'),
                    'what_it_means': (
                        f'Entry PKR {lc:.2f}. '
                        f'Target: PKR {target:.2f}. '
                        f'Stop: PKR {stop_loss:.2f}.'),
                    'source'      : 'Nison (1991). CMT Association.',
                    'positions'   : {
                        'candle_high'  : lh,
                        'candle_low'   : ll,
                        'support'      : ll,
                        'resistance'   : lh,
                        'target'       : target,
                        'stop_loss'    : stop_loss,
                        'neckline'     : lc,
                        'pattern_start': dates[-5],
                        'pattern_end'  : dates[-1]
                    }
                })

    return patterns


def get_pattern_summary(patterns):
    if not patterns:
        return {
            'overall_signal': 'NEUTRAL',
            'bullish_count' : 0,
            'bearish_count' : 0,
            'neutral_count' : 0,
            'summary_text'  : 'No significant patterns detected.'
        }
    bullish = [p for p in patterns if p['signal'] == 'BULLISH']
    bearish = [p for p in patterns if p['signal'] == 'BEARISH']
    neutral = [p for p in patterns if p['signal'] == 'NEUTRAL']
    overall = ('BULLISH' if len(bullish) > len(bearish)
               else 'BEARISH' if len(bearish) > len(bullish)
               else 'NEUTRAL')
    names   = [p['name'] for p in patterns]
    summary = (f"Detected {len(patterns)} pattern(s): "
               f"{', '.join(names)}. "
               f"Bullish: {len(bullish)}. "
               f"Bearish: {len(bearish)}.")
    return {
        'overall_signal': overall,
        'bullish_count' : len(bullish),
        'bearish_count' : len(bearish),
        'neutral_count' : len(neutral),
        'summary_text'  : summary
    }