from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
import jwt
from config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, pwd_context, get_db_connection

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TradeOrder(BaseModel):
    symbol: str
    order_type: str
    quantity: int

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token details")
        return email
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

@router.post("/api/auth/register")
def register(user: UserRegister):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE email = %s;", (user.email,))
    if cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_pass = hash_password(user.password)
    cur.execute("INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s);", (user.name, user.email, hashed_pass))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "User registered successfully"}

@router.post("/api/auth/login")
def login(user: UserLogin):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email = %s;", (user.email,))
    db_user = cur.fetchone()
    cur.close()
    conn.close()
    
    if not db_user or not verify_password(user.password, db_user['password_hash']):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    
    access_token = create_access_token(data={"sub": db_user['email']})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/api/user/profile")
def get_profile(current_user_email: str = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    
    base_balance = 25450.75
    total_pnl = 0.0
    
    cur.execute("SELECT * FROM user_orders;")
    orders = cur.fetchall()
    
    cur.execute("SELECT symbol, price FROM market_data;")
    market_rates = {row['symbol']: float(row['price']) for row in cur.fetchall()}
    
    open_positions = 0
    total_trades = len(orders)
    
    for order in orders:
        sym = order['symbol']
        qty = order['quantity']
        exec_price = float(order['execution_price'])
        current_market_price = market_rates.get(sym, exec_price)
        
        if order['order_type'] == "BUY":
            base_balance -= (qty * exec_price)
            trade_pnl = (current_market_price - exec_price) * qty
            total_pnl += trade_pnl
            open_positions += 1
        elif order['order_type'] == "SELL":
            base_balance += (qty * exec_price)
            trade_pnl = (exec_price - current_market_price) * qty
            total_pnl += trade_pnl
            
    cur.close()
    conn.close()
    return {
        "profile": {"name": "Haider", "email": current_user_email},
        "widgets": {
            "account_balance": round(base_balance, 2),
            "today_pnl": round(total_pnl, 2),
            "open_positions": open_positions,
            "total_trades": total_trades
        }
    }

@router.get("/api/market/stocks")
def get_all_stocks():
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, symbol, price, volume, timestamp FROM market_data ORDER BY symbol ASC;")
        stocks = cur.fetchall()
        return stocks
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@router.post("/api/market/order")
def execute_order(order: TradeOrder, current_user: str = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT price FROM market_data WHERE symbol = %s;", (order.symbol.upper(),))
        stock = cur.fetchone()
        if not stock:
            raise HTTPException(status_code=404, detail="Symbol not found in market pool")
            
        current_price = float(stock['price'])
        
        cur.execute("""
            INSERT INTO user_orders (symbol, order_type, quantity, execution_price)
            VALUES (%s, %s, %s, %s);
        """, (order.symbol.upper(), order.order_type.upper(), order.quantity, current_price))
        
        conn.commit()
        return {"status": "success", "message": f"Order executed at Rs {current_price}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()