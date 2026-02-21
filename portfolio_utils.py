import pandas as pd
import yfinance as yf
from datetime import datetime

def format_ticker(ticker, suffix=None):
    """
    Appends a suffix to the ticker if provided.

    Args:
        ticker (str): The stock ticker symbol.
        suffix (str): The suffix to append (e.g., '.PA' for Paris).

    Returns:
        str: The formatted ticker.
    """
    if suffix:
        return f"{ticker}{suffix}"
    return ticker

def fetch_current_data(tickers):
    """
    Fetches current market data for a list of tickers.

    Args:
        tickers (list): List of ticker symbols.

    Returns:
        dict: A dictionary mapping tickers to their current price.
    """
    data = {}
    try:
        tickers_str = " ".join(tickers)
        print(f"Fetching data for: {tickers_str}")
        ticker_data = yf.Tickers(tickers_str)

        for ticker in tickers:
            try:
                info = ticker_data.tickers[ticker].info
                # Use 'currentPrice' or 'regularMarketPrice' or 'previousClose' as fallback
                price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
                if price:
                    data[ticker] = price
                else:
                    # Fallback to history if info fails (sometimes yfinance info is flaky)
                    hist = ticker_data.tickers[ticker].history(period="1d")
                    if not hist.empty:
                        data[ticker] = hist['Close'].iloc[-1]
            except Exception as e:
                print(f"Error fetching data for {ticker}: {e}")
                data[ticker] = None
    except Exception as e:
        print(f"Error fetching batch data: {e}")

    return data

def calculate_portfolio_metrics(df, current_prices):
    """
    Calculates portfolio metrics based on current prices.

    Args:
        df (pd.DataFrame): DataFrame containing 'Ticker', 'Quantity', 'Buy Price'.
        current_prices (dict): Dictionary mapping tickers to current prices.

    Returns:
        pd.DataFrame: The DataFrame with added metric columns.
    """
    df = df.copy()

    # Map current prices
    df['Current Price'] = df['Ticker'].map(current_prices)

    # Calculate values
    df['Cost Basis'] = df['Quantity'] * df['Buy Price']
    df['Current Value'] = df['Quantity'] * df['Current Price']

    # Calculate metrics
    df['Unrealized Gain/Loss'] = df['Current Value'] - df['Cost Basis']
    df['Total Return (%)'] = (df['Unrealized Gain/Loss'] / df['Cost Basis']) * 100

    return df

def fetch_historical_data(tickers, start_date):
    """
    Fetches historical data for tickers from a start date.

    Args:
        tickers (list): List of ticker symbols.
        start_date (str): Start date in 'YYYY-MM-DD' format.

    Returns:
        pd.DataFrame: DataFrame with historical closing prices.
    """
    try:
        data = yf.download(tickers, start=start_date)['Close']
        return data
    except Exception as e:
        print(f"Error fetching historical data: {e}")
        return pd.DataFrame()

def calculate_equity_curve(historical_data, portfolio_df):
    """
    Calculates the daily portfolio value over time.

    Args:
        historical_data (pd.DataFrame): Historical closing prices.
        portfolio_df (pd.DataFrame): Portfolio composition.

    Returns:
        pd.DataFrame: DataFrame with Date and Total Value.
    """
    # This is a simplified version assuming buy-and-hold from the start.
    # A more complex version would account for buy dates of individual lots.

    equity_curve = pd.DataFrame(index=historical_data.index)
    equity_curve['Total Value'] = 0.0

    for index, row in portfolio_df.iterrows():
        ticker = row['Ticker']
        quantity = row['Quantity']

        if ticker in historical_data.columns:
            # Fill NaNs with 0 for dates before the stock existed or had data
            price_series = historical_data[ticker].fillna(0.0)
            equity_curve['Total Value'] += price_series * quantity
        elif isinstance(historical_data, pd.Series) and historical_data.name == ticker:
             price_series = historical_data.fillna(0.0)
             equity_curve['Total Value'] += price_series * quantity


    return equity_curve.reset_index()
