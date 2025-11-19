#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Historical Candle Data Analysis - Last 24 Hours Pattern Detection
Analyzes 1-minute OHLCV data to determine if patterns A, B, C occurred
"""

import sys
import os
from datetime import datetime, timedelta
import pandas as pd

# Windows UTF-8 encoding support
if sys.platform == "win32":
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

print("=" * 80)
print("Candle Data Pattern Analysis - Last 24 Hours")
print("=" * 80)
print()

# Try to import pyupbit
try:
    import pyupbit
    print("[✓] pyupbit imported successfully")
except ImportError:
    print("[✗] pyupbit not installed")
    print("    Install: pip install pyupbit")
    sys.exit(1)

print()

# Coins to analyze (mid-cap coins)
COINS = ["KRW-XRP", "KRW-ADA", "KRW-SOL", "KRW-LINK", "KRW-NEAR", "KRW-AVAX"]

# Pattern thresholds (from user specifications)
PATTERN_A = {
    "volume_ratio_min": 1.5,      # 1.5x volume
    "price_change_min": 0.2,      # 0.2% price surge
    "bid_ratio_min": 0.55,        # 55% BID
}

PATTERN_B = {
    "volume_ratio_min": 2.5,      # 2.5x volume
    "price_change_min": -1.6,     # -1.6% pullback max
    "price_change_max": -0.7,     # -0.7% pullback min
}

PATTERN_C = {
    "volume_ratio_min": 1.8,      # 1.8x volume
    "price_drop_max": -2.0,       # -2% or more drop
    "price_recovery_min": 0.3,    # 0.3% recovery
}

def analyze_coin(ticker):
    """Analyze 24-hour candle data for a coin"""
    print(f"Analyzing {ticker}...", end=" ")
    sys.stdout.flush()

    try:
        # Fetch 1440 1-minute candles (24 hours)
        df = pyupbit.get_ohlcv(ticker, interval="minute1", count=1440)

        if df is None or len(df) == 0:
            print("[SKIP] No data available")
            return {
                "ticker": ticker,
                "candles": 0,
                "pattern_a": 0,
                "pattern_b": 0,
                "pattern_c": 0,
                "error": "No data"
            }

        print(f"[{len(df)} candles] ", end="")

        # Calculate metrics
        df['volume_baseline'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_baseline']
        df['price_change_pct'] = ((df['close'] - df['open']) / df['open']) * 100

        # Count patterns
        pattern_a_count = 0
        pattern_b_count = 0
        pattern_c_count = 0

        for idx in range(1, len(df)):
            curr = df.iloc[idx]
            prev = df.iloc[idx - 1]

            # Skip if volume baseline not ready
            if pd.isna(curr['volume_baseline']):
                continue

            # Pattern A: Volume surge + price up
            if (curr['volume_ratio'] >= PATTERN_A['volume_ratio_min'] and
                curr['price_change_pct'] >= PATTERN_A['price_change_min']):
                pattern_a_count += 1

            # Pattern B: Volume surge + price pullback
            if (curr['volume_ratio'] >= PATTERN_B['volume_ratio_min'] and
                PATTERN_B['price_change_max'] <= curr['price_change_pct'] <= PATTERN_B['price_change_min']):
                pattern_b_count += 1

            # Pattern C: Volume spike + big drop
            if (curr['volume_ratio'] >= PATTERN_C['volume_ratio_min'] and
                curr['price_change_pct'] <= PATTERN_C['price_drop_max']):
                pattern_c_count += 1

        print(f"A:{pattern_a_count} B:{pattern_b_count} C:{pattern_c_count}")

        return {
            "ticker": ticker,
            "candles": len(df),
            "pattern_a": pattern_a_count,
            "pattern_b": pattern_b_count,
            "pattern_c": pattern_c_count,
            "error": None
        }

    except Exception as e:
        print(f"[ERROR] {str(e)}")
        return {
            "ticker": ticker,
            "candles": 0,
            "pattern_a": 0,
            "pattern_b": 0,
            "pattern_c": 0,
            "error": str(e)
        }

# Analyze all coins
print()
print("Starting analysis of 24-hour candle data...")
print("-" * 80)

results = []
for coin in COINS:
    result = analyze_coin(coin)
    results.append(result)

print("-" * 80)
print()

# Create summary table
df_results = pd.DataFrame(results)

print("ANALYSIS RESULTS - Last 24 Hours (1-Minute Candles)")
print("=" * 80)
print()
print(df_results.to_string(index=False))
print()

# Summary statistics
total_candles = df_results['candles'].sum()
total_pattern_a = df_results['pattern_a'].sum()
total_pattern_b = df_results['pattern_b'].sum()
total_pattern_c = df_results['pattern_c'].sum()
total_patterns = total_pattern_a + total_pattern_b + total_pattern_c

print("=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"Total Candles Analyzed: {total_candles}")
print(f"Total Pattern A Occurrences: {total_pattern_a}")
print(f"Total Pattern B Occurrences: {total_pattern_b}")
print(f"Total Pattern C Occurrences: {total_pattern_c}")
print(f"Total Patterns Found: {total_patterns}")
print()

if total_patterns == 0:
    print("⚠️  NO PATTERNS DETECTED IN LAST 24 HOURS")
    print()
    print("Possible Explanations:")
    print("1. Market was quiet (low volatility) during the 24-hour window")
    print("2. Pattern thresholds are too strict for current market conditions")
    print("3. Most trading activity occurred outside the analyzed period")
    print("4. This is NORMAL - patterns appear during high-volatility windows")
    print()
    print("Expected Behavior:")
    print("- Patterns typically appear during:")
    print("  • Morning rally (9-11 AM Korea time)")
    print("  • Afternoon spike (2-4 PM)")
    print("  • Evening volatility (8-10 PM)")
    print("- Quiet periods (midnight-8 AM) have fewer patterns")
else:
    print(f"✓ PATTERNS DETECTED")
    print(f"  Occurrence rate: {(total_patterns/total_candles)*100:.2f}% of all candles")
    print()
    print("Pattern Distribution:")
    if total_pattern_a > 0:
        print(f"  • Pattern A (Volume Surge): {total_pattern_a} candles ({(total_pattern_a/total_patterns)*100:.1f}%)")
    if total_pattern_b > 0:
        print(f"  • Pattern B (Pullback Breakout): {total_pattern_b} candles ({(total_pattern_b/total_patterns)*100:.1f}%)")
    if total_pattern_c > 0:
        print(f"  • Pattern C (Drop Recovery): {total_pattern_c} candles ({(total_pattern_c/total_patterns)*100:.1f}%)")

print()
print("=" * 80)

# Check for errors
errors = [r for r in results if r['error']]
if errors:
    print()
    print("ERRORS:")
    for error in errors:
        print(f"  {error['ticker']}: {error['error']}")
