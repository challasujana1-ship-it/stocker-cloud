import os
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from storage import Store

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret-before-deployment")
store = Store()

# Demonstration prices only. This project does NOT connect to a broker or execute real trades.
STOCKS = {
    "TCS": {"name": "Tata Consultancy Services", "price": Decimal("3850.00")},
    "INFY": {"name": "Infosys", "price": Decimal("1580.00")},
    "RELIANCE": {"name": "Reliance Industries", "price": Decimal("1260.00")},
    "HDFCBANK": {"name": "HDFC Bank", "price": Decimal("1740.00")},
    "ITC": {"name": "ITC Limited", "price": Decimal("430.00")},
    "WIPRO": {"name": "Wipro", "price": Decimal("295.00")},
}

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "email" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.template_filter("money")
def money(value):
    return f"₹{Decimal(str(value)):,.2f}"

@app.route("/")
def home():
    if session.get("email"):
        return redirect(url_for("dashboard"))
    return render_template("home.html", stocks=STOCKS)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter your name, valid email, and a password of at least 6 characters.", "danger")
            return render_template("register.html")
        if store.get_user(email):
            flash("An account with this email already exists.", "danger")
            return render_template("register.html")
        store.create_user(email, {"name": name, "password": generate_password_hash(password), "cash": "100000.00"})
        flash("Account created! You received ₹1,00,000 virtual cash for practice.", "success")
        session["email"] = email
        session["name"] = name
        return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = store.get_user(email)
        if user and check_password_hash(user["password"], request.form.get("password", "")):
            session["email"] = email
            session["name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    user = store.get_user(session["email"])
    holdings = store.get_holdings(session["email"])
    transactions = store.get_transactions(session["email"])[:8]
    portfolio_value = sum((Decimal(v["quantity"]) * STOCKS.get(k, {"price": Decimal("0")})["price"] for k, v in holdings.items()), Decimal("0"))
    return render_template("dashboard.html", stocks=STOCKS, user=user, holdings=holdings,
                           transactions=transactions, portfolio_value=portfolio_value)

@app.route("/trade", methods=["POST"])
@login_required
def trade():
    symbol = request.form.get("symbol", "").upper()
    side = request.form.get("side", "").lower()
    try:
        quantity = int(request.form.get("quantity", "0"))
    except ValueError:
        quantity = 0
    if symbol not in STOCKS or side not in ("buy", "sell") or quantity <= 0 or quantity > 100000:
        flash("Please enter a valid stock and quantity.", "danger")
        return redirect(url_for("dashboard"))
    price = STOCKS[symbol]["price"]
    total = price * quantity
    user = store.get_user(session["email"])
    holdings = store.get_holdings(session["email"])
    owned = int(holdings.get(symbol, {}).get("quantity", 0))
    cash = Decimal(user["cash"])
    if side == "buy":
        if total > cash:
            flash("Not enough virtual cash for this purchase.", "danger")
            return redirect(url_for("dashboard"))
        store.set_cash(session["email"], cash - total)
        store.set_holding(session["email"], symbol, owned + quantity)
    else:
        if quantity > owned:
            flash(f"You only own {owned} shares of {symbol}.", "danger")
            return redirect(url_for("dashboard"))
        store.set_cash(session["email"], cash + total)
        store.set_holding(session["email"], symbol, owned - quantity)
    store.add_transaction(session["email"], {
        "symbol": symbol, "side": side.upper(), "quantity": str(quantity),
        "price": str(price), "total": str(total)
    })
    flash(f"{side.title()} order completed in paper-trading mode: {quantity} {symbol}.", "success")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
