import subprocess
import os
import shutil

temp_dir = os.path.join(os.environ.get("LOCALAPPDATA", "C:\\Users\\skdee\\AppData\\Local"), "Temp", "mysql84_test_k8")
if os.path.exists(temp_dir):
    shutil.rmtree(temp_dir, ignore_errors=True)

os.makedirs(temp_dir, exist_ok=True)
mysqld_exe = r"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe"

print(f"Initializing MySQL data dir at: {temp_dir}")
cmd = [mysqld_exe, "--initialize-insecure", f"--datadir={temp_dir}", "--console"]
res = subprocess.run(cmd, capture_output=True, text=True)
print("Exit code:", res.returncode)
print("STDOUT:", res.stdout[-1000:] if res.stdout else "")
print("STDERR:", res.stderr[-1000:] if res.stderr else "")
