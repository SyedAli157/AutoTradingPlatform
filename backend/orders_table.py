import psycopg2

def create_orders_table():
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="trading_db",
            user="postgres",
            password="12345678"
        )
        cur = conn.cursor()
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_orders (
                id SERIAL PRIMARY KEY,
                symbol VARCHAR(12) NOT NULL,
                order_type VARCHAR(10) NOT NULL,
                quantity INT NOT NULL,
                execution_price DECIMAL(10, 2) NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        print(" Success: user_orders transaction table deployed successfully!")
        cur.close()
        conn.close()
    except Exception as e:
        print(f" Table Setup Error: {str(e)}")

if __name__ == "__main__":
    create_orders_table()