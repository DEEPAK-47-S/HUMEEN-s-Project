import os
import subprocess
import sys

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]

env = os.environ.copy()
env["DATABASE_URL"] = f"mysql+pymysql://humeen_app:{mysql_pass}@127.0.0.1:3307/humeen_prod"
env["ENVIRONMENT"] = "development"

cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
subprocess.run(cmd, cwd="backend", env=env)
