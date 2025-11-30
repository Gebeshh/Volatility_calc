import requests
import pandas as pd
import numpy as np
from datetime import datetime
import schedule
import time
import threading
import os
import pytz
import sys
import argparse

import json

# Configuration
CONFIG_FILE = "config.json"
CSV_FILE = "volatility.csv"
MAX_STOCKS = 25

def load_config():
    """Load configuration from JSON file."""
    if not os.path.exists(CONFIG_FILE):
        raise FileNotFoundError(f"Configuration file {CONFIG_FILE} not found.")
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def save_config(config):
    """Save configuration to JSON file."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def calculate_volatility(prices):
    """Calculate annualized volatility from daily adjusted closing prices."""
    if len(prices) < 2:
        return None
    returns = np.log(prices[:-1] / prices[1:])  # Log returns
    daily_vol = np.std(returns, ddof=1)  # Sample standard deviation
    annual_vol = daily_vol * np.sqrt(252)  # Annualized
    return annual_vol * 100  # As percentage

def fetch_stock_data(symbol):
    """Fetch daily adjusted closing prices from Alpha Vantage."""
    try:
        config = load_config()
        api_url = config.get("api_url")
        api_key = config.get("api_key")
        
        if not api_url or not api_key:
            return None, "API URL or Key missing in config"

        url = api_url.format(symbol, api_key)
        response = requests.get(url, timeout=10)
        response.raise_for_status()  # Raise exception for HTTP errors
        data = response.json()
        
        if "Time Series (Daily)" not in data:
            error = data.get("Note", "Invalid ticker or API error")
            return None, error
        
        time_series = data["Time Series (Daily)"]
        df = pd.DataFrame.from_dict(time_series, orient="index")
        df.index = pd.to_datetime(df.index)
        if "5. adjusted close" in df.columns:
            df["adjusted_close"] = df["5. adjusted close"].astype(float)
        else:
            df["adjusted_close"] = df["4. close"].astype(float)
        
        # Get last 252 trading days (~1 year)
        df = df.sort_index().tail(252)
        prices = df["adjusted_close"].values
        
        if len(prices) < 2:
            return None, "Insufficient data for volatility calculation"
        
        return prices, None
    except (requests.RequestException, ValueError) as e:
        return None, f"Error fetching data: {str(e)}"

def update_csv(symbol, volatility):
    """Append volatility to CSV and manage stock limit."""
    current_date = datetime.now(pytz.timezone("US/Eastern")).strftime("%Y-%m-%d")
    new_entry = pd.DataFrame({"symbol": [symbol], "date": [current_date], "volatility": [volatility]})
    
    # Read existing CSV or create new
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        # Remove existing entry for this symbol
        df = df[df["symbol"] != symbol]
        # Append new entry
        df = pd.concat([df, new_entry], ignore_index=True)
        # Limit to MAX_STOCKS
        if len(df["symbol"].unique()) > MAX_STOCKS:
            oldest_symbol = df.groupby("symbol").first().sort_values("date").index[0]
            df = df[df["symbol"] != oldest_symbol]
    else:
        df = new_entry
    
    df.to_csv(CSV_FILE, index=False)

def daily_update():
    """Run daily volatility updates for all stocks in CSV."""
    if not os.path.exists(CSV_FILE):
        print("No stocks to update (CSV file not found)")
        # Even if CSV doesn't exist, we might have tickers in config to process
    
    try:
        config = load_config()
        active_tickers = config.get("tickers", {}).get("active", [])
    except Exception as e:
        print(f"Error loading config: {e}")
        return

    if not active_tickers:
        print("No active tickers to update.")
        return

    symbols = active_tickers
    
    for symbol in symbols:
        prices, error = fetch_stock_data(symbol)
        if prices is not None:
            volatility = calculate_volatility(prices)
            if volatility is not None:
                volatility = round(volatility, 2)
                update_csv(symbol, volatility)
                print(f"[{datetime.now(pytz.timezone('US/Eastern')).strftime('%Y-%m-%d %H:%M:%S')}] Updated volatility for {symbol}: {volatility}%")
            else:
                print(f"[{datetime.now(pytz.timezone('US/Eastern')).strftime('%Y-%m-%d %H:%M:%S')}] Error updating {symbol}: Insufficient data")
        else:
            print(f"[{datetime.now(pytz.timezone('US/Eastern')).strftime('%Y-%m-%d %H:%M:%S')}] Error updating {symbol}: {error}")

def add_ticker(ticker):
    """Add a new ticker and calculate its volatility."""
    ticker = ticker.strip().upper()
    if not ticker:
        print("Error: Please provide a ticker symbol")
        return
    
    prices, error = fetch_stock_data(ticker)
    if prices is not None:
        volatility = calculate_volatility(prices)
        if volatility is not None:
            volatility = round(volatility, 2)
            update_csv(ticker, volatility)
            
            # Add to config if not present
            try:
                config = load_config()
                if ticker not in config["tickers"]["active"]:
                    config["tickers"]["active"].append(ticker)
                    save_config(config)
                    print(f"Added {ticker} to active tickers in {CONFIG_FILE}")
            except Exception as e:
                print(f"Error updating config: {e}")

            print(f"Annualized Volatility for {ticker}: {volatility}%")
            print(f"Saved to {CSV_FILE}")
        else:
            print(f"Error: Unable to calculate volatility for {ticker}: Insufficient data")
    else:
        print(f"Error: {error}")

def run_schedule():
    """Run scheduler in a separate thread."""
    et = pytz.timezone("US/Eastern")
    schedule.every().day.at("20:15").do(daily_update).tag("daily_update")
    
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

def main():
    """Main function to handle command-line arguments."""
    parser = argparse.ArgumentParser(description="Stock Volatility Calculator")
    parser.add_argument("--ticker", type=str, default=None, help="Ticker symbol (e.g., IBM)")
    args = parser.parse_args()

    # Start scheduler in a separate thread
    scheduler_thread = threading.Thread(target=run_schedule, daemon=True)
    scheduler_thread.start()
    
    if args.ticker:
        # Add ticker if provided via command-line
        add_ticker(args.ticker)
    else:
        # Check run mode from config
        try:
            config = load_config()
            run_mode = config.get("run_mode", "scheduled")
        except Exception as e:
            print(f"Error loading config: {e}")
            run_mode = "scheduled"

        if run_mode == "immediate":
            print("Run mode is 'immediate'. Starting daily update...")
            daily_update()
            print("Update complete.")
            sys.exit(0)

        # Run in background mode (scheduler only)
        print("Running in background mode for daily updates at 8:15 PM ET (01:15 AM your time, +03)")
        print(f"CSV file: {CSV_FILE}")
        print("To add a ticker, run: python volatility_calculator.py --ticker IBM")
        print("Press Ctrl+C to exit")
        try:
            while True:
                time.sleep(3600)  # Sleep to keep script running
        except KeyboardInterrupt:
            print("Exiting...")
            sys.exit(0)

if __name__ == "__main__":
    main()