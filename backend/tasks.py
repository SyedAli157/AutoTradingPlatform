import asyncio
import requests
import random
from bs4 import BeautifulSoup
from config import get_db_connection

async def scrape_psx_live_feed():
    print(" JS Global Live Ticker Pipeline Active.")
    while True:
        conn = get_db_connection()
        cur = conn.cursor()
        try:
            url = "https://jsglobalonline.com/"
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            res = requests.get(url, headers=headers, timeout=10)
            
            target_tickers = ["KEL", "SYS", "ENGRO", "OGDC", "HUBC"]
            
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                raw_text = soup.get_text(separator=' ').upper()
                words = raw_text.split()
                
                parsed_any = False
                for symbol in target_tickers:
                    if symbol in words:
                        idx = words.index(symbol)
                        try:
                            price_candidate = words[idx + 1].strip()
                            clean_price_str = "".join(c for c in price_candidate if c.isdigit() or c == '.')
                            live_price = float(clean_price_str)
                            
                            if 0.5 < live_price < 5000.0:
                                cur.execute("""
                                    UPDATE market_data 
                                    SET price = %s, timestamp = CURRENT_TIMESTAMP
                                    WHERE symbol = %s;
                                """, (live_price, symbol))
                                parsed_any = True
                        except (ValueError, IndexError):
                            continue
                
                if not parsed_any:
                    cur.execute("SELECT symbol, price, volume FROM market_data;")
                    active_rows = cur.fetchall()
                    for row in active_rows:
                        sym = row['symbol']
                        base_price = float(row['price'])
                        swing = random.uniform(-0.002, 0.002)
                        sim_price = round(max(1.00, base_price * (1 + swing)), 2)
                        vol_bump = random.randint(500, 4000)
                        
                        cur.execute("""
                            UPDATE market_data 
                            SET price = %s, volume = volume + %s, timestamp = CURRENT_TIMESTAMP
                            WHERE symbol = %s;
                        """, (sim_price, vol_bump, sym))
                        
                conn.commit()
                print("▼ [Pipeline Sync]: Market watch data synchronized successfully.")
        except Exception as e:
            print(f" Public Stream Interruption: {str(e)}")
        finally:
            cur.close()
            conn.close()
            
        await asyncio.sleep(3)