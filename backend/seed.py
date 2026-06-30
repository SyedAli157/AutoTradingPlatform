import psycopg2

def seed_live_tickers():
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="trading_db",
            user="postgres",
            password="12345678"
        )
        cur = conn.cursor()
        
        query = """
        INSERT INTO market_data (symbol, price, volume) VALUES 
        ('WTL', 1.26, 8500000),
        ('MLCF', 107.30, 2300000),
        ('TOMCL', 45.34, 1400000),
        ('PAEL', 45.14, 3100000)
        ON CONFLICT (symbol) DO NOTHING;
        """
        
        cur.execute(query)
        conn.commit()
        print(" Success: WTL, MLCF, TOMCL, and PAEL injected directly into trading_db!")
        
        cur.close()
        conn.close()
    except Exception as e:
        print(f" Database Insertion Error: {str(e)}")

if __name__ == "__main__":
    seed_live_tickers()