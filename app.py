import streamlit as st
import pandas as pd
import plotly.express as px
import portfolio_utils

def main():
    st.set_page_config(page_title="Portfolio Tracker", layout="wide")
    st.title("Financial Portfolio Tracker")

    st.sidebar.header("Input Options")

    uploaded_file = st.sidebar.file_uploader("Upload Portfolio (CSV/Excel)", type=["csv", "xlsx"])

    example_csv = pd.DataFrame({
        'Ticker': ['AAPL', 'MSFT', 'GOOGL'],
        'Buy Price': [150.0, 280.0, 2500.0],
        'Quantity': [10, 5, 2],
        'Buy Date': ['2023-01-01', '2023-02-15', '2023-03-10']
    })

    if st.sidebar.button("Download Example CSV"):
        example_csv.to_csv("example_portfolio.csv", index=False)
        st.sidebar.success("Downloaded example_portfolio.csv")

    ticker_suffix = st.sidebar.text_input("Ticker Suffix (e.g., .PA for Paris)", "")

    if uploaded_file:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)

            st.write("## Uploaded Portfolio")
            st.dataframe(df)

            # Apply suffix if needed
            if ticker_suffix:
                df['Ticker'] = df['Ticker'].apply(lambda x: f"{x}{ticker_suffix}" if not str(x).endswith(ticker_suffix) else x)

            if st.button("Calculate Metrics"):
                with st.spinner("Fetching market data..."):
                    tickers = df['Ticker'].unique().tolist()

                    # Fetch current prices
                    # Note: Fetching prices one by one or in batch
                    # For simplicity, let's use yfinance.Tickers
                    ticker_data = portfolio_utils.fetch_current_data(tickers) # We need to implement this

                    # Calculate metrics
                    # We need to map the fetched prices back to the dataframe
                    # Let's assume fetch_current_data returns a dict {ticker: price}
                    df['Current Price'] = df['Ticker'].map(ticker_data)

                    # Handle missing prices
                    if df['Current Price'].isnull().any():
                        missing_tickers = df[df['Current Price'].isnull()]['Ticker'].tolist()
                        st.warning(f"Could not fetch price for: {', '.join(missing_tickers)}. Metrics for these will be incomplete.")

                    df['Current Value'] = df['Quantity'] * df['Current Price']
                    df['Cost Basis'] = df['Quantity'] * df['Buy Price']
                    df['Unrealized Gain/Loss'] = df['Current Value'] - df['Cost Basis']
                    df['Total Return (%)'] = (df['Unrealized Gain/Loss'] / df['Cost Basis']) * 100

                    st.write("## Portfolio Metrics")
                    st.dataframe(df.style.format({
                        'Buy Price': "${:.2f}",
                        'Current Price': "${:.2f}",
                        'Current Value': "${:.2f}",
                        'Cost Basis': "${:.2f}",
                        'Unrealized Gain/Loss': "${:.2f}",
                        'Total Return (%)': "{:.2f}%"
                    }))

                    # Total Portfolio Value
                    total_value = df['Current Value'].sum()
                    total_cost = df['Cost Basis'].sum()
                    total_gain = df['Unrealized Gain/Loss'].sum()
                    total_return = (total_gain / total_cost) * 100 if total_cost != 0 else 0

                    col1, col2, col3 = st.columns(3)
                    col1.metric("Total Value", f"${total_value:,.2f}")
                    col2.metric("Total Gain/Loss", f"${total_gain:,.2f}")
                    col3.metric("Total Return", f"{total_return:.2f}%")

                    # Visualization
                    st.write("## Performance Over Time (Equity Curve)")
                    min_date = df['Buy Date'].min()
                    if pd.notna(min_date):
                         historical_data = portfolio_utils.fetch_historical_data(tickers, min_date) # Implement this

                         if not historical_data.empty:
                            equity_curve = portfolio_utils.calculate_equity_curve(historical_data, df) # Implement this

                            fig = px.line(equity_curve, x=equity_curve.index, y='Total Value', title='Portfolio Value Over Time')
                            st.plotly_chart(fig)
                         else:
                             st.warning("Could not fetch historical data.")
                    else:
                        st.warning("Please ensure 'Buy Date' column is present for historical performance.")

        except Exception as e:
            st.error(f"Error processing file: {e}")

    st.markdown("""
    ---
    **Note on ISINs:** This tracker uses Yahoo Finance tickers. If you have ISINs, please convert them to tickers first.
    For European stocks, you can often append a suffix (e.g., `.PA` for Paris, `.L` for London) using the sidebar option.
    """)

if __name__ == "__main__":
    main()
