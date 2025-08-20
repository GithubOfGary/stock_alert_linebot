import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np

# 計算移動平均線
def calculate_trend_indicators(df, short_ma=20, long_ma=50):
    df = df.copy()
    df[f'MA{short_ma}'] = df['Close'].rolling(short_ma).mean()
    df[f'MA{long_ma}'] = df['Close'].rolling(long_ma).mean()
    df['trend'] = np.where(df[f'MA{short_ma}'] > df[f'MA{long_ma}'], 'uptrend', 'downtrend')
    return df

def plot_price_with_signals(price_file, fills_file, symbol="TSLA", show_ma=True):
    # 讀取價格
    df = pd.read_csv(price_file)
    df["datetime"] = pd.to_datetime(df["Date"])
    df = df.sort_values("datetime").reset_index(drop=True)
    df = calculate_trend_indicators(df)
    
    # 讀取填單
    fills = pd.read_csv(fills_file)
    if not fills.empty:
        fills["ts"] = pd.to_datetime(fills["ts"])
    else:
        fills = pd.DataFrame(columns=["ts", "price", "side"])
    
    buy_fills = fills[fills["side"] == "Side.BUY"]
    sell_fills = fills[fills["side"] == "Side.SELL"]
    print(fills)
    print(buy_fills, sell_fills)
    
    # 畫圖
    fig, ax = plt.subplots(figsize=(18, 8))
    
    # 價格曲線
    ax.plot(df["datetime"], df["Close"], color="black", label=f"{symbol} Close", linewidth=1.5)
    
    # # 移動平均線
    # if show_ma:
    #     ax.plot(df["datetime"], df["MA20"], color="orange", label="MA20", alpha=0.8)
    #     ax.plot(df["datetime"], df["MA50"], color="purple", label="MA50", alpha=0.8)
    
    # 標記買賣點
    if not buy_fills.empty:
        ax.scatter(buy_fills["ts"], buy_fills["price"], marker="^", color="lime", s=120, label=f"Buy ({len(buy_fills)})", edgecolors="darkgreen")
    if not sell_fills.empty:
        ax.scatter(sell_fills["ts"], sell_fills["price"], marker="v", color="red", s=120, label=f"Sell ({len(sell_fills)})", edgecolors="darkred")
    
    # 格式化x軸
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
    ax.tick_params(axis='x', rotation=45)
    ax.set_title(f"{symbol} Price and Trade Signals", fontsize=18)
    ax.set_ylabel("Price ($)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    
    plt.tight_layout()
    plt.show()

# 範例使用
if __name__ == "__main__":
    plot_price_with_signals(
        price_file="./data/2330.TW_2024-01-01_2024-12-31.csv",
        fills_file="./backtest_fills.csv",
        symbol="2330.TW"
    )
