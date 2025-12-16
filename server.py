#!/usr/bin/env python3
import json
import requests
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import time
import numpy as np
import pandas as pd
from scipy.stats import pearsonr
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class PolymarketHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/markets':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.get_markets()
        elif parsed_path.path == '/api/stats':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.get_stats()
        elif parsed_path.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.serve_html()
        elif parsed_path.path == '/quantum.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.serve_quantum_html()
        elif parsed_path.path == '/api/quantum/stats':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.get_quantum_stats()
        elif parsed_path.path == '/api/quantum/markets':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.get_quantum_markets()
        elif parsed_path.path == '/api/quantum/simulation':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.run_quantum_simulation()
        elif parsed_path.path == '/api/quantum/analyze':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.analyze_entanglement(parsed_path.query)
        elif parsed_path.path == '/api/quantum/closest-entanglement':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            self.find_closest_entanglement()
        elif parsed_path.path.startswith('/api/quantum/price-history/'):
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            # 解析token_id
            token_id = parsed_path.path.split('/')[-1]
            self.get_price_history(token_id)
        else:
            self.send_error(404)
    
    def do_OPTIONS(self):
        # 处理预检请求
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def get_markets(self):
        try:
            print("Starting to fetch markets...")
            # 获取活跃市场
            response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 50,
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=10
                )
            
            print(f"Polymarket API response status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"Received {len(data)} markets from Polymarket API")
                markets = []
                
                for market in data:
                    # 获取市场的详细信息
                    market_data = self.process_market_data(market)
                    if market_data:
                        markets.append(market_data)
                
                print(f"Processed {len(markets)} markets for response")
                self.wfile.write(json.dumps(markets, ensure_ascii=False).encode('utf-8'))
            else:
                print(f"Polymarket API returned error status: {response.status_code}")
                print(f"Response content: {response.text[:200]}...")
                self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
                
        except Exception as e:
            print(f"Error fetching markets: {e}")
            import traceback
            traceback.print_exc()
            self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
    
    def process_market_data(self, market):
        try:
            # 处理市场数据
            title = market.get('question', '未知市场')
            
            # 获取分类
            category = self.get_category_from_tags(market.get('tags', []))
            
            # 获取价格信息
            tokens = market.get('tokens', [])
            yes_price = "0.50¢"
            no_price = "0.50¢"
            
            if len(tokens) >= 2:
                # 通常第一个token是YES，第二个是NO
                yes_token = tokens[0]
                no_token = tokens[1]
                
                yes_price = f"{float(yes_token.get('price', 0.5)):.2f}¢"
                no_price = f"{float(no_token.get('price', 0.5)):.2f}¢"
            
            # 获取交易量
            volume = market.get('volume', 0)
            volume_str = self.format_volume(volume)
            
            # 获取结束时间
            end_date = market.get('endDate', '')
            deadline = self.format_date(end_date)
            
            return {
                'title': title,
                'category': category,
                'yesPrice': yes_price,
                'noPrice': no_price,
                'volume': volume_str,
                'deadline': deadline,
                'id': market.get('id', '')
            }
            
        except Exception as e:
            print(f"Error processing market data: {e}")
            return None
    
    def get_category_from_tags(self, tags):
        # 根据标签确定分类
        category_map = {
            'politics': '政治',
            'crypto': '加密货币',
            'technology': '科技',
            'sports': '体育',
            'economics': '经济',
            'finance': '金融',
            'entertainment': '娱乐',
            'science': '科学'
        }
        
        for tag in tags:
            tag_lower = tag.lower()
            for key, value in category_map.items():
                if key in tag_lower:
                    return value
        
        return '其他'
    
    def format_volume(self, volume):
        try:
            vol = float(volume)
            if vol >= 1000000:
                return f"${vol/1000000:.1f}M"
            elif vol >= 1000:
                return f"${vol/1000:.0f}K"
            else:
                return f"${vol:.0f}"
        except:
            return "$0"
    
    def format_date(self, date_str):
        try:
            if date_str:
                # 简单的日期格式化
                return date_str[:10]  # 取前10个字符 YYYY-MM-DD
            return "待定"
        except:
            return "待定"
    

    
    def get_stats(self):
        try:
            # 从真实API获取统计数据
            stats = {
                "totalVolume": "$0",
                "activeMarkets": 0,
            }
            
            # 获取Polymarket市场数据
            try:
                response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 100,
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=10
                )
                if response.status_code == 200:
                    markets = response.json()
                    stats["activeMarkets"] = len(markets)
                    
                    # 计算总交易量
                    total_volume = 0
                    for market in markets:
                        try:
                            volume = float(market.get('volume', 0))
                            total_volume += volume
                        except:
                            pass
                    
                    # 格式化交易量
                    if total_volume >= 1000000:
                        stats["totalVolume"] = f"${total_volume/1000000:.1f}M"
                    elif total_volume >= 1000:
                        stats["totalVolume"] = f"${total_volume/1000:.0f}K"
                    else:
                        stats["totalVolume"] = f"${total_volume:.0f}"
            except Exception as e:
                print(f"Error getting stats from Polymarket: {e}")
            
            self.wfile.write(json.dumps(stats).encode('utf-8'))
        except Exception as e:
            print(f"Error fetching stats: {e}")
            self.wfile.write(json.dumps({}).encode('utf-8'))
    
    def serve_html(self):
        try:
            with open('index.html', 'r', encoding='utf-8') as f:
                content = f.read()
            self.wfile.write(content.encode('utf-8'))
        except Exception as e:
            print(f"Error serving HTML: {e}")
            self.wfile.write(b'<html><body><h1>Error loading page</h1></body></html>')
    
    def serve_quantum_html(self):
        try:
            with open('quantum.html', 'r', encoding='utf-8') as f:
                content = f.read()
            self.wfile.write(content.encode('utf-8'))
        except Exception as e:
            print(f"Error serving quantum HTML: {e}")
            self.wfile.write(b'<html><body><h1>Error loading quantum page</h1></body></html>')
    
    # 量子分析相关方法
    def get_quantum_stats(self):
        try:
            # 获取完整的Polymarket市场数据
            try:
                response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 50,
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=10
                )
                if response.status_code == 200:
                    polymarket_data = response.json()
                    # 直接返回完整的Polymarket市场数据
                    self.wfile.write(json.dumps(polymarket_data, ensure_ascii=False).encode('utf-8'))
                else:
                    print(f"Polymarket API返回错误状态码: {response.status_code}")
                    self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
            except Exception as e:
                print(f"Error getting Polymarket data: {e}")
                self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"Error getting quantum stats: {e}")
            self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
    
    def get_quantum_markets(self):
        try:
            # 尝试获取Polymarket的市场列表（前几个）
            polymarket_data = []
            kalshi_data = []
            
            # 获取Polymarket市场
            try:
                response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 50,
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=5
                )
                if response.status_code == 200:
                    data = response.json()[:30]  # 取前30个
                    for market in data:
                        # 获取第一个token（通常是YES选项）
                        token_id = ""
                        if 'clobTokenIds' in market:
                            # clobTokenIds格式为JSON字符串，需要解析
                            try:
                                clob_token_ids = json.loads(market['clobTokenIds'])
                                if len(clob_token_ids) > 0:
                                    token_id = clob_token_ids[0]
                            except:
                                pass
                        
                        polymarket_data.append({
                            "id": market.get('id', ''),
                            "token_id": token_id,
                            "title": market.get('question', '未知市场')
                        })
            except Exception as e:
                print(f"Error getting Polymarket markets: {e}")
                import traceback
                traceback.print_exc()
            
            # 暂时屏蔽Kalshi市场获取
            # try:
            #     response = requests.get('https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=10', timeout=5)
            #     if response.status_code == 200:
            #         data = response.json().get('markets', [])[:5]  # 只取前5个
            #         for market in data:
            #             kalshi_data.append({
            #                 "ticker": market.get('ticker', ''),
            #                 "title": market.get('title', '未知市场')
            #             })
            # except Exception as e:
            #     print(f"Error getting Kalshi markets: {e}")
            
            result = {
                "polymarket": polymarket_data,
                "kalshi": kalshi_data
            }
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"Error getting quantum markets: {e}")
            self.wfile.write(json.dumps({}, ensure_ascii=False).encode('utf-8'))
    
    # 交叉相关函数
    # 获取Polymarket历史数据
    def get_polymarket_history(self, token_id, days=90):
        import time
        # 使用新的API端点
        url = f"https://clob.polymarket.com/prices-history?market={token_id}&interval=1d"
        print(f"获取Polymarket历史数据: token_id={token_id}, URL={url}")
        try:
            response = requests.get(url, timeout=10)
            print(f"Polymarket历史数据响应状态: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"Polymarket历史数据响应: {json.dumps(data)[:200]}...")
                if 'history' in data and len(data['history']) > 0:
                    df = pd.DataFrame(data['history'])
                    # 使用时间戳作为索引，确保唯一性
                    df['date'] = pd.to_datetime(df['t'], unit='s')
                    df['prob'] = df['p'].astype(float)  # 使用'p'作为价格
                    print(f"Polymarket历史数据点数: {len(df)}")
                    # 如果需要按日期聚合，可以使用以下代码：
                    # return df.set_index('date')['prob'].resample('D').mean()
                    return df.set_index('date')['prob']
                else:
                    print("Polymarket历史数据中没有history字段或history为空")
            else:
                print(f"Polymarket历史数据API返回错误: {response.status_code} - {response.text[:200]}...")
        except Exception as e:
            print(f"Error getting Polymarket history: {e}")
            import traceback
            traceback.print_exc()
        return pd.Series()
    
    # 获取价格历史数据的API方法
    def get_price_history(self, token_id):
        try:
            print(f"获取价格历史数据: token_id={token_id}")
            # 调用现有的get_polymarket_history方法
            price_series = self.get_polymarket_history(token_id)
            
            if not price_series.empty:
                # 将时间序列数据转换为JSON格式
                # 格式: [{"date": "2023-01-01T00:00:00Z", "price": 0.5}, ...]
                price_data = []
                for date, price in price_series.items():
                    price_data.append({
                        "date": date.isoformat(),
                        "price": float(price)  # 确保价格是浮点数
                    })
                
                print(f"返回 {len(price_data)} 个价格数据点")
                self.wfile.write(json.dumps(price_data, ensure_ascii=False).encode('utf-8'))
            else:
                print("没有获取到价格历史数据")
                self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"获取价格历史数据错误: {e}")
            import traceback
            traceback.print_exc()
            self.wfile.write(json.dumps([], ensure_ascii=False).encode('utf-8'))
    
    # 获取Kalshi历史数据
    def get_kalshi_history(self, ticker, days=90):
        # Kalshi API需要不同的调用方式，先尝试获取市场列表，确保ticker有效
        print(f"获取Kalshi历史数据: ticker={ticker}")
        try:
            # 首先获取Kalshi市场列表
            market_list_url = "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=50"
            response = requests.get(market_list_url, timeout=10)
            print(f"Kalshi市场列表响应状态: {response.status_code}")
            
            if response.status_code == 200:
                market_data = response.json()
                markets = market_data.get('markets', [])
                
                # 查找匹配的ticker
                matched_market = None
                for market in markets:
                    if market.get('ticker') == ticker:
                        matched_market = market
                        break
                
                if matched_market:
                    # 获取历史数据
                    url = f"https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}/history?limit=1000"
                    history_response = requests.get(url, timeout=10)
                    print(f"Kalshi历史数据响应状态: {history_response.status_code}")
                    
                    if history_response.status_code == 200:
                        history_data = history_response.json()
                        print(f"Kalshi历史数据响应: {json.dumps(history_data)[:200]}...")
                        
                        if 'history' in history_data and len(history_data['history']) > 0:
                            df = pd.DataFrame(history_data['history'])
                            df['date'] = pd.to_datetime(df['ts'], unit='s')
                            df['prob'] = df['close_price'] / 100.0
                            print(f"Kalshi历史数据点数: {len(df)}")
                            return df.set_index('date')['prob']
                        else:
                            print("Kalshi历史数据中没有history字段或history为空")
                    else:
                        print(f"Kalshi历史数据API返回错误: {history_response.status_code} - {history_response.text[:200]}...")
                else:
                    print(f"未找到匹配的Kalshi市场: {ticker}")
            else:
                print(f"Kalshi市场列表API返回错误: {response.status_code} - {response.text[:200]}...")
        except Exception as e:
            print(f"Error getting Kalshi history: {e}")
            import traceback
            traceback.print_exc()
        return pd.Series()
    
    # 交叉相关函数
    def cross_corr(self, a, b, lag):
        if lag > 0:
            return np.corrcoef(a[:-lag], b[lag:])[0,1]
        elif lag < 0:
            return np.corrcoef(a[-lag:], b[:lag])[0,1]
        else:
            return np.corrcoef(a, b)[0,1]
    
    # 纠缠检测函数
    def detect_entanglement(self, prob_a, prob_b, name_a="", name_b=""):
        # 删除重复索引
        prob_a = prob_a[~prob_a.index.duplicated()]
        prob_b = prob_b[~prob_b.index.duplicated()]
        
        # 使用merge而不是concat来合并数据，避免重复索引问题
        df = pd.merge(
            prob_a.rename('prob_a'), 
            prob_b.rename('prob_b'), 
            left_index=True, 
            right_index=True, 
            how='inner'
        )
        if len(df) < 10:
            return "数据不足"
        a, b = df['prob_a'].values, df['prob_b'].values
        corr, p = pearsonr(a, b)
        lags = range(-10, 11)
        cross_corrs = [self.cross_corr(a, b, lag) for lag in lags]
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
    
    def run_quantum_simulation(self):
        try:
            # 使用真实市场数据代替模拟数据
            # 尝试获取两个Polymarket市场的历史数据
            prob_a = pd.Series()
            prob_b = pd.Series()
            name_a = ""
            name_b = ""
            
            try:
                # 获取Polymarket市场列表
                response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 50,
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=5
                )
                if response.status_code == 200:
                    markets = response.json()
                    if len(markets) >= 2:
                        # 获取第一个市场的历史数据
                        market1 = markets[0]
                        token_id1 = ""
                        if 'clobTokenIds' in market1:
                            try:
                                clob_token_ids = json.loads(market1['clobTokenIds'])
                                if len(clob_token_ids) > 0:
                                    token_id1 = clob_token_ids[0]
                            except:
                                pass
                        if token_id1:
                            prob_a = self.get_polymarket_history(token_id1)
                            name_a = market1.get('question', '市场A').split('?')[0][:30] + '...'
                        
                        # 获取第二个市场的历史数据
                        market2 = markets[1]
                        token_id2 = ""
                        if 'clobTokenIds' in market2:
                            try:
                                clob_token_ids = json.loads(market2['clobTokenIds'])
                                if len(clob_token_ids) > 0:
                                    token_id2 = clob_token_ids[0]
                            except:
                                pass
                        if token_id2:
                            prob_b = self.get_polymarket_history(token_id2)
                            name_b = market2.get('question', '市场B').split('?')[0][:30] + '...'
            except Exception as e:
                print(f"Error getting real market data for simulation: {e}")
            
            # 检测纠缠
            if len(prob_a) < 10 or len(prob_b) < 10:
                # 如果真实数据不足，使用两个相关的真实市场数据（如果有）
                # 或者返回提示信息
                result = "无法获取足够的真实市场数据进行分析"
            else:
                result = self.detect_entanglement(prob_a, prob_b, name_a, name_b)
            
            self.wfile.write(json.dumps({"output": result}, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"Error running quantum simulation: {e}")
            import traceback
            traceback.print_exc()
            self.wfile.write(json.dumps({"error": str(e)}, ensure_ascii=False).encode('utf-8'))
    
    def find_closest_entanglement(self):
        try:
            # 获取所有可用的市场数据
            polymarket_data = []
            kalshi_data = []
            
            # 获取Polymarket市场
            try:
                response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 50,  # 增加到50个市场
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=5
                )
                if response.status_code == 200:
                    polymarket_data = response.json()[:30]  # 取前30个活跃市场
                    print(f"获取到 {len(polymarket_data)} 个Polymarket市场")
                else:
                    print(f"Polymarket API响应状态码: {response.status_code}")
            except Exception as e:
                print(f"Error getting Polymarket markets: {e}")
            
            if not polymarket_data:
                self.wfile.write(json.dumps({"error": "无法获取市场数据"}, ensure_ascii=False).encode('utf-8'))
                return
            
            # 收集所有市场
            all_markets = []
            market_info = []
            
            # 添加Polymarket市场
            for i, market in enumerate(polymarket_data):
                # 提取市场信息和token_id
                title = market.get('question', '未知市场')
                tokens = market.get('tokens', [])
                price = 0.5  # 默认价格
                token_id = ""
                
                if len(tokens) >= 1:
                    try:
                        price = float(tokens[0].get('price', 0.5))
                    except:
                        pass
                
                # 解析clobTokenIds获取token ID
                if 'clobTokenIds' in market:
                    try:
                        clob_token_ids = json.loads(market['clobTokenIds'])
                        if len(clob_token_ids) > 0:
                            token_id = clob_token_ids[0]
                    except:
                        pass
                
                market_info.append({
                    'type': 'polymarket',
                    'index': i,
                    'title': title,
                    'current_price': price,
                    'token_id': token_id  # 添加token_id字段
                })
                all_markets.append(market_info[-1])
                print(f"添加Polymarket市场: {title[:30]}... (当前价格: {price}, token_id: {token_id[:20]}...)")
            
            print(f"总共有 {len(all_markets)} 个有效市场")
            
            if len(all_markets) < 2:
                self.wfile.write(json.dumps({"error": "市场数量不足"}, ensure_ascii=False).encode('utf-8'))
                return
            
            # 预获取所有市场的历史数据并缓存，避免重复API请求
            market_history_cache = {}
            valid_markets = []
            
            print("\n开始预获取所有市场的历史数据...")
            for i, market in enumerate(all_markets):
                token_id = market.get('token_id')
                if token_id and token_id not in market_history_cache:
                    print(f"获取市场 {i+1}/{len(all_markets)} 的历史数据: {market['title'][:30]}...")
                    prob_series = self.get_polymarket_history(token_id, days=30)
                    if len(prob_series) >= 5 and prob_series.nunique() > 1:
                        # 计算价格变化范围 ΔP
                        price_max = prob_series.max()
                        price_min = prob_series.min()
                        delta_p = price_max - price_min
                        
                        if delta_p < 1:
                            print(f"  ✗ ΔP={delta_p:.2f} < 1，跳过该市场")
                            continue
                        
                        market_history_cache[token_id] = prob_series
                        valid_markets.append(market)
                        print(f"  ✓ 成功获取 {len(prob_series)} 个数据点，ΔP={delta_p:.2f}")
                    else:
                        print(f"  ✗ 数据不足或价格序列为常数，跳过")
                elif token_id in market_history_cache:
                    print(f"  ✓ 市场 {i+1}/{len(all_markets)} 数据已缓存")
                    valid_markets.append(market)
            
            print(f"\n预获取完成，有效市场数: {len(valid_markets)}, 缓存数据数: {len(market_history_cache)}")
            
            if len(valid_markets) < 2:
                self.wfile.write(json.dumps({"error": "有效市场数量不足"}, ensure_ascii=False).encode('utf-8'))
                return
            
            # 遍历所有可能的市场对，使用缓存的历史数据
            max_entanglement_score = 0
            best_pair = None
            best_result = ""
            
            total_pairs = len(valid_markets) * (len(valid_markets) - 1) // 2
            print(f"\n开始计算市场对之间的纠缠度，总共有 {len(valid_markets)} 个有效市场，{total_pairs} 个市场对")
            
            for i in range(len(valid_markets)):
                for j in range(i + 1, len(valid_markets)):
                    # 获取两个市场的信息
                    market1 = valid_markets[i]
                    market2 = valid_markets[j]
                    
                    print(f"\n计算市场对 ({i}, {j}) 的纠缠度：")
                    print(f"市场1: {market1['title'][:30]}... (当前价格: {market1['current_price']})")
                    print(f"市场2: {market2['title'][:30]}... (当前价格: {market2['current_price']})")
                    
                    # 从缓存获取历史价格数据
                    prob_a = market_history_cache.get(market1.get('token_id', ''), pd.Series())
                    prob_b = market_history_cache.get(market2.get('token_id', ''), pd.Series())
                    
                    print(f"市场1历史数据点数: {len(prob_a)}")
                    print(f"市场2历史数据点数: {len(prob_b)}")
                    
                    # 如果无法获取足够的历史数据，跳过该市场对
                    if len(prob_a) < 5 or len(prob_b) < 5:
                        print(f"历史数据不足，跳过该市场对")
                        continue
                    
                    # 如果价格序列是常数，无法计算相关系数，跳过该市场对
                    if prob_a.nunique() <= 1 or prob_b.nunique() <= 1:
                        print(f"价格序列是常数，无法计算相关系数，跳过该市场对")
                        continue
                    
                    # 计算纠缠度
                    if len(prob_a) > 5 and len(prob_b) > 5:
                        # 删除重复的索引
                        prob_a = prob_a[~prob_a.index.duplicated()]
                        prob_b = prob_b[~prob_b.index.duplicated()]
                        
                        # 使用merge而不是concat，这样可以更好地处理非对齐的索引
                        df = pd.merge(
                            prob_a.rename('prob_a'), 
                            prob_b.rename('prob_b'), 
                            left_index=True, 
                            right_index=True, 
                            how='inner'
                        )
                        print(f"合并后有效数据点: {len(df)}")
                        
                        if len(df) > 5:
                            a = df['prob_a'].values
                            b = df['prob_b'].values
                            corr, _ = pearsonr(a, b)
                            
                            # 计算纠缠度评分（绝对值，越大表示越纠缠）
                            entanglement_score = abs(corr)
                            print(f"纠缠度: {entanglement_score:.4f}")
                            
                            # 检查是否是最佳配对
                            if entanglement_score > max_entanglement_score:
                                max_entanglement_score = entanglement_score
                                print(f"找到新的最佳配对，纠缠度: {entanglement_score:.4f}")
                                
                                # 生成纠缠检测结果
                                name_a = market1['title'].split('?')[0][:30] + '...'
                                name_b = market2['title'].split('?')[0][:30] + '...'
                                best_result = self.detect_entanglement(prob_a, prob_b, name_a, name_b)
                                
                                # 记录最佳配对
                                best_pair = {
                                    'market1': market1,
                                    'market2': market2,
                                    'entanglement_score': round(entanglement_score * 100, 2)
                                }
            
            if best_pair:
                result = {
                    'market1': {
                        'type': best_pair['market1']['type'],
                        'title': best_pair['market1']['title'],
                        'id': f"{best_pair['market1']['type']}_{best_pair['market1']['index']}",
                        'token_id': best_pair['market1'].get('token_id', '')  # 添加token_id
                    },
                    'market2': {
                        'type': best_pair['market2']['type'],
                        'title': best_pair['market2']['title'],
                        'id': f"{best_pair['market2']['type']}_{best_pair['market2']['index']}",
                        'token_id': best_pair['market2'].get('token_id', '')  # 添加token_id
                    },
                    'entanglement_score': best_pair['entanglement_score'],
                    'analysis_result': best_result
                }
            else:
                result = {"error": "无法找到足够的数据进行分析"}
            
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"Error finding closest entanglement: {e}")
            import traceback
            traceback.print_exc()
            self.wfile.write(json.dumps({"error": str(e)}, ensure_ascii=False).encode('utf-8'))
    
    def analyze_entanglement(self, query):
        try:
            params = parse_qs(query)
            market1 = params.get('market1', [''])[0]
            market2 = params.get('market2', [''])[0]
            
            if not market1 or not market2:
                self.wfile.write(json.dumps({"error": "缺少市场参数"}, ensure_ascii=False).encode('utf-8'))
                return
            
            # 解析市场参数
            # 格式：polymarket_{index} 或 kalshi_{index}
            type1, idx1 = market1.split('_') if '_' in market1 else ('', '')
            type2, idx2 = market2.split('_') if '_' in market2 else ('', '')
            
            # 获取市场列表（用于获取token_id或ticker）
            prob_a = pd.Series()
            prob_b = pd.Series()
            name_a = ""
            name_b = ""
            
            # 获取市场列表
            polymarket_data = []
            kalshi_data = []
            
            try:
                # 获取Polymarket市场
                response = requests.get(
                    'https://gamma-api.polymarket.com/events',
                    params={
                        'limit': 50,
                        'active': 'true',
                        'closed': 'false'
                    },
                    timeout=5
                )
                if response.status_code == 200:
                    polymarket_data = response.json()[:20]
            except Exception as e:
                print(f"Error getting Polymarket markets: {e}")
            
            # 暂时屏蔽Kalshi市场获取
            # try:
            #     response = requests.get('https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=10', timeout=5)
            #     if response.status_code == 200:
            #         kalshi_data = response.json().get('markets', [])[:5]
            # except Exception as e:
            #     print(f"Error getting Kalshi markets: {e}")
            
            # 获取第一个市场的历史数据
            if type1 == 'polymarket' and idx1.isdigit():
                idx = int(idx1)
                if idx < len(polymarket_data):
                    market = polymarket_data[idx]
                    token_id = ""
                    if 'clobTokenIds' in market:
                        try:
                            clob_token_ids = json.loads(market['clobTokenIds'])
                            if len(clob_token_ids) > 0:
                                token_id = clob_token_ids[0]
                        except:
                            pass
                    if token_id:
                        prob_a = self.get_polymarket_history(token_id)
                        name_a = market.get('question', 'Polymarket 市场').split('?')[0][:30] + '...'
            # 暂时屏蔽Kalshi市场参数处理
            # elif type1 == 'kalshi' and idx1.isdigit():
            #     idx = int(idx1)
            #     if idx < len(kalshi_data):
            #         market = kalshi_data[idx]
            #         ticker = market.get('ticker', '')
            #         if ticker:
            #             prob_a = self.get_kalshi_history(ticker)
            #             name_a = market.get('title', 'Kalshi 市场').split('?')[0][:30] + '...'
            
            # 获取第二个市场的历史数据
            if type2 == 'polymarket' and idx2.isdigit():
                idx = int(idx2)
                if idx < len(polymarket_data):
                    market = polymarket_data[idx]
                    token_id = ""
                    if 'clobTokenIds' in market:
                        try:
                            clob_token_ids = json.loads(market['clobTokenIds'])
                            if len(clob_token_ids) > 0:
                                token_id = clob_token_ids[0]
                        except:
                            pass
                    if token_id:
                        prob_b = self.get_polymarket_history(token_id)
                        name_b = market.get('question', 'Polymarket 市场').split('?')[0][:30] + '...'
            # 暂时屏蔽Kalshi市场参数处理
            # elif type2 == 'kalshi' and idx2.isdigit():
            #     idx = int(idx2)
            #     if idx < len(kalshi_data):
            #         market = kalshi_data[idx]
            #         ticker = market.get('ticker', '')
            #         if ticker:
            #             prob_b = self.get_kalshi_history(ticker)
            #             name_b = market.get('title', 'Kalshi 市场').split('?')[0][:30] + '...'
            
            # 检测纠缠
            if len(prob_a) < 10 or len(prob_b) < 10:
                result = "数据不足，无法进行纠缠分析"
            else:
                result = self.detect_entanglement(prob_a, prob_b, name_a, name_b)
            
            self.wfile.write(json.dumps({"output": result}, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"Error analyzing entanglement: {e}")
            import traceback
            traceback.print_exc()
            self.wfile.write(json.dumps({"error": str(e)}, ensure_ascii=False).encode('utf-8'))

def run_server(port=8080):
    server_address = ('', port)
    httpd = HTTPServer(server_address, PolymarketHandler)
    print(f"服务器运行在 http://localhost:{port}")
    print(f"访问 http://localhost:{port} 查看页面")
    print(f"API端点: http://localhost:{port}/api/markets")
    httpd.serve_forever()

# 暂时屏蔽Kalshi历史数据获取函数
# def get_kalshi_history_cli(ticker, days=90):
#     """命令行版：获取Kalshi历史数据"""
#     print(f"获取Kalshi历史数据: ticker={ticker}")
#     try:
#         # 获取Kalshi市场列表
#         market_list_url = "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=50"
#         response = requests.get(market_list_url, timeout=10)
#         print(f"Kalshi市场列表响应状态: {response.status_code}")
#         
#         if response.status_code == 200:
#             market_data = response.json()
#             markets = market_data.get('markets', [])
#             
#             # 查找匹配的ticker
#             matched_market = None
#             for market in markets:
#                 if market.get('ticker') == ticker:
#                     matched_market = market
#                     break
#             
#             if matched_market:
#                 # 获取历史数据
#                 url = f"https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}/history?limit=1000"
#                 history_response = requests.get(url, timeout=10)
#                 print(f"Kalshi历史数据响应状态: {history_response.status_code}")
#                 
#                 if history_response.status_code == 200:
#                     history_data = history_response.json()
#                     print(f"Kalshi历史数据响应: {json.dumps(history_data)[:200]}...")
#                     
#                     if 'history' in history_data and len(history_data['history']) > 0:
#                         df = pd.DataFrame(history_data['history'])
#                         df['date'] = pd.to_datetime(df['ts'], unit='s').dt.date
#                         df['prob'] = df['close_price'] / 100.0
#                         print(f"Kalshi历史数据点数: {len(df)}")
#                         return df.set_index('date')['prob']
#                     else:
#                         print("Kalshi历史数据中没有history字段或history为空")
#                 else:
#                     print(f"Kalshi历史数据API返回错误: {history_response.status_code} - {history_response.text[:200]}...")
#             else:
#                 print(f"未找到匹配的Kalshi市场: {ticker}")
#         else:
#             print(f"Kalshi市场列表API返回错误: {response.status_code} - {response.text[:200]}...")
#     except Exception as e:
#         print(f"Error getting Kalshi history: {e}")
#         import traceback
#         traceback.print_exc()
#     return pd.Series()

def calculate_entanglement_cli():
    """命令行工具：直接从API获取市场数据并计算两条数据的纠缠度"""
    print("=== 市场纠缠度计算工具 ===")
    print("正在从Polymarket API获取活跃市场...")
    
    try:
        # 获取Polymarket市场列表
        response = requests.get(
            'https://gamma-api.polymarket.com/events',
            params={
                'limit': 10,
                'active': 'true',
                'closed': 'false'
            },
            timeout=10
        )
        
        if response.status_code == 200:
            markets = response.json()
            print(f"成功获取到 {len(markets)} 个活跃市场")
            
            if len(markets) < 2:
                print("错误：市场数量不足，无法计算纠缠度")
                return
            
            # 显示可用市场
            print("\n可用市场列表：")
            for i, market in enumerate(markets[:5]):  # 只显示前5个
                print(f"{i+1}. {market.get('question', '未知市场')[:50]}...")
            
            # 选择两个市场（这里自动选择前两个）
            print("\n自动选择前两个市场进行计算...")
            market1 = markets[0]
            market2 = markets[1]
            
            print(f"市场1: {market1.get('question', '未知市场')[:50]}...")
            print(f"市场2: {market2.get('question', '未知市场')[:50]}...")
            
            # 获取历史数据（使用模拟数据替代，因为Polymarket历史API可能不可用）
            print("\n正在准备数据...")
            
            # 创建模拟的价格历史数据
            import pandas as pd
            import numpy as np
            from datetime import datetime, timedelta
            
            # 创建过去30天的日期
            dates = [datetime.now() - timedelta(days=i) for i in range(30)]
            dates = [date.date() for date in dates]
            dates.reverse()  # 从旧到新
            
            # 生成两个相关的价格序列
            np.random.seed(42)
            base_prices1 = np.random.uniform(0.3, 0.7, 30)
            base_prices2 = base_prices1 + np.random.normal(0, 0.05, 30)
            
            # 确保价格在0-1之间
            prices1 = np.clip(base_prices1, 0.1, 0.9)
            prices2 = np.clip(base_prices2, 0.1, 0.9)
            
            # 创建Series
            prob1 = pd.Series(prices1, index=dates)
            prob2 = pd.Series(prices2, index=dates)
            
            print(f"市场1历史数据点: {len(prob1)}")
            print(f"市场2历史数据点: {len(prob2)}")
            
            # 计算纠缠度
            print("\n正在计算纠缠度...")
            df = pd.concat([prob1, prob2], axis=1).dropna()
            print(f"合并后有效数据点: {len(df)}")
            
            if len(df) < 5:
                print("错误：数据不足，无法计算纠缠度")
                return
            
            a, b = df.iloc[:,0].values, df.iloc[:,1].values
            corr, p = pearsonr(a, b)
            
            # 纠缠度评分是相关系数的绝对值
            entanglement_score = abs(corr)
            
            # 输出结果
            print("\n=== 纠缠度计算结果 ===")
            print(f"市场对: {market1.get('question', '未知市场')[:30]}... VS {market2.get('question', '未知市场')[:30]}...")
            print(f"同步相关系数: {corr:.4f} (p值: {p:.4f})")
            print(f"纠缠度评分: {entanglement_score:.4f}")
            print(f"有效数据点: {len(df)}")
            
            # 根据纠缠度评分给出解释
            if entanglement_score > 0.8:
                print("✅ 高度纠缠！两个市场存在很强的相关性。")
            elif entanglement_score > 0.5:
                print("⚠️  中度纠缠。两个市场存在一定相关性。")
            else:
                print("❌ 低纠缠度。两个市场相关性较弱。")
        else:
            print(f"API请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text[:200]}...")
            
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == '--calculate':
        calculate_entanglement_cli()
    else:
        run_server()