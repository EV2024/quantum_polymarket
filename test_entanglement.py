#!/usr/bin/env python3
import json
import requests
import numpy as np
import pandas as pd
from scipy.stats import pearsonr
import time

# 从Polymarket API获取活跃市场
def get_polymarket_markets():
    try:
        response = requests.get(
            'https://gamma-api.polymarket.com/markets',
            params={
                'limit': 10,
                'active': 'true',
                'closed': 'false'
            },
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Polymarket API错误: {response.status_code}")
            return []
    except Exception as e:
        print(f"获取Polymarket市场失败: {e}")
        return []

# 获取Polymarket市场历史数据
def get_polymarket_history(token_id, days=90):
    try:
        end_ts = int(time.time())
        start_ts = end_ts - days * 86400
        url = f"https://clob.polymarket.com/v1/markets/{token_id}/prices/history?start_ts={start_ts}&end_ts={end_ts}&fidelity=1440"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if 'history' in data and len(data['history']) > 0:
                df = pd.DataFrame(data['history'], columns=['ts', 'price'])
                df['date'] = pd.to_datetime(df['ts'], unit='s').dt.date
                df['prob'] = df['price'].astype(float)
                return df.set_index('date')['prob']
    except Exception as e:
        print(f"获取Polymarket历史数据失败: {e}")
    return pd.Series()

# 从Kalshi API获取活跃市场
def get_kalshi_markets():
    try:
        response = requests.get(
            'https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=10',
            timeout=10
        )
        if response.status_code == 200:
            return response.json().get('markets', [])
        else:
            print(f"Kalshi API错误: {response.status_code}")
            return []
    except Exception as e:
        print(f"获取Kalshi市场失败: {e}")
        return []

# 获取Kalshi市场历史数据
def get_kalshi_history(ticker, days=90):
    try:
        # 首先验证ticker是否有效
        market_list_url = "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=50"
        response = requests.get(market_list_url, timeout=10)
        if response.status_code == 200:
            market_data = response.json()
            markets = market_data.get('markets', [])
            
            # 查找匹配的ticker
            matched = any(m.get('ticker') == ticker for m in markets)
            if matched:
                url = f"https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}/history?limit=1000"
                history_response = requests.get(url, timeout=10)
                if history_response.status_code == 200:
                    history_data = history_response.json()
                    if 'history' in history_data and len(history_data['history']) > 0:
                        df = pd.DataFrame(history_data['history'])
                        df['date'] = pd.to_datetime(df['ts'], unit='s').dt.date
                        df['prob'] = df['close_price'] / 100.0
                        return df.set_index('date')['prob']
    except Exception as e:
        print(f"获取Kalshi历史数据失败: {e}")
    return pd.Series()

# 计算纠缠度评分（基于Pearson相关系数的绝对值）
def calculate_entanglement_score(prob_a, prob_b):
    # 合并数据并删除缺失值
    df = pd.concat([prob_a, prob_b], axis=1).dropna()
    if len(df) < 5:  # 降低数据点要求以便更容易测试
        return None, "数据不足"
    
    a, b = df.iloc[:,0].values, df.iloc[:,1].values
    corr, p_value = pearsonr(a, b)
    
    # 纠缠度评分是相关系数的绝对值（越大表示越纠缠）
    entanglement_score = abs(corr)
    
    return entanglement_score, {
        'correlation': corr,
        'p_value': p_value,
        'data_points': len(df),
        'entanglement_score': entanglement_score
    }

# 主函数
def main():
    print("=== 市场纠缠度测试工具 ===")
    print()
    
    # 获取Polymarket市场
    print("1. 获取Polymarket活跃市场...")
    polymarket_markets = get_polymarket_markets()
    if not polymarket_markets:
        print("无法获取Polymarket市场数据")
        return
    
    # 提取有效的Polymarket市场（带token_id）
    valid_polymarket = []
    for market in polymarket_markets:
        if 'clobTokenIds' in market:
            try:
                clob_token_ids = json.loads(market['clobTokenIds'])
                if len(clob_token_ids) > 0:
                    valid_polymarket.append({
                        'title': market.get('question', '未知市场'),
                        'token_id': clob_token_ids[0],
                        'type': 'polymarket'
                    })
            except Exception as e:
                print(f"解析Polymarket市场失败: {e}")
    
    if len(valid_polymarket) < 2:
        print("Polymarket市场数量不足")
        return
    
    print(f"获取到 {len(valid_polymarket)} 个有效的Polymarket市场")
    print()
    
    # 选择前两个市场进行测试
    market1 = valid_polymarket[0]
    market2 = valid_polymarket[1]
    
    print(f"测试市场对:")
    print(f"1. {market1['title'][:50]}... ({market1['type']})")
    print(f"2. {market2['title'][:50]}... ({market2['type']})")
    print()
    
    # 获取历史数据
    print("获取市场历史数据...")
    prob1 = get_polymarket_history(market1['token_id'])
    prob2 = get_polymarket_history(market2['token_id'])
    
    print(f"市场1历史数据点: {len(prob1)}")
    print(f"市场2历史数据点: {len(prob2)}")
    
    # 计算纠缠度
    print()
    print("计算纠缠度...")
    score, details = calculate_entanglement_score(prob1, prob2)
    
    if score is not None:
        print(f"\n=== 纠缠度计算结果 ===")
        print(f"市场对: {market1['title'][:30]}... VS {market2['title'][:30]}...")
        print(f"相关系数: {details['correlation']:.4f}")
        print(f"p值: {details['p_value']:.4f}")
        print(f"有效数据点: {details['data_points']}")
        print(f"纠缠度评分: {details['entanglement_score']:.4f}")
        
        # 根据纠缠度评分给出解释
        if details['entanglement_score'] > 0.8:
            print("✅ 高度纠缠！两个市场存在很强的相关性。")
        elif details['entanglement_score'] > 0.5:
            print("⚠️  中度纠缠。两个市场存在一定相关性。")
        else:
            print("❌ 低纠缠度。两个市场相关性较弱。")
    else:
        print(f"\n❌ {details}")

if __name__ == '__main__':
    main()
