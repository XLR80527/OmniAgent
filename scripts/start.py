import subprocess
import os
import sys
import time
import platform
import socket

# --- 路径设置 ---
# SCRIPT_DIR: .../AgentChat/scripts
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# PROJECT_ROOT: .../AgentChat (项目根目录)
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
# BASE_DIR: .../AgentChat/src
BASE_DIR = os.path.join(PROJECT_ROOT, "src")

BACKEND_DIR = os.path.join(BASE_DIR, "backend")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

# 系统判断
IS_WINDOWS = platform.system() == 'Windows'

# 后端端口
BACKEND_PORT = 7860

processes = []


def kill_port(port: int):
    """清理占用指定端口的进程"""
    try:
        if IS_WINDOWS:
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True, text=True, shell=True
            )
            for line in result.stdout.splitlines():
                if f":{port}" in line and "LISTENING" in line:
                    parts = line.strip().split()
                    pid = parts[-1]
                    subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True, shell=True)
                    print(f"🧹 已清理端口 {port} 上的旧进程 (PID: {pid})")
        else:
            result = subprocess.run(
                ["lsof", "-ti", f":{port}"],
                capture_output=True, text=True
            )
            pids = result.stdout.strip().split()
            for pid in pids:
                if pid:
                    os.kill(int(pid), 9)
                    print(f"🧹 已清理端口 {port} 上的旧进程 (PID: {pid})")
    except Exception:
        pass  # 端口未被占用或无法清理，忽略


def start_services():
    """启动后端和前端"""
    try:
        # --- 启动后端 ---
        print(f"🚀 [Step 1] 启动后端 (cwd: {BACKEND_DIR})...")
        if not os.path.exists(BACKEND_DIR):
            print(f"❌ 错误：找不到后端目录 {BACKEND_DIR}")
            return

        backend_process = subprocess.Popen(
            ["uvicorn", "agentchat.main:app", "--port", str(BACKEND_PORT)],
            cwd=BACKEND_DIR,
            shell=False
        )
        processes.append(backend_process)

        time.sleep(2)

        # --- 启动前端 ---
        print(f"🚀 [Step 2] 启动前端 (cwd: {FRONTEND_DIR})...")
        if not os.path.exists(FRONTEND_DIR):
            print(f"❌ 错误：找不到前端目录 {FRONTEND_DIR}")
            return

        npm_cmd = "npm"
        frontend_process = subprocess.Popen(
            [npm_cmd, "run", "dev"],
            cwd=FRONTEND_DIR,
            shell=IS_WINDOWS
        )
        processes.append(frontend_process)

        print("\n✨ 服务已启动！日志将混合显示在下方。")
        print("🛑 按 Ctrl+C 可停止服务。\n")

        while True:
            time.sleep(1)
            if backend_process.poll() is not None:
                print("⚠️ 后端服务已退出。")
                break
            if frontend_process.poll() is not None:
                print("⚠️ 前端服务已退出。")
                break

    except KeyboardInterrupt:
        print("\n🛑 接收到停止信号...")
    finally:
        cleanup()


def cleanup():
    print("🧹 正在关闭后台服务...")
    for p in processes:
        if p.poll() is None:
            p.terminate()
    print("👋 再见！")


if __name__ == "__main__":
    if not os.path.exists(BASE_DIR):
        print(f"❌ 错误：找不到 src 文件夹 {BASE_DIR}")
        sys.exit(1)

    kill_port(BACKEND_PORT)
    start_services()