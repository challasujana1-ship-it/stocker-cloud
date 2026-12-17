import os, sqlite3, uuid
from datetime import datetime, timezone
from decimal import Decimal

DB_FILE = os.environ.get("SQLITE_PATH", "stocker_local.db")

class Store:
    """Uses DynamoDB when AWS_REGION is configured; otherwise SQLite for local learning."""
    def __init__(self):
        self.aws = bool(os.environ.get("AWS_REGION"))
        if self.aws:
            import boto3
            self.table = boto3.resource("dynamodb", region_name=os.environ["AWS_REGION"]).Table(
                os.environ.get("DYNAMODB_TABLE", "StockerA")
            )
        else:
            self._init_sqlite()

    def _connect(self):
        con = sqlite3.connect(DB_FILE)
        con.row_factory = sqlite3.Row
        return con

    def _init_sqlite(self):
        with self._connect() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS users
                (email TEXT PRIMARY KEY, name TEXT, password TEXT, cash TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS holdings
                (email TEXT, symbol TEXT, quantity TEXT, PRIMARY KEY(email,symbol))""")
            c.execute("""CREATE TABLE IF NOT EXISTS transactions
                (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT, symbol TEXT, side TEXT,
                 quantity TEXT, price TEXT, total TEXT, created TEXT)""")

    def get_user(self, email):
        if self.aws:
            r = self.table.get_item(Key={"PK": f"USER#{email}", "SK": "PROFILE"}).get("Item")
            return {k: str(v) for k, v in r.items() if k in ("name","password","cash")} if r else None
        with self._connect() as c:
            r = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            return dict(r) if r else None

    def create_user(self, email, data):
        if self.aws:
            self.table.put_item(Item={"PK": f"USER#{email}", "SK":"PROFILE", **data})
        else:
            with self._connect() as c:
                c.execute("INSERT INTO users VALUES (?,?,?,?)",
                          (email, data["name"], data["password"], data["cash"]))

    def set_cash(self, email, cash):
        value = str(cash.quantize(Decimal("0.01")))
        if self.aws:
            self.table.update_item(Key={"PK":f"USER#{email}","SK":"PROFILE"},
                UpdateExpression="SET cash = :v", ExpressionAttributeValues={":v":value})
        else:
            with self._connect() as c:
                c.execute("UPDATE users SET cash=? WHERE email=?", (value,email))

    def get_holdings(self, email):
        if self.aws:
            r = self.table.query(KeyConditionExpression="PK = :p AND begins_with(SK, :s)",
                ExpressionAttributeValues={":p":f"USER#{email}",":s":"HOLDING#"})
            return {i["symbol"]: {"quantity": str(i["quantity"])} for i in r.get("Items", [])}
        with self._connect() as c:
            rows = c.execute("SELECT symbol,quantity FROM holdings WHERE email=?", (email,)).fetchall()
            return {r["symbol"]: {"quantity":r["quantity"]} for r in rows}

    def set_holding(self, email, symbol, quantity):
        if self.aws:
            key={"PK":f"USER#{email}","SK":f"HOLDING#{symbol}"}
            if quantity <= 0:
                self.table.delete_item(Key=key)
            else:
                self.table.put_item(Item={**key,"symbol":symbol,"quantity":str(quantity)})
        else:
            with self._connect() as c:
                if quantity <= 0:
                    c.execute("DELETE FROM holdings WHERE email=? AND symbol=?", (email,symbol))
                else:
                    c.execute("""INSERT INTO holdings VALUES (?,?,?)
                        ON CONFLICT(email,symbol) DO UPDATE SET quantity=excluded.quantity""",
                        (email,symbol,str(quantity)))

    def add_transaction(self, email, data):
        created=datetime.now(timezone.utc).isoformat()
        if self.aws:
            self.table.put_item(Item={"PK":f"USER#{email}","SK":f"TX#{created}#{uuid.uuid4().hex[:8]}",
                                      **data,"created":created})
        else:
            with self._connect() as c:
                c.execute("""INSERT INTO transactions(email,symbol,side,quantity,price,total,created)
                    VALUES (?,?,?,?,?,?,?)""",
                    (email,data["symbol"],data["side"],data["quantity"],data["price"],data["total"],created))

    def get_transactions(self, email):
        if self.aws:
            r=self.table.query(KeyConditionExpression="PK = :p AND begins_with(SK, :s)",
                ExpressionAttributeValues={":p":f"USER#{email}",":s":"TX#"}, ScanIndexForward=False, Limit=30)
            return [{k:str(v) for k,v in i.items() if k in ("symbol","side","quantity","price","total","created")}
                    for i in r.get("Items",[])]
        with self._connect() as c:
            rows=c.execute("SELECT symbol,side,quantity,price,total,created FROM transactions WHERE email=? ORDER BY id DESC LIMIT 30",
                           (email,)).fetchall()
            return [dict(r) for r in rows]
