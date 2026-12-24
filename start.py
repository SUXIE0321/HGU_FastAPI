"""一键启动后端与 Streamlit 前端。"""

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from app.config import config

ROOT_DIR = Path(__file__).resolve().parent


def wait_for_backend(url: str, timeout: float = 20.0) -> bool:
    """等待后端健康检查通过。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=1) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(0.5)
    return False


def terminate(proc: subprocess.Popen):
    """尽量优雅地结束后台子进程。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    if not config.DEEPSEEK_API_KEY:
        print("⚠️ 未检测到 DEEPSEEK_API_KEY，请先复制 .env.example 为 .env 并填写密钥")

    backend_url = f"http://{config.HOST}:{config.PORT}"
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["BACKEND_URL"] = backend_url

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        config.HOST,
        "--port",
        str(config.PORT),
    ]
    frontend_cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "frontend/streamlit_app.py",
        "--server.port",
        str(config.FRONTEND_PORT),
        "--browser.gatherUsageStats",
        "false",
    ]

    processes: list[subprocess.Popen] = []
    try:
        print("🚀 正在启动后端...")
        backend = subprocess.Popen(backend_cmd, cwd=ROOT_DIR, env=env)
        processes.append(backend)

        if not wait_for_backend(backend_url):
            print("❌ 后端启动失败，请检查端口是否被占用或依赖是否安装完整")
            return 1

        print(f"✅ 后端已启动：{backend_url}  （API 文档：{backend_url}/docs）")
        print("🚀 正在启动 Streamlit 前端...")
        frontend = subprocess.Popen(frontend_cmd, cwd=ROOT_DIR, env=env)
        processes.append(frontend)
        print(
            f"✅ 前端已启动：http://localhost:{config.FRONTEND_PORT}\n"
            "按 Ctrl+C 可同时关闭前后端服务"
        )

        while True:
            for proc in processes:
                code = proc.poll()
                if code is not None:
                    print(f"⚠️ 有服务已退出（退出码 {code}），正在停止其余服务")
                    return code
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n🛑 收到退出信号，正在关闭服务...")
        return 0
    finally:
        for proc in processes:
            terminate(proc)


if __name__ == "__main__":
    raise SystemExit(main())
