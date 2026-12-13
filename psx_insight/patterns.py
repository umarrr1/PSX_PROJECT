"""Rule-based chart-pattern detection (Double Top/Bottom, Head and Shoulders,
Triangles, Flags and single-candle patterns).

Note: the success rates attached to each pattern are figures
REPORTED IN THE LITERATURE (mostly Bulkowski, 2005, on US stocks). They were
not measured on PSX data by this project, and the dashboard labels them that
way. Pattern levels (target, invalidation) are geometric measurements, not
trading recommendations.

Look-ahead: a pivot is confirmed only when `order` days have passed after
it, so every pattern uses only prices that are already known.
"""


def find_pivot_highs(prices, order=5):
    pivots = []
    for i in range(order, len(prices) - order):
        window = prices[i - order : i + order + 1]
        # a flat top (equal highs on neighbouring days) counts as ONE pivot
        if prices[i] == max(window) and not (pivots and i - pivots[-1][0] <= order):
            pivots.append((i, float(prices[i])))
    return pivots


def find_pivot_lows(prices, order=5):
    pivots = []
    for i in range(order, len(prices) - order):
        window = prices[i - order : i + order + 1]
        # a flat bottom counts as ONE pivot
        if prices[i] == min(window) and not (pivots and i - pivots[-1][0] <= order):
            pivots.append((i, float(prices[i])))
    return pivots


def detect_patterns(df, window=60):
    """Scan the last `window` days of OHLC data and return a list of detected
    patterns. Each entry has a name, type, signal, a literature success rate,
    a plain-language description and the price levels used for the chart."""
    recent = df.tail(window).copy()
    dates = recent.index.tolist()
    close = recent['Close'].values.astype(float)
    high_arr = recent['High'].values.astype(float)
    low_arr = recent['Low'].values.astype(float)
    open_arr = recent['Open'].values.astype(float)
    n = len(close)
    patterns = []
    if n < 20:
        return patterns

    p_highs = find_pivot_highs(close)
    p_lows = find_pivot_lows(close)

    # DOUBLE TOP
    if len(p_highs) >= 2:
        h1_idx, h1_val = p_highs[-2]
        h2_idx, h2_val = p_highs[-1]
        if abs(h1_val - h2_val) / h1_val < 0.03 and h2_idx > h1_idx + 5:
            neckline = float(min(close[h1_idx:h2_idx]))
            target = neckline - (h1_val - neckline)
            patterns.append(
                {
                    'name': 'Double Top',
                    'type': 'Reversal',
                    'signal': 'BEARISH',
                    'icon': '🔴',
                    'literature_rate': '73%',
                    'description': 'Price tested resistance twice and failed, forming an M shape. '
                    'Sellers overwhelmed buyers.',
                    'what_it_means': (
                        f'Resistance PKR {h1_val:.2f}. Neckline PKR {neckline:.2f}. Target PKR {target:.2f}.'
                    ),
                    'source': 'Bulkowski (2005) — 73% bearish success rate',
                    'positions': {
                        'peak1_date': dates[h1_idx],
                        'peak2_date': dates[h2_idx],
                        'peak1_price': h1_val,
                        'peak2_price': h2_val,
                        'resistance': max(h1_val, h2_val),
                        'neckline': neckline,
                        'target': target,
                        'stop_loss': max(h1_val, h2_val) * 1.02,
                        'support': neckline,
                        'pattern_start': dates[max(0, h1_idx - 3)],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # DOUBLE BOTTOM
    if len(p_lows) >= 2:
        l1_idx, l1_val = p_lows[-2]
        l2_idx, l2_val = p_lows[-1]
        if abs(l1_val - l2_val) / l1_val < 0.03 and l2_idx > l1_idx + 5:
            neckline = float(max(close[l1_idx:l2_idx]))
            target = neckline + (neckline - l1_val)
            patterns.append(
                {
                    'name': 'Double Bottom',
                    'type': 'Reversal',
                    'signal': 'BULLISH',
                    'icon': '🟢',
                    'literature_rate': '78%',
                    'description': 'Price tested support twice and bounced. Forms W-shape. Buyers defended support.',
                    'what_it_means': f'Support PKR {l1_val:.2f}. Neckline PKR {neckline:.2f}. Target PKR {target:.2f}.',
                    'source': 'Bulkowski (2005) — 78% bullish success rate',
                    'positions': {
                        'trough1_date': dates[l1_idx],
                        'trough2_date': dates[l2_idx],
                        'trough1_price': l1_val,
                        'trough2_price': l2_val,
                        'support': min(l1_val, l2_val),
                        'neckline': neckline,
                        'target': target,
                        'stop_loss': min(l1_val, l2_val) * 0.98,
                        'resistance': neckline,
                        'pattern_start': dates[max(0, l1_idx - 3)],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # HEAD AND SHOULDERS
    if len(p_highs) >= 3:
        ls_idx, ls_val = p_highs[-3]
        hd_idx, hd_val = p_highs[-2]
        rs_idx, rs_val = p_highs[-1]
        if hd_val > ls_val * 1.02 and hd_val > rs_val * 1.02 and abs(ls_val - rs_val) / ls_val < 0.05:
            neckline = float(min(close[ls_idx:rs_idx]))
            target = neckline - (hd_val - neckline)
            patterns.append(
                {
                    'name': 'Head and Shoulders',
                    'type': 'Reversal',
                    'signal': 'BEARISH',
                    'icon': '🔴',
                    'literature_rate': '83%',
                    'description': 'Three peaks — middle highest. Most reliable bearish reversal. Uptrend exhausted.',
                    'what_it_means': f'Head PKR {hd_val:.2f}. Neckline PKR {neckline:.2f}. Target PKR {target:.2f}.',
                    'source': 'Bulkowski (2005) — 83%. CMT Level 1 Curriculum.',
                    'positions': {
                        'left_shoulder_date': dates[ls_idx],
                        'head_date': dates[hd_idx],
                        'right_shoulder_date': dates[rs_idx],
                        'left_shoulder_price': ls_val,
                        'head_price': hd_val,
                        'right_shoulder_price': rs_val,
                        'resistance': hd_val,
                        'neckline': neckline,
                        'target': target,
                        'stop_loss': hd_val * 1.02,
                        'support': neckline,
                        'pattern_start': dates[max(0, ls_idx - 3)],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # INVERSE HEAD AND SHOULDERS
    if len(p_lows) >= 3:
        ls_idx, ls_val = p_lows[-3]
        hd_idx, hd_val = p_lows[-2]
        rs_idx, rs_val = p_lows[-1]
        if hd_val < ls_val * 0.98 and hd_val < rs_val * 0.98 and abs(ls_val - rs_val) / ls_val < 0.05:
            neckline = float(max(close[ls_idx:rs_idx]))
            target = neckline + (neckline - hd_val)
            patterns.append(
                {
                    'name': 'Inverse Head and Shoulders',
                    'type': 'Reversal',
                    'signal': 'BULLISH',
                    'icon': '🟢',
                    'literature_rate': '79%',
                    'description': 'Three troughs — middle lowest. Downtrend exhausted. Strong bullish reversal.',
                    'what_it_means': f'Head PKR {hd_val:.2f}. Neckline PKR {neckline:.2f}. Target PKR {target:.2f}.',
                    'source': 'Bulkowski (2005) — 79% bullish success rate',
                    'positions': {
                        'left_shoulder_date': dates[ls_idx],
                        'head_date': dates[hd_idx],
                        'right_shoulder_date': dates[rs_idx],
                        'left_shoulder_price': ls_val,
                        'head_price': hd_val,
                        'right_shoulder_price': rs_val,
                        'support': hd_val,
                        'neckline': neckline,
                        'target': target,
                        'stop_loss': hd_val * 0.98,
                        'resistance': neckline,
                        'pattern_start': dates[max(0, ls_idx - 3)],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # ASCENDING TRIANGLE
    if len(p_highs) >= 2 and len(p_lows) >= 2:
        rh = [v for _, v in p_highs[-3:]]
        rl = [v for _, v in p_lows[-3:]]
        if (
            len(rh) >= 2
            and (max(rh) - min(rh)) / max(rh) < 0.02
            and len(rl) >= 2
            and all(rl[i] < rl[i + 1] for i in range(len(rl) - 1))
        ):
            res = max(rh)
            sup = min(rl)
            tgt = res + (res - sup)
            patterns.append(
                {
                    'name': 'Ascending Triangle',
                    'type': 'Continuation',
                    'signal': 'BULLISH',
                    'icon': '🟢',
                    'literature_rate': '72%',
                    'description': 'Flat resistance + rising support: buyers stepping in at higher prices. '
                    'Textbooks expect a breakout upward.',
                    'what_it_means': f'Resistance PKR {res:.2f}. Target PKR {tgt:.2f}. Stop PKR {sup:.2f}.',
                    'source': 'StockCharts ChartSchool. Bulkowski 72%.',
                    'positions': {
                        'resistance': res,
                        'support': sup,
                        'target': tgt,
                        'stop_loss': sup * 0.98,
                        'neckline': res,
                        'pattern_start': dates[max(0, n - 30)],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # DESCENDING TRIANGLE
    if len(p_highs) >= 2 and len(p_lows) >= 2:
        rh = [v for _, v in p_highs[-3:]]
        rl = [v for _, v in p_lows[-3:]]
        if (
            len(rl) >= 2
            and (max(rl) - min(rl)) / max(rl) < 0.02
            and len(rh) >= 2
            and all(rh[i] > rh[i + 1] for i in range(len(rh) - 1))
        ):
            sup = min(rl)
            res = max(rh)
            tgt = sup - (res - sup)
            patterns.append(
                {
                    'name': 'Descending Triangle',
                    'type': 'Continuation',
                    'signal': 'BEARISH',
                    'icon': '🔴',
                    'literature_rate': '72%',
                    'description': 'Flat support + falling resistance: sellers entering at lower prices. '
                    'Textbooks expect a breakdown.',
                    'what_it_means': f'Support PKR {sup:.2f}. Target PKR {tgt:.2f}. Stop PKR {res:.2f}.',
                    'source': 'StockCharts ChartSchool. Bulkowski 72%.',
                    'positions': {
                        'resistance': res,
                        'support': sup,
                        'target': tgt,
                        'stop_loss': res * 1.02,
                        'neckline': sup,
                        'pattern_start': dates[max(0, n - 30)],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # BULLISH FLAG
    if n >= 20:
        pc = close[-20:-10]
        fc = close[-10:]
        pole_rise = (pc[-1] - pc[0]) / pc[0] if pc[0] > 0 else 0
        flag_move = (fc[-1] - fc[0]) / fc[0] if fc[0] > 0 else 0
        if pole_rise > 0.05 and -0.04 < flag_move < 0.00:
            tgt = float(close[-1]) + (pc[-1] - pc[0])
            patterns.append(
                {
                    'name': 'Bullish Flag',
                    'type': 'Continuation',
                    'signal': 'BULLISH',
                    'icon': '🟢',
                    'literature_rate': '67%',
                    'description': 'Sharp rise then slight pullback. Bulls resting before next move up.',
                    'what_it_means': f'Pole high PKR {float(max(pc)):.2f}. Target PKR {tgt:.2f}.',
                    'source': 'Bulkowski (2005) — 67% upward breakout.',
                    'positions': {
                        'flag_start': dates[-10],
                        'flag_end': dates[-1],
                        'resistance': float(max(pc)),
                        'support': float(min(fc)),
                        'target': tgt,
                        'stop_loss': float(min(fc)) * 0.97,
                        'neckline': float(max(pc)),
                        'pattern_start': dates[-20],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # BEARISH FLAG
    if n >= 20:
        pc = close[-20:-10]
        fc = close[-10:]
        pole_fall = (pc[-1] - pc[0]) / pc[0] if pc[0] > 0 else 0
        flag_rise = (fc[-1] - fc[0]) / fc[0] if fc[0] > 0 else 0
        if pole_fall < -0.05 and 0.00 < flag_rise < 0.04:
            tgt = float(close[-1]) - (pc[0] - pc[-1])
            patterns.append(
                {
                    'name': 'Bearish Flag',
                    'type': 'Continuation',
                    'signal': 'BEARISH',
                    'icon': '🔴',
                    'literature_rate': '67%',
                    'description': 'Sharp fall then slight bounce. Bears resting before next move down.',
                    'what_it_means': f'Pole low PKR {float(min(pc)):.2f}. Target PKR {tgt:.2f}.',
                    'source': 'Bulkowski (2005) — 67% downward breakout.',
                    'positions': {
                        'flag_start': dates[-10],
                        'flag_end': dates[-1],
                        'resistance': float(max(fc)),
                        'support': float(min(pc)),
                        'target': tgt,
                        'stop_loss': float(max(fc)) * 1.03,
                        'neckline': float(min(pc)),
                        'pattern_start': dates[-20],
                        'pattern_end': dates[-1],
                    },
                }
            )

    # CANDLESTICK PATTERNS
    if n >= 2:
        lo = float(open_arr[-1])
        lc = float(close[-1])
        lh = float(high_arr[-1])
        ll = float(low_arr[-1])
        bdy = abs(lc - lo)
        rng = lh - ll
        lwr = min(lo, lc) - ll
        upr = lh - max(lo, lc)

        if rng > 0 and bdy < rng * 0.30 and lwr > rng * 0.60 and upr < rng * 0.10:
            patterns.append(
                {
                    'name': 'Hammer',
                    'type': 'Reversal',
                    'signal': 'BULLISH',
                    'icon': '🟢',
                    'literature_rate': '60%',
                    'description': 'Small body, long lower wick. Sellers tried to push down but buyers won.',
                    'what_it_means': f'Rejection at PKR {ll:.2f}. Target PKR {lc + (lc - ll) * 2:.2f}.',
                    'source': 'Nison (1991) — Japanese Candlestick Charting',
                    'positions': {
                        'resistance': lh,
                        'support': ll,
                        'neckline': lc,
                        'target': lc + (lc - ll) * 2,
                        'stop_loss': ll * 0.99,
                        'pattern_start': dates[-5],
                        'pattern_end': dates[-1],
                    },
                }
            )
        elif rng > 0 and bdy < rng * 0.30 and upr > rng * 0.60 and lwr < rng * 0.10:
            patterns.append(
                {
                    'name': 'Shooting Star',
                    'type': 'Reversal',
                    'signal': 'BEARISH',
                    'icon': '🔴',
                    'literature_rate': '59%',
                    'description': 'Small body, long upper wick. Buyers tried to push up but sellers won.',
                    'what_it_means': f'Rejection at PKR {lh:.2f}. Target PKR {lc - (lh - lc) * 2:.2f}.',
                    'source': 'Nison (1991) — Japanese Candlestick Charting',
                    'positions': {
                        'resistance': lh,
                        'support': ll,
                        'neckline': lc,
                        'target': lc - (lh - lc) * 2,
                        'stop_loss': lh * 1.01,
                        'pattern_start': dates[-5],
                        'pattern_end': dates[-1],
                    },
                }
            )
        elif rng > 0 and bdy < rng * 0.05:
            patterns.append(
                {
                    'name': 'Doji',
                    'type': 'Indecision',
                    'signal': 'NEUTRAL',
                    'icon': '🟡',
                    'literature_rate': '55%',
                    'description': 'Open equals close. Neither buyers nor sellers won. Market at turning point.',
                    'what_it_means': f'Price PKR {lc:.2f}. Watch next candle for direction.',
                    'source': 'Nison (1991) — Japanese Candlestick Charting',
                    'positions': {
                        'resistance': lh,
                        'support': ll,
                        'neckline': lc,
                        'target': lc,
                        'stop_loss': ll * 0.98,
                        'pattern_start': dates[-5],
                        'pattern_end': dates[-1],
                    },
                }
            )

        po = float(open_arr[-2])
        pc_ = float(close[-2])
        if pc_ < po and lc > lo and lo < pc_ and lc > po:
            patterns.append(
                {
                    'name': 'Bullish Engulfing',
                    'type': 'Reversal',
                    'signal': 'BULLISH',
                    'icon': '🟢',
                    'literature_rate': '63%',
                    'description': 'Large green candle swallows previous red. Buyers overwhelmed sellers.',
                    'what_it_means': f'Entry PKR {lc:.2f}. Target PKR {lc + (lc - lo) * 1.5:.2f}.',
                    'source': 'Nison (1991). CMT Association.',
                    'positions': {
                        'resistance': lh,
                        'support': ll,
                        'neckline': lc,
                        'target': lc + (lc - lo) * 1.5,
                        'stop_loss': ll * 0.99,
                        'pattern_start': dates[-5],
                        'pattern_end': dates[-1],
                    },
                }
            )
        elif pc_ > po and lc < lo and lo > pc_ and lc < po:
            patterns.append(
                {
                    'name': 'Bearish Engulfing',
                    'type': 'Reversal',
                    'signal': 'BEARISH',
                    'icon': '🔴',
                    'literature_rate': '63%',
                    'description': 'Large red candle swallows previous green. Sellers overwhelmed buyers.',
                    'what_it_means': f'Entry PKR {lc:.2f}. Target PKR {lc - (lo - lc) * 1.5:.2f}.',
                    'source': 'Nison (1991). CMT Association.',
                    'positions': {
                        'resistance': lh,
                        'support': ll,
                        'neckline': lc,
                        'target': lc - (lo - lc) * 1.5,
                        'stop_loss': lh * 1.01,
                        'pattern_start': dates[-5],
                        'pattern_end': dates[-1],
                    },
                }
            )

    return patterns


def get_pattern_summary(patterns):
    if not patterns:
        return {
            'overall_signal': 'NEUTRAL',
            'bullish_count': 0,
            'bearish_count': 0,
            'neutral_count': 0,
            'summary_text': 'No significant patterns detected.',
        }
    bull = [p for p in patterns if p['signal'] == 'BULLISH']
    bear = [p for p in patterns if p['signal'] == 'BEARISH']
    neut = [p for p in patterns if p['signal'] == 'NEUTRAL']
    overall = 'BULLISH' if len(bull) > len(bear) else 'BEARISH' if len(bear) > len(bull) else 'NEUTRAL'
    names = [p['name'] for p in patterns]
    return {
        'overall_signal': overall,
        'bullish_count': len(bull),
        'bearish_count': len(bear),
        'neutral_count': len(neut),
        'summary_text': (
            f"Detected {len(patterns)} pattern(s): {', '.join(names)}. Bullish:{len(bull)} Bearish:{len(bear)}."
        ),
    }
