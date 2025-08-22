"""
Refactored Backtester — Step 5: Strategy Examples & Parameter Sweeper
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, Dict, List, Any, DefaultDict
from collections import defaultdict
import pandas as pd
import numpy as np
import os

# ==========================
# Core data models (Bar, Signal, Order, Fill, Trade)
# ==========================

@dataclass(frozen=True)
class Bar:
    ts: pd.Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: float
    symbol: str

class Side(Enum):
    BUY = auto()
    SELL = auto()

@dataclass
class Signal:
    symbol: str
    side: Side
    qty: Optional[int] = None
    tag: str = ""
    confidence: float = 1.0

@dataclass
class Fill:
    symbol: str
    side: Side
    qty: int
    price: float
    ts: pd.Timestamp
    tag: str = ""

@dataclass
class Trade:
    symbol: str
    entry_ts: pd.Timestamp
    exit_ts: pd.Timestamp
    qty: int
    entry_price: float
    exit_price: float
    pnl: float
    tag: str = ""

@dataclass
class Position:
    qty: int = 0
    avg_price: float = 0.0
    entry_ts: Optional[pd.Timestamp] = None

@dataclass
class BrokerConfig:
    commission_per_trade: float = 0.0
    slippage_per_share: float = 0.0
    starting_cash: float = 100_000.0

# ==========================
# Broker
# ==========================

class Broker:
    def __init__(self, cfg: BrokerConfig):
        self.cfg = cfg
        self.cash: float = cfg.starting_cash
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []

    def on_signal(self, sig: Signal, bar: Bar) -> List[Fill]:
        qty = sig.qty or 100
        
        # 檢查是否有足夠資金
        if sig.side == Side.BUY:
            required_cash = qty * bar.close + self.cfg.commission_per_trade
            if required_cash > self.cash:
                return []  # 資金不足，不執行交易
        
        slip = self.cfg.slippage_per_share * (1 if sig.side == Side.BUY else -1)
        price = bar.close + slip
        fill = Fill(
            symbol=sig.symbol,
            side=sig.side,
            qty=qty,
            price=price,
            ts=bar.ts,
            tag=sig.tag,
        )
        self._apply_fill(fill)
        return [fill]

    def _apply_fill(self, fill: Fill) -> None:
        pos = self.positions.get(fill.symbol, Position())
        
        if fill.side == Side.BUY:
            new_qty = pos.qty + fill.qty
            if pos.qty > 0:
                # 已有部位，計算加權平均價格
                avg_price = (pos.avg_price * pos.qty + fill.price * fill.qty) / new_qty
            else:
                # 新開部位
                avg_price = fill.price
                pos.entry_ts = fill.ts
            
            pos.qty = new_qty
            pos.avg_price = avg_price
            self.cash -= fill.qty * fill.price + self.cfg.commission_per_trade
            
        else:  # SELL
            realized_qty = min(pos.qty, fill.qty)
            if realized_qty > 0:
                pnl = (fill.price - pos.avg_price) * realized_qty
                trade = Trade(
                    symbol=fill.symbol,
                    entry_ts=pos.entry_ts or fill.ts,  # 使用實際進場時間
                    exit_ts=fill.ts,
                    qty=realized_qty,
                    entry_price=pos.avg_price,
                    exit_price=fill.price,
                    pnl=pnl - self.cfg.commission_per_trade,
                    tag=fill.tag,
                )
                self.trades.append(trade)
                self.cash += realized_qty * fill.price - self.cfg.commission_per_trade
                
            # 更新部位
            pos.qty = max(0, pos.qty - fill.qty)  # 確保不會負數
            if pos.qty == 0:
                pos.avg_price = 0.0
                pos.entry_ts = None
                
        self.positions[fill.symbol] = pos

    def portfolio_value(self, current_prices: Optional[Dict[str, float]] = None) -> float:
        equity = self.cash
        for sym, pos in self.positions.items():
            if pos.qty > 0:
                price = current_prices.get(sym, pos.avg_price) if current_prices else pos.avg_price
                equity += pos.qty * price
        return equity

# ==========================
# Data Feed
# ==========================

class DataFeed:
    REQUIRED = {"datetime","open","high","low","close","volume","symbol"}
    
    def __init__(self, df: pd.DataFrame):
        df = df.copy()  # 避免修改原始資料
        df.columns = [c.lower() for c in df.columns]
        missing = self.REQUIRED - set(df.columns)
        if missing:
            raise ValueError(f"Missing columns: {missing}")
        
        df["datetime"] = pd.to_datetime(df["datetime"])
        for c in ["open","high","low","close","volume"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        
        # 資料清理
        df = df.dropna(subset=["open","high","low","close","volume"])
        df = df[df["volume"] > 0]  # 過濾零成交量
        
        self.df = df.sort_values(["symbol","datetime"]).reset_index(drop=True)

    def iter_bars(self):
        for row in self.df.itertuples(index=False):
            yield Bar(
                ts=row.datetime,
                open=row.open,
                high=row.high,
                low=row.low,
                close=row.close,
                volume=row.volume,
                symbol=row.symbol,
            )

# ==========================
# Strategy API
# ==========================

class Context:
    def __init__(self, broker: Broker):
        self.broker = broker
        self.now: Optional[pd.Timestamp] = None
        self.bar: Optional[Bar] = None

class Strategy:
    name: str = "BaseStrategy"
    
    def on_start(self, ctx: Context): 
        pass
    
    def on_bar(self, ctx: Context, bar: Bar) -> List[Signal]: 
        return []
    
    def on_end(self, ctx: Context): 
        pass

# --------------------------
# Demo Strategy: Buy every N bars
# --------------------------

class DemoBuyer(Strategy):
    name = "DemoBuyer"
    
    def __init__(self, interval: int = 500, qty: int = 50):
        self.interval = interval
        self.qty = qty
        self.bar_count = 0

    def on_bar(self, ctx: Context, bar: Bar) -> List[Signal]:
        self.bar_count += 1
        if self.bar_count % self.interval == 0:
            return [Signal(symbol=bar.symbol, side=Side.BUY, qty=self.qty, tag="demo")]
        return []

# --------------------------
# MA Crossover Strategy
# --------------------------

class MACrossover(Strategy):
    name = "MACrossover"
    
    def __init__(self, short: int = 5, long: int = 20, qty: int = 100):
        self.short = short
        self.long = long
        self.qty = qty
        self.prices: DefaultDict[str, List[float]] = defaultdict(list)  # 支援多檔股票

    def on_bar(self, ctx: Context, bar: Bar) -> List[Signal]:
        self.prices[bar.symbol].append(bar.close)
        
        # 只保留需要的歷史資料
        if len(self.prices[bar.symbol]) > self.long:
            self.prices[bar.symbol] = self.prices[bar.symbol][-self.long:]
            
        if len(self.prices[bar.symbol]) < self.long:
            return []
            
        short_ma = np.mean(self.prices[bar.symbol][-self.short:])
        long_ma = np.mean(self.prices[bar.symbol][-self.long:])
        
        current_pos = ctx.broker.positions.get(bar.symbol, Position())
        signals = []
        
        if short_ma > long_ma and current_pos.qty == 0:
            signals.append(Signal(symbol=bar.symbol, side=Side.BUY, qty=self.qty, tag="ma_cross_buy"))
        elif short_ma < long_ma and current_pos.qty > 0:
            signals.append(Signal(symbol=bar.symbol, side=Side.SELL, qty=current_pos.qty, tag="ma_cross_sell"))
            
        return signals

# ==========================
# Engine
# ==========================

@dataclass
class EngineConfig:
    log_level: str = "INFO"

class BacktestEngine:
    def __init__(self, strategies: List[Strategy], broker: Broker, cfg: EngineConfig = EngineConfig()):
        self.strategies = strategies
        self.broker = broker
        self.cfg = cfg
        self.ctx = Context(broker)
        self.signals: List[Signal] = []
        self.fills: List[Fill] = []

    def run(self, feed: DataFeed) -> Dict[str, Any]:
        # 初始化策略
        for strategy in self.strategies:
            strategy.on_start(self.ctx)
        
        # 記錄當前價格用於計算組合價值
        current_prices = {}
        
        # 執行回測
        for bar in feed.iter_bars():
            self.ctx.now = bar.ts
            self.ctx.bar = bar
            current_prices[bar.symbol] = bar.close
            
            for strategy in self.strategies:
                try:
                    signals = strategy.on_bar(self.ctx, bar) or []
                    for signal in signals:
                        fills = self.broker.on_signal(signal, bar)
                        if fills:  # 只記錄成功的交易
                            self.fills.extend(fills)
                            self.signals.append(signal)
                except Exception as e:
                    print(f"Strategy {strategy.name} error on {bar.ts}: {e}")
                    continue
        
        # 結束策略
        for strategy in self.strategies:
            strategy.on_end(self.ctx)
        
        return {
            "bars": len(feed.df),
            "signals": len(self.signals),
            "fills": self.fills,
            "trades": self.broker.trades,
            "final_cash": self.broker.cash,
            "portfolio_value": self.broker.portfolio_value(current_prices),
            "total_pnl": sum(t.pnl for t in self.broker.trades),
            "win_rate": self._calculate_win_rate(),
        }
    
    def _calculate_win_rate(self) -> float:
        if not self.broker.trades:
            return 0.0
        winning_trades = sum(1 for t in self.broker.trades if t.pnl > 0)
        return winning_trades / len(self.broker.trades)

# ==========================
# Parameter Sweeper
# ==========================

def parameter_sweep(
    feed: DataFeed, 
    strategy_cls, 
    param_grid: List[Dict[str, Any]], 
    broker_cfg: Optional[BrokerConfig] = None
) -> List[Dict[str, Any]]:
    results = []
    
    for i, params in enumerate(param_grid):
        try:
            broker = Broker(broker_cfg or BrokerConfig())
            strategy = strategy_cls(**params)
            engine = BacktestEngine([strategy], broker)
            result = engine.run(feed)
            result["strategy_params"] = params
            result["param_set_id"] = i
            results.append(result)
        except Exception as e:
            print(f"Parameter set {i} failed: {params}, error: {e}")
            continue
    
    return results

# ==========================
# Demo runner
# ==========================

if __name__ == "__main__":
    # 讀取CSV檔案
    data_dir = "data"
    symbol = "00982A.TW"  # 可以改成其他股票代碼
    csv_files = [f for f in os.listdir(data_dir) if f.startswith(symbol) and f.endswith('.csv')]
    
    if not csv_files:
        print(f"找不到 {symbol} 的數據檔案")
        exit(1)
        
    # 讀取最新的數據檔案
    latest_file = sorted(csv_files)[-1]
    df = pd.read_csv(os.path.join(data_dir, latest_file))
    
    # 轉換成DataFeed需要的格式
    df = df.rename(columns={'Date': 'datetime'})
    df['symbol'] = symbol
    
    feed = DataFeed(df)

    # 測試MA交叉策略
    strategy = MACrossover(short=5, long=20, qty=100)
    broker_cfg = BrokerConfig(
        commission_per_trade=20.0,  # 手續費
        slippage_per_share=0.1,     # 滑價
        starting_cash=1_000_000.0   # 初始資金
    )
    
    # 執行回測
    broker = Broker(broker_cfg)
    engine = BacktestEngine([strategy], broker)
    results = [engine.run(feed)]  # 包在列表中以保持與之前相同的結果格式

    if results:
        # 匯出結果
        all_fills = [f for r in results for f in r["fills"]]
        all_trades = [t for r in results for t in r["trades"]]

        if all_fills:
            pd.DataFrame([f.__dict__ for f in all_fills]).to_csv("backtest_fills.csv", index=False)
        if all_trades:
            pd.DataFrame([t.__dict__ for t in all_trades]).to_csv("backtest_trades.csv", index=False)

        # 匯出策略績效
        stats = []
        for i, r in enumerate(results):
            stats.append({
                "final_cash": r["final_cash"],
                "portfolio_value": r["portfolio_value"],
                "total_pnl": r["total_pnl"],
                "signals": r["signals"],
                "trades": len(r["trades"]),
                "win_rate": r["win_rate"]
            })
        
        stats_df = pd.DataFrame(stats)
        stats_df.to_csv("backtest_stats.csv", index=False)
        
        print("\n回測結果:")
        print("-" * 50)
        print(f"最終資金: {stats[0]['final_cash']:.2f}")
        print(f"投資組合價值: {stats[0]['portfolio_value']:.2f}")
        print(f"總損益: {stats[0]['total_pnl']:.2f}")
        print(f"交易次數: {stats[0]['trades']}")
        print(f"勝率: {stats[0]['win_rate']*100:.1f}%")
        print("-" * 50)
    else:
        print("No successful backtests completed.")