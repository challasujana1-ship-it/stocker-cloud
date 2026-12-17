# STOCKER-A — Cloud-based Stock Trading Application

A beginner-friendly Flask college project with user registration/login, sample market watch, virtual cash, simulated buy/sell orders, portfolio holdings and transaction history. It can run locally with SQLite or use AWS DynamoDB when configured.

## Important project scope
This is a **paper-trading / educational demo**. It does not connect to a stock exchange, broker, payment system or live market feed. Prices are fixed sample values in `app.py`; no real money or real orders are involved. Do not use it for actual investing.

## 1. Requirements
- Windows 10/11
- Python 3.10 or newer
- VS Code (optional)
- AWS account only for cloud deployment

## 2. Run locally first (recommended)
1. Extract the ZIP.
2. Open the `stocker_a_project` folder in VS Code.
3. Open Terminal in that folder.
4. Create a virtual environment:
   ```powershell
   py -m venv venv
   ```
5. Activate it:
   ```powershell
   .\\venv\\Scripts\\activate
   ```
6. Install packages:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
7. Start the website:
   ```powershell
   python app.py
   ```
8. In Chrome open `http://127.0.0.1:5000`.
9. Register a user. Each new account starts with ₹1,00,000 virtual cash.

Local mode automatically uses `stocker_local.db` and does not require AWS credentials.

## 3. AWS DynamoDB setup
1. Sign in to AWS Console and select a region (example: `ap-south-1`, Mumbai).
2. Open **DynamoDB → Tables → Create table**.
3. Table name: `StockerA`
4. Partition key: `PK` (String)
5. Sort key: `SK` (String)
6. Choose on-demand / `PAY_PER_REQUEST` capacity if available, then create.
7. Configure AWS credentials for development using an IAM user/role with only the required DynamoDB table permissions. Never put access keys in Python source code or upload them to GitHub.
8. Set environment variables in PowerShell:
   ```powershell
   $env:AWS_REGION="ap-south-1"
   $env:DYNAMODB_TABLE="StockerA"
   $env:FLASK_SECRET_KEY="replace-with-a-long-random-secret"
   ```
9. Run `python app.py`. The app will now use DynamoDB rather than SQLite.

Alternatively, after setting AWS credentials and region, run `python create_table.py` to create the table automatically. Do not run both manual table creation and the script unless you understand the duplicate-table message.

## 4. DynamoDB data design
One table uses a composite primary key:
- User profile: `PK=USER#email`, `SK=PROFILE`
- Holding: `PK=USER#email`, `SK=HOLDING#SYMBOL`
- Transaction: `PK=USER#email`, `SK=TX#timestamp#unique-id`

## 5. Deploy on AWS EC2 (overview)
1. Launch an Amazon Linux EC2 instance.
2. Create and attach an EC2 IAM role with least-privilege access to the `StockerA` DynamoDB table. Prefer an instance role over saved access keys.
3. In the EC2 security group, allow SSH (port 22) only from your IP. For a quick test, allow HTTP port 5000 only from your IP; for a proper deployment use Nginx + Gunicorn on port 80/443.
4. Connect to EC2 using SSH.
5. Install Python, Git and pip, copy/upload this project folder, then install dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
6. Set `AWS_REGION`, `DYNAMODB_TABLE`, and a strong `FLASK_SECRET_KEY`.
7. Start for a basic test:
   ```bash
   python app.py
   ```
8. Visit `http://EC2-PUBLIC-IP:5000` while the temporary security-group rule is enabled.

For a college demonstration this basic run is enough to understand the architecture. For public production access, configure Gunicorn + Nginx + HTTPS, a process manager, secure secret storage, input/rate limiting, backups, and security review. Do not expose Flask's debug server publicly. In `app.py`, set `debug=False` or run with a production WSGI server.

## 6. Project structure
```text
stocker_a_project/
├── app.py
├── storage.py
├── create_table.py
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── register.html
│   ├── login.html
│   └── dashboard.html
└── static/
    └── style.css
```

## 7. Main modules
- Authentication: registration, login, logout, password hashing.
- Market watch: sample stock symbols and prices.
- Trading: virtual buy/sell validation.
- Portfolio: holdings, cash balance and portfolio value.
- Transaction history: recent simulated trades.
- Storage: SQLite locally; DynamoDB in AWS mode.

## 8. Limitations / next improvements
- Prices are static demo values, not real-time.
- The trade workflow is for a single-user learning demo and is not a production brokerage ledger.
- Before production, use atomic DynamoDB transactions/conditional updates for cash and holdings, CSRF protection, stronger account controls, HTTPS, audit logging, and security testing.
