"""
使用 FinMind API 抓取股票數據並儲存成CSV檔
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import os
from FinMind.data import DataLoader
from dotenv import load_dotenv

class StockDataFetcher:
    def __init__(self, output_dir: str = "data"):
        """
        初始化數據抓取器
        
        Args:
            output_dir: CSV檔案的輸出目錄
        """
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def fetch_stock_data(self, 
                        symbol: str, 
                        start_date: str = None, 
                        end_date: str = None,
                        interval: str = "1d",
                        token: str = None) -> pd.DataFrame:
        """
        抓取特定股票的歷史數據
        
        Args:
            symbol: 股票代碼（台股請在後面加.TW，如 2330.TW）
            start_date: 開始日期 (YYYY-MM-DD)
            end_date: 結束日期 (YYYY-MM-DD)
            interval: 資料間隔 (1d=日, 1wk=週, 1mo=月)
        
        Returns:
            DataFrame 包含股票數據
        """
        # 如果沒有指定日期，預設抓取最近一年的數據
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')

        # 抓取數據
        api = DataLoader()
        if token:
            api.login_by_token(token)
        
        stock = api.taiwan_stock_daily(stock_id=symbol, start_date=start_date, end_date=end_date)
        df = stock.rename(columns={
            'date': 'Date',
            'open': 'Open',
            'max': 'High',
            'min': 'Low',
            'close': 'Close',
            'Trading_Volume': 'Volume'})
        
        # 調整數據格式
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')  # 簡化日期格式
        df = df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']]  # 只保留需要的欄位
        
        # 四捨五入到小數點後2位
        for col in ['Open', 'High', 'Low', 'Close']:
            df[col] = df[col].round(2)
        
        # 轉換成整數
        df['Volume'] = df['Volume'].astype(int)

        data_path = os.path.join(self.output_dir, f"{symbol}")
        if not os.path.exists(data_path):
            os.makedirs(data_path)
        
        # 儲存成CSV
        filename = f"{symbol}_{start_date}_{end_date}.csv"
        filepath = os.path.join(data_path, filename)
        df.to_csv(filepath, index=False)
        print(f"數據已儲存至: {filepath}")
        
        return df

    def fetch_multiple_stocks(self, 
                            symbols: list, 
                            start_date: str = None, 
                            end_date: str = None,
                            interval: str = "1d",
                            token: str = None):
        """
        抓取多個股票的數據
        
        Args:
            symbols: 股票代碼列表
            start_date: 開始日期 (YYYY-MM-DD)
            end_date: 結束日期 (YYYY-MM-DD)
            interval: 資料間隔 (1d=日, 1wk=週, 1mo=月)
        """
        for symbol in symbols:
            try:
                print(f"正在抓取 {symbol} 的數據...")
                self.fetch_stock_data(symbol, start_date, end_date, interval, token)
            except Exception as e:
                print(f"抓取 {symbol} 時發生錯誤: {str(e)}")

if __name__ == "__main__":
    # 使用範例
    fetcher = StockDataFetcher()

    # 加入TOKEN參數，如果需要使用API Token
    load_dotenv()
    token = os.getenv("MY_API_TOKEN")
    
    # 抓取單一股票數據
    # fetcher.fetch_stock_data("2330.TW")  # 台積電
    
    # 抓取多個股票數據
    taiwan_stocks = [
        "2330",  # 台積電
        "2454",  # 聯發科
        "2317",  # 鴻海
        "006208",  # 富邦科技
        "00919",
        "00923",
        "00927",
        "00982A",
    ]
    fetcher.fetch_multiple_stocks(
        symbols=taiwan_stocks,
        start_date="2024-08-20",
        end_date="2025-08-21"
    )
