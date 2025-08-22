import os
import pandas as pd
from dotenv import load_dotenv

# Import classes and functions from your other scripts
from stock_data_fetcher import StockDataFetcher
from fixed_backtester import (
    DataFeed, 
    MACrossover, 
    BrokerConfig, 
    Broker, 
    BacktestEngine
)
from plot import plot_price_with_signals

def run_data_fetching(symbols: list, start_date: str, end_date: str, output_dir: str) -> None:
    """
    Initializes the data fetcher and downloads stock data.
    """
    print("--- Step 1: Fetching Stock Data ---")
    load_dotenv()
    token = os.getenv("MY_API_TOKEN")
    fetcher = StockDataFetcher(output_dir=output_dir)
    fetcher.fetch_multiple_stocks(
        symbols=symbols,
        start_date=start_date,
        end_date=end_date,
        token=token
    )
    print("--- Data Fetching Complete ---\n")

def run_backtesting(symbols: list, start_date: str, end_date: str, data_dir: str, output_dir: str) -> None:
    """
    Runs backtesting for a list of stocks.
    """
    for symbol in symbols:
        print(f"--- Running Backtest for {symbol} ---")
        
        # CSV 檔案路徑
        price_file = os.path.join(data_dir, symbol, f"{symbol}_{start_date}_{end_date}.csv")
        if not os.path.exists(price_file):
            print(f"Error: Price data file not found at {price_file}, skipping {symbol}.")
            continue

        # 讀取資料
        df = pd.read_csv(price_file)
        df = df.rename(columns={'Date': 'datetime'})
        df['symbol'] = symbol
        feed = DataFeed(df)

        # 設定策略與經紀商
        strategy = MACrossover(short=5, long=20, qty=1000)
        broker_cfg = BrokerConfig(
            commission_per_trade=30.0,
            slippage_per_share=0.1,
            starting_cash=1_000_000.0
        )
        broker = Broker(broker_cfg)

        # 執行回測
        engine = BacktestEngine([strategy], broker)
        results = engine.run(feed)

        # 存結果
        save_path = os.path.join(output_dir, symbol)
        os.makedirs(save_path, exist_ok=True)
        fills_df = pd.DataFrame([f.__dict__ for f in results["fills"]])
        trades_df = pd.DataFrame([t.__dict__ for t in results["trades"]])
        fills_df.to_csv(os.path.join(save_path, "backtest_fills.csv"), index=False)
        trades_df.to_csv(os.path.join(save_path, "backtest_trades.csv"), index=False)

        # 回測摘要
        print(f"\nBacktest Results for {symbol}:")
        print("-" * 50)
        print(f"Final Portfolio Value: {results['portfolio_value']:.2f}")
        print(f"Total PnL: {results['total_pnl']:.2f}")
        print(f"Total Trades: {len(results['trades'])}")
        print(f"Win Rate: {results['win_rate'] * 100:.1f}%\n")


def run_plotting(symbols: list, start_date: str, end_date: str, data_dir: str, output_dir: str) -> None:
    """
    Generates and displays a plot of the backtest results.
    """
    for symbol in symbols:
        print(f"--- Plotting Results for {symbol} ---")
    
        price_file = os.path.join(data_dir, symbol, f"{symbol}_{start_date}_{end_date}.csv")
        fills_file = os.path.join(output_dir, symbol, "backtest_fills.csv")
        
        if not os.path.exists(price_file) or not os.path.exists(fills_file):
            print("Error: Required files for plotting are missing.")
            return

        plot_price_with_signals(
            price_file=price_file,
            fills_file=fills_file,
            symbol=symbol,
            output_dir=output_dir
        )

        print(f"--- Plotting Complete for {symbol} ---\n")



if __name__ == "__main__":
    # --- Configuration ---
    # Define the stocks and date range
    STOCKS_TO_DOWNLOAD = [
        "2330",  # TSMC
        "2454",  # MediaTek
        "00982A", # A specific ETF
    ]
    START_DATE = "2024-08-20"
    END_DATE = "2025-08-22"
    
    # Directory to store downloaded data
    DATA_OUTPUT_DIR = "data"

    # Result output directory
    RESULT_OUTPUT_DIR = "results"
    if not os.path.exists(RESULT_OUTPUT_DIR):
        os.makedirs(RESULT_OUTPUT_DIR, exist_ok=True)

    # --- Workflow Execution ---
    
    # 1. Fetch data for all specified stocks
    run_data_fetching(STOCKS_TO_DOWNLOAD, START_DATE, END_DATE, DATA_OUTPUT_DIR)
    
    # 2. Run the backtest on the selected stock
    run_backtesting(STOCKS_TO_DOWNLOAD, START_DATE, END_DATE, DATA_OUTPUT_DIR, RESULT_OUTPUT_DIR)
    
    # 3. Generate and display the plot for the backtested stock
    run_plotting(STOCKS_TO_DOWNLOAD, START_DATE, END_DATE, DATA_OUTPUT_DIR, RESULT_OUTPUT_DIR)