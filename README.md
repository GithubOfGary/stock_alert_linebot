# 股票回測分析系統 (Stock Backtest Analysis System)

## 專案簡介

這是一個基於Python的股票回測分析系統，主要功能包括：
- 從FinMind API自動抓取台股歷史數據
- 實現移動平均交叉策略的回測
- 生成詳細的交易記錄和績效分析
- 可視化價格走勢與交易信號

## 功能特色

### 🔄 數據抓取 (Data Fetching)
- 支援透過FinMind API抓取台股歷史數據
- 自動儲存為CSV格式，便於後續分析
- 支援批量抓取多檔股票

### 📈 回測引擎 (Backtesting Engine)
- 完整的回測框架，包含經紀商模擬、部位管理
- 支援手續費、滑價等交易成本計算
- 靈活的策略接口，易於擴展新策略

### 📊 策略實現 (Strategy Implementation)
- 移動平均交叉策略 (MA Crossover)
- 支援自定義參數（短期MA、長期MA、交易量等）
- 可擴展架構，易於添加新策略

### 📉 可視化分析 (Visualization)
- K線圖與移動平均線顯示
- 買賣信號標記
- 高解析度圖表輸出

## 專案結構

```
backtest/
├── main.py                    # 主執行程式
├── main_improved.py           # 改進版主程式（推薦使用）
├── stock_data_fetcher.py      # 數據抓取模組
├── fixed_backtester.py        # 回測引擎
├── plot.py                    # 圖表繪製模組
├── config.py                  # 配置文件
├── test_backtest.py          # 單元測試
├── test_api.py               # API測試程式
├── .env                      # 環境變數 (API Token)
├── .gitignore               # Git忽略文件
├── requirements.txt          # 依賴套件清單
├── Makefile                 # 自動化命令
├── README.md                # 專案說明
├── data/                     # 數據存放目錄
│   ├── 2330/                # 台積電數據
│   ├── 2454/                # 聯發科數據
│   └── 00982A/              # ETF數據
└── results/                  # 回測結果
    ├── 2330/
    ├── 2454/
    └── 00982A/
```

## 安裝與設置

### 1. 環境需求
- Python 3.8+
- pip 套件管理器

### 2. 快速開始

```bash
# 克隆專案或下載文件

# 安裝依賴套件
pip install -r requirements.txt

# 或使用 Makefile（推薦）
make install
```

### 3. 設置API Token

1. 前往 [FinMind官網](https://finmind.github.io/) 註冊並取得API Token
2. 創建 `.env` 文件：

```bash
# 使用 Makefile 創建模板
make setup-env

# 或手動創建
echo "MY_API_TOKEN=your_finmind_api_token_here" > .env
```

然後編輯 `.env` 文件，將你的實際API Token填入。

## 使用方法

### 快速開始

```bash
# 使用改進版主程式（推薦）
python main_improved.py

# 或使用 Makefile
make dev-run
```

### 使用原版主程式

```bash
python main.py

# 或使用 Makefile
make run
```

### 分步驟執行

#### 1. 僅抓取數據
```python
from stock_data_fetcher import StockDataFetcher
from config import config
import os
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("MY_API_TOKEN")

fetcher = StockDataFetcher()
fetcher.fetch_stock_data("2330", "2024-01-01", "2024-12-31", token=token)
```

#### 2. 僅執行回測
```python
from fixed_backtester import *
from config import config

# 載入數據
df = pd.read_csv("data/2330/2330_2024-01-01_2024-12-31.csv")
df = df.rename(columns={'Date': 'datetime'})
df['symbol'] = '2330'
feed = DataFeed(df)

# 設置策略與經紀商
strategy = MACrossover(
    short=config.MA_SHORT, 
    long=config.MA_LONG, 
    qty=config.TRADE_QUANTITY
)
broker_cfg = BrokerConfig(
    commission_per_trade=config.COMMISSION_PER_TRADE,
    slippage_per_share=config.SLIPPAGE_PER_SHARE,
    starting_cash=config.STARTING_CASH
)
broker = Broker(broker_cfg)

# 執行回測
engine = BacktestEngine([strategy], broker)
results = engine.run(feed)
```

#### 3. 僅生成圖表
```python
from plot import plot_price_with_signals

plot_price_with_signals(
    price_file="data/2330/2330_2024-01-01_2024-12-31.csv",
    fills_file="results/2330/backtest_fills.csv",
    symbol="2330",
    output_dir="results"
)
```

## 配置參數

主要配置在 `config.py` 文件中：

```python
@dataclass
class BacktestConfig:
    # 股票清單
    STOCKS_TO_ANALYZE: List[str] = ["2330", "2454", "00982A"]
    
    # 日期設置
    START_DATE: str = "2024-08-20"
    END_DATE: str = "2025-08-22"
    
    # 策略參數
    MA_SHORT: int = 5         # 短期移動平均
    MA_LONG: int = 20         # 長期移動平均
    TRADE_QUANTITY: int = 1000 # 每次交易股數
    
    # 經紀商設置
    COMMISSION_PER_TRADE: float = 30.0    # 每筆交易手續費
    SLIPPAGE_PER_SHARE: float = 0.1       # 每股滑價
    STARTING_CASH: float = 1_000_000.0    # 初始資金
```

## 開發工具

### 測試

```bash
# 運行單元測試
python -m pytest test_backtest.py -v

# 或使用 Makefile
make test
```

### 代碼品質

```bash
# 代碼檢查（需要安裝 flake8）
pip install flake8
make lint

# 代碼格式化（需要安裝 black）
pip install black
make format
```

### 清理

```bash
# 清理生成的文件
make clean
```

## 輸出結果

### 1. 回測統計
控制台會顯示：
- 最終投資組合價值
- 總損益 (PnL) 
- 交易次數
- 勝率
- 報酬率

### 2. 交易記錄
- `results/{symbol}/backtest_fills.csv`: 詳細的買賣填單記錄
- `results/{symbol}/backtest_trades.csv`: 完整的交易配對記錄

### 3. 可視化圖表
- `results/{symbol}/{symbol}_backtest_plot.png`: K線圖與交易信號
- 高解析度PNG格式

### 4. 日誌文件
- `backtest.log`: 詳細的執行日誌

## API參考

### StockDataFetcher 類別

```python
class StockDataFetcher:
    def __init__(self, output_dir: str = "data")
    def fetch_stock_data(self, symbol, start_date, end_date, interval="1d", token=None)
    def fetch_multiple_stocks(self, symbols, start_date, end_date, interval="1d", token=None)
```

### 策略類別

```python
class MACrossover(Strategy):
    def __init__(self, short=5, long=20, qty=100)
    def on_bar(self, ctx, bar) -> List[Signal]
```

### 回測引擎

```python
class BacktestEngine:
    def __init__(self, strategies, broker, cfg=None)
    def run(self, feed) -> Dict[str, Any]
```

## 擴展開發

### 添加新策略

1. 繼承 `Strategy` 基類
2. 實現 `on_bar` 方法
3. 在策略中生成 `Signal` 物件

```python
class MyCustomStrategy(Strategy):
    name = "MyCustomStrategy"
    
    def on_bar(self, ctx: Context, bar: Bar) -> List[Signal]:
        # 你的策略邏輯
        signals = []
        # ... 策略邏輯 ...
        return signals
```

### 添加新指標

在策略類別中計算技術指標：

```python
def calculate_rsi(self, prices, period=14):
    # RSI 計算邏輯
    delta = np.diff(prices)
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)
    
    avg_gain = np.mean(gain[:period])
    avg_loss = np.mean(loss[:period])
    
    rs = avg_gain / avg_loss if avg_loss != 0 else 0
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_bollinger_bands(self, prices, period=20, std_dev=2):
    # 布林通道計算邏輯
    sma = np.mean(prices[-period:])
    std = np.std(prices[-period:])
    upper = sma + (std * std_dev)
    lower = sma - (std * std_dev)
    return upper, sma, lower
```

## 注意事項

### 1. 資料品質
- FinMind API有時可能回傳不完整數據，建議檢查數據完整性
- 注意處理股票除權除息對價格的影響

### 2. 回測限制
- 回測結果僅供參考，實際交易需考慮更多市場因素
- 滑價和手續費設定需根據實際券商條件調整
- 注意避免過度擬合 (Overfitting)

### 3. 效能考量
- 大量數據回測時注意記憶體使用
- 可考慮使用參數掃描功能進行策略優化

## 常見問題 (FAQ)

### Q: 如何取得FinMind API Token？
A: 前往 [FinMind官網](https://finmind.github.io/) 註冊帳號即可免費取得API Token。

### Q: 支援哪些股票市場？
A: 目前主要支援台股市場，可抓取個股、ETF等數據。

### Q: 可以添加其他技術指標嗎？
A: 可以，請參考「擴展開發」章節，在策略類別中添加新的技術指標計算。

### Q: 回測結果準確度如何？
A: 回測僅供參考，實際交易會受到市場流動性、滑價、手續費等多種因素影響。

### Q: 為什麼某些股票抓不到數據？
A: 可能是股票代碼錯誤、API限制、或該期間沒有交易數據。請檢查日誌文件了解具體錯誤。

### Q: 如何修改策略參數？
A: 編輯 `config.py` 文件中的參數，或在創建策略物件時直接傳入參數。

## 貢獻指南

歡迎提交Issue和Pull Request來改進此專案：

1. Fork 此專案
2. 創建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 開啟Pull Request

## 版本歷史

- **v1.0.0** (2025-08-22)
  - 初始版本發布
  - 基本的MA交叉策略回測功能
  - FinMind API數據抓取
  - 可視化圖表生成
  - 配置文件支援
  - 日誌記錄功能
  - 錯誤處理改進

## 授權條款

此專案採用 MIT 授權條款 - 詳見 [LICENSE](LICENSE) 文件

## 聯絡資訊

如有問題或建議，歡迎聯絡：
- 專案維護者：Gary
- GitHub Issues: 請在此專案頁面提交Issue

## 免責聲明

此軟體僅供教育和研究用途。任何基於此軟體的投資決策風險由使用者自行承擔。作者不對使用此軟體造成的任何損失負責。

---

**⚠️ 投資有風險，入市需謹慎 ⚠️**
