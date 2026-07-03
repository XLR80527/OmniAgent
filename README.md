# 🚀 OmniAgent Quick Start Guide

This guide walks through setting up OmniAgent from a fresh clone — infrastructure, dependencies, and launch.

---

## 📋 Prerequisites

You must have these installed **before** running setup:

| Tool | Version | Check |
|------|---------|-------|
| **Docker Desktop** | Latest | `docker --version` |
| **Python** | 3.11+ | `python --version` |
| **Node.js + npm** | 18+ | `node --version` |

---

## ⚡ Quick Setup (One Command)

From the project root, run:

```powershell
.\scripts\setup.ps1
```

This script will automatically:
1. ✅ Check that Docker, Python, and Node.js are installed
2. ✅ Start Docker containers: **MySQL**, **Redis**, **MinIO**
3. ✅ Create `config.yaml` from `config.example.yaml` (with Docker credentials pre-filled)
4. ✅ Install Python dependencies (`pip install -r requirements.txt`)
5. ✅ Install Node.js dependencies (`npm install` in `src/frontend/`)

---

## 🔑 Configure API Key (Required)

After setup, edit `src/backend/agentchat/config.yaml` and replace the placeholder API key:

```yaml
multi_models:
  conversation_model:
    api_key: "sk-your-real-dashscope-key"   # ← Replace this
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1" #替换成自己的阿里云base url
```

Get your key from: **[dashscope.console.aliyun.com](https://dashscope.console.aliyun.com)**

All model entries under `multi_models` can share the same API key.

---

## 🟢 Start the Application

```powershell
python scripts/start.py
```

This will:
1. 🧹 Auto-clean port `7860` if a previous instance is still running
2. 🚀 Start the **backend** (FastAPI + Uvicorn) on `http://127.0.0.1:7860`
3. 🚀 Start the **frontend** (Vite + Vue) on `http://localhost:8090`

---

## 🛑 Stop the Application

Press **`Ctrl + C`** in the terminal — both services will shut down gracefully.

---

## 🗄️ Infrastructure Management

```powershell
# Stop Docker containers (data is preserved in volumes)
docker compose down

# Restart Docker containers
docker compose up -d

# View container logs
docker compose logs -f

# Completely reset (WARNING: deletes all database data!)
docker compose down -v
```

---

## 📁 Project Structure

```
OmniAgent/
├── docker-compose.yml          # Infrastructure: MySQL, Redis, MinIO
├── requirements.txt            # Python dependencies
├── scripts/
│   ├── setup.ps1               # One-click initial setup
│   ├── start.py                # Start backend + frontend
│   └── README.md               # This file
└── src/
    ├── backend/
    │   └── agentchat/
    │       ├── config.example.yaml   # Template config (committed)
    │       ├── config.yaml           # Your config (gitignored)
    │       ├── config/
    │       │   ├── mcp_server.example.json  # Template (committed)
    │       │   └── mcp_server.json          # Your MCP config (gitignored)
    │       └── mcp_servers/         # Built-in MCP server examples
    │           ├── arxiv/
    │           ├── lark_mcp/
    │           └── weather/
    └── frontend/
```

---

## 🔧 Optional: Add MCP Servers

The project includes 3 built-in MCP server examples. To use one:

```bash
# Example: Start the arXiv MCP server
cd src/backend/agentchat/mcp_servers/arxiv
python mcp_arxiv.py --transport sse --port 8002
```

Then add an entry to `src/backend/agentchat/config/mcp_server.json` and restart.

---

## ❗ Troubleshooting

| Problem | Fix |
|---------|-----|
| `port 7860 already in use` | `start.py` now auto-cleans; if still stuck, restart your terminal |
| `401 Unauthorized` from DashScope | Your API key in `config.yaml` is invalid or expired |
| MySQL connection refused | Run `docker compose up -d` to start containers |
| `vite: command not found` | Run `npm install` in `src/frontend/` |
| Docker containers not healthy | Run `docker compose ps` to check status |


---

## ❓ 常见问题

**Q: 提示 `npm` 不是内部或外部命令？**
A: 请检查是否安装了 Node.js，并将其添加到了系统环境变量中。

**Q: 依赖安装失败？**
A: 请检查根目录下是否存在 `requestment.txt` 文件，且内容格式正确。
