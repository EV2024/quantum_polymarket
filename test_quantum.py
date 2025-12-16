import requests
import pandas as pd
import numpy as np
from scipy.stats import pearsonr
import time

# Polymarket 示例函数
def polymarket_markets():
    url = "https://gamma-api.polymarket.com/markets?active=true&limit=500"
    return requests.get(url).json()

def polymarket_history(token_id, days=90):
    end_ts = int(time.time())
    start_ts = end_ts - days * 86400
    url = f"https://clob.polymarket.com/prices-history?token_id={token_id}&start_ts={start_ts}&fidelity=1440"
    data = requests.get(url).json()['history']
    df = pd.DataFrame(data, columns=['ts', 'price'])
    df['date'] = pd.to_datetime(df['ts'], unit='s').dt.date
    df['prob'] = df['price'].astype(float)
    return df.set_index('date')['prob']

# Kalshi 示例函数
def kalshi_markets():
    url = "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=100"
    return requests.get(url).json()['markets']

def kalshi_history(ticker, days=90):
    url = f"https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}/history?limit=1000"
    data = requests.get(url).json()['history']
    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['ts'], unit='s').dt.date  # 假设ts是秒
    df['prob'] = df['close_price'] / 100.0
    return df.set_index('date')['prob']

# 纠缠计算
def cross_corr(a, b, lag):
    if lag > 0:
        return np.corrcoef(a[:-lag], b[lag:])[0,1]
    elif lag < 0:
        return np.corrcoef(a[-lag:], b[:lag])[0,1]
    else:
        return np.corrcoef(a, b)[0,1]

def detect_entanglement(prob_a, prob_b, name_a="", name_b=""):
    df = pd.concat([prob_a, prob_b], axis=1).dropna()
    if len(df) < 30:
        return "数据不足"
    a, b = df.iloc[:,0].values, df.iloc[:,1].values
    corr, p = pearsonr(a, b)
    lags = range(-10, 11)
    cross_corrs = [cross_corr(a, b, lag) for lag in lags]
    max_abs = max(abs(c) for c in cross_corrs)
    max_lag = lags[np.argmax(abs(np.array(cross_corrs)))]
    
    result = f"{name_a} 与 {name_b}:\n"
    result += f"同步相关: {corr:.3f} (p={p:.4f})\n"
    result += f"最大交叉相关: {max_abs:.3f} at lag={max_lag}天\n"
    if abs(corr) > 0.7 and p < 0.05:
        result += "强同步纠缠！\n"
    if max_abs > 0.6 and max_lag != 0:
        result += f"领先纠缠（{name_a if max_lag < 0 else name_b}领先）\n"
    return result

# 测试代码
if __name__ == "__main__":
    print("Testing quantum.py functionality...")
    
    # 测试Polymarket市场获取
    print("\n1. Testing polymarket_markets():")
    try:
        polymarket_data = polymarket_markets()
        print(f"Success! Got {len(polymarket_data)} markets")
        if polymarket_data:
            print(f"First market: {polymarket_data[0]['title']} (ID: {polymarket_data[0]['id']})")
    except Exception as e:
        print(f"Error: {e}")
    
    # 测试Kalshi市场获取
    print("\n2. Testing kalshi_markets():")
    try:
        kalshi_data = kalshi_markets()
        print(f"Success! Got {len(kalshi_data)} markets")
        if kalshi_data:
            print(f"First market: {kalshi_data[0]['title']} (Ticker: {kalshi_data[0]['ticker']})")
    except Exception as e:
        print(f"Error: {e}")
    
    # 测试detect_entanglement函数（使用模拟数据）
    print("\n3. Testing detect_entanglement() with simulated data:")
    try:
        # 创建模拟数据
        dates = pd.date_range('2025-01-01', periods=100)
        prob_a = pd.Series(np.random.rand(100) * 0.5 + 0.25, index=dates)
        prob_b = prob_a * 0.8 + np.random.rand(100) * 0.1
        
        result = detect_entanglement(prob_a, prob_b, "模拟市场A", "模拟市场B")
        print(result)
    except Exception as e:
        print(f"Error: {e}")
