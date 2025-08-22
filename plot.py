import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from mplfinance.original_flavor import candlestick_ohlc
import os
from pandas.errors import EmptyDataError

# 設定字型 (Windows 用微軟正黑體, Mac 可用 Heiti TC)
plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei']  # 或 'SimHei', 'Taipei Sans TC Beta'
plt.rcParams['axes.unicode_minus'] = False  # 避免負號變成方框

# 計算移動平均線
def calculate_trend_indicators(df, short_ma=5, long_ma=20):
    df = df.copy()
    df[f'MA{short_ma}'] = df['Close'].rolling(short_ma).mean()
    df[f'MA{long_ma}'] = df['Close'].rolling(long_ma).mean()
    df['trend'] = np.where(df[f'MA{short_ma}'] > df[f'MA{long_ma}'], 'uptrend', 'downtrend')
    return df

def safe_read_fills(fills_file):
    """
    Safely reads a CSV file, returning an empty DataFrame if the file is empty.
    """
    try:
        return pd.read_csv(fills_file)
    except EmptyDataError:
        # If the file is empty, return an empty DataFrame with expected columns
        # (adjust columns if needed)
        print(f"Warning: Fills file is empty: {fills_file}")
        return pd.DataFrame(columns=['symbol', 'side', 'qty', 'price', 'ts', 'tag'])

def plot_price_with_signals(price_file, fills_file, symbol="00982A.TW", show_ma=True, output_dir=str):
    # 讀取價格
    df = pd.read_csv(price_file)
    df["datetime"] = pd.to_datetime(df["Date"])
    print(df["datetime"])
    df = df.sort_values("datetime").reset_index(drop=True)
    df = calculate_trend_indicators(df)

    # print(df["datetime"])

    # 轉換成 K 線需要的格式 (時間, open, high, low, close)
    ohlc = df[["datetime", "Open", "High", "Low", "Close"]].copy()
    ohlc["datetime"] = ohlc["datetime"].map(mdates.date2num)  # 日期轉成數字給 candlestick_ohlc 用
    ohlc = ohlc[["datetime", "Open", "High", "Low", "Close"]].values

    # 原始 OHLC DataFrame（保留日期）
    ohlc_df = df[["datetime", "Open", "High", "Low", "Close"]].copy()



    # 讀取填單
    fills = safe_read_fills(fills_file)
    if not fills.empty:
        fills["ts"] = pd.to_datetime(fills["ts"])
    else:
        fills = pd.DataFrame(columns=["ts", "price", "side"])

    buy_fills = fills[fills["side"] == "Side.BUY"]
    sell_fills = fills[fills["side"] == "Side.SELL"]

    # 畫圖
    fig, ax = plt.subplots(figsize=(18, 8))

    # K 線圖
    candlestick_ohlc(ax, ohlc, width=0.6, colorup='red', colordown='green', alpha=0.8)

    # 畫移動平均線
    if show_ma:
        ax.plot(df["datetime"].map(mdates.date2num), df["MA5"], color="orange", label="MA5", alpha=0.8)
        ax.plot(df["datetime"].map(mdates.date2num), df["MA20"], color="purple", label="MA20", alpha=0.8)

    # 標記買賣點
    if not buy_fills.empty:
        ax.scatter(buy_fills["ts"].map(mdates.date2num), buy_fills["price"], marker="^", 
                   color="lime", s=120, label=f"Buy ({len(buy_fills)})", edgecolors="darkgreen")
    if not sell_fills.empty:
        ax.scatter(sell_fills["ts"].map(mdates.date2num), sell_fills["price"], marker="v", 
                   color="red", s=120, label=f"Sell ({len(sell_fills)})", edgecolors="darkred")

    # 格式化x軸
    ax.xaxis_date()
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
    ax.tick_params(axis='x', rotation=45)

    ax.set_title(f"{symbol} K線圖 with Trade Signals", fontsize=18)
    ax.set_ylabel("Price ($)")
    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.tight_layout()

    # 確保 results/{symbol} 存在
    save_dir = os.path.join(output_dir, symbol)
    os.makedirs(save_dir, exist_ok=True)
    # 存成 PNG
    plot_path = os.path.join(save_dir, f"{symbol}_backtest_plot.png")
    plt.savefig(plot_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"✅ Plot saved at {plot_path}")


# 範例使用
if __name__ == "__main__":
    plot_price_with_signals(
        price_file="./data/00982A.TW_2024-08-20_2025-08-21.csv",
        fills_file="./backtest_fills.csv",
        symbol="00982A.TW"
    )
