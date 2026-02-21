import pytest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch
import portfolio_utils

def test_format_ticker():
    assert portfolio_utils.format_ticker("AAPL") == "AAPL"
    assert portfolio_utils.format_ticker("AIR", ".PA") == "AIR.PA"
    assert portfolio_utils.format_ticker("VOD", ".L") == "VOD.L"

def test_calculate_portfolio_metrics():
    df = pd.DataFrame({
        'Ticker': ['AAPL', 'MSFT'],
        'Quantity': [10, 5],
        'Buy Price': [150.0, 300.0]
    })

    current_prices = {
        'AAPL': 160.0,
        'MSFT': 310.0
    }

    result = portfolio_utils.calculate_portfolio_metrics(df, current_prices)

    # Check Current Price
    assert result.loc[0, 'Current Price'] == 160.0
    assert result.loc[1, 'Current Price'] == 310.0

    # Check Current Value
    # AAPL: 10 * 160 = 1600
    # MSFT: 5 * 310 = 1550
    assert result.loc[0, 'Current Value'] == 1600.0
    assert result.loc[1, 'Current Value'] == 1550.0

    # Check Cost Basis
    # AAPL: 10 * 150 = 1500
    # MSFT: 5 * 300 = 1500
    assert result.loc[0, 'Cost Basis'] == 1500.0
    assert result.loc[1, 'Cost Basis'] == 1500.0

    # Check Unrealized Gain/Loss
    # AAPL: 1600 - 1500 = 100
    # MSFT: 1550 - 1500 = 50
    assert result.loc[0, 'Unrealized Gain/Loss'] == 100.0
    assert result.loc[1, 'Unrealized Gain/Loss'] == 50.0

    # Check Total Return (%)
    # AAPL: (100 / 1500) * 100 = 6.666...
    # MSFT: (50 / 1500) * 100 = 3.333...
    assert pytest.approx(result.loc[0, 'Total Return (%)'], 0.01) == 6.666
    assert pytest.approx(result.loc[1, 'Total Return (%)'], 0.01) == 3.333

def test_calculate_equity_curve():
    # Mock historical data
    dates = pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03'])
    historical_data = pd.DataFrame({
        'AAPL': [150.0, 155.0, 160.0],
        'MSFT': [300.0, 305.0, 310.0]
    }, index=dates)

    portfolio_df = pd.DataFrame({
        'Ticker': ['AAPL', 'MSFT'],
        'Quantity': [10, 5]
    })

    equity_curve = portfolio_utils.calculate_equity_curve(historical_data, portfolio_df)

    # Day 1: 10*150 + 5*300 = 1500 + 1500 = 3000
    # Day 2: 10*155 + 5*305 = 1550 + 1525 = 3075
    # Day 3: 10*160 + 5*310 = 1600 + 1550 = 3150

    assert len(equity_curve) == 3
    assert equity_curve.iloc[0]['Total Value'] == 3000.0
    assert equity_curve.iloc[1]['Total Value'] == 3075.0
    assert equity_curve.iloc[2]['Total Value'] == 3150.0

def test_calculate_equity_curve_single_ticker():
    # Mock historical data for single ticker (might come as Series sometimes, but here we test DataFrame behavior as that is what we expect from yf.download with 'Close' selected usually)
    dates = pd.to_datetime(['2023-01-01', '2023-01-02'])
    historical_data = pd.DataFrame({
        'AAPL': [150.0, 155.0]
    }, index=dates)

    portfolio_df = pd.DataFrame({
        'Ticker': ['AAPL'],
        'Quantity': [10]
    })

    equity_curve = portfolio_utils.calculate_equity_curve(historical_data, portfolio_df)

    assert len(equity_curve) == 2
    assert equity_curve.iloc[0]['Total Value'] == 1500.0
    assert equity_curve.iloc[1]['Total Value'] == 1550.0

def test_calculate_equity_curve_with_nan():
    # Mock historical data with NaNs (e.g., IPO later)
    dates = pd.to_datetime(['2023-01-01', '2023-01-02', '2023-01-03'])
    historical_data = pd.DataFrame({
        'AAPL': [150.0, 155.0, 160.0],
        'IPO_STOCK': [np.nan, 50.0, 55.0]  # Didn't exist on day 1
    }, index=dates)

    portfolio_df = pd.DataFrame({
        'Ticker': ['AAPL', 'IPO_STOCK'],
        'Quantity': [10, 10]
    })

    equity_curve = portfolio_utils.calculate_equity_curve(historical_data, portfolio_df)

    # Day 1: 10*150 + 10*0 (NaN treated as 0) = 1500
    # Day 2: 10*155 + 10*50 = 1550 + 500 = 2050
    # Day 3: 10*160 + 10*55 = 1600 + 550 = 2150

    assert len(equity_curve) == 3
    assert equity_curve.iloc[0]['Total Value'] == 1500.0
    assert equity_curve.iloc[1]['Total Value'] == 2050.0
    assert equity_curve.iloc[2]['Total Value'] == 2150.0
