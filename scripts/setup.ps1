<#
.SYNOPSIS
    OmniAgent one-click setup script.
    Sets up all infrastructure (MySQL, Redis, MinIO) via Docker,
    installs dependencies, and creates config.yaml.
.DESCRIPTION
    Run this script once to set up everything needed for OmniAgent.
    Prerequisites: Docker Desktop, Python 3.11+, Node.js 18+
.EXAMPLE
    .\scripts\setup.ps1
#>

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

Write-Host @"
╔══════════════════════════════════════════════╗
║        OmniAgent Setup Script                 ║
║        One-click environment setup             ║
╚══════════════════════════════════════════════╝
"@ -ForegroundColor Cyan

# ============================================================
# Step 0: Check prerequisites
# ============================================================
Write-Host "`n[Step 0] Checking prerequisites..." -ForegroundColor Yellow

$allOk = $true

try {
    docker --version 2>&1 | Out-Null
    Write-Host "  [OK] Docker" -ForegroundColor Green
} catch {
    Write-Host "  [MISSING] Docker - please install Docker Desktop from https://docker.com" -ForegroundColor Red
    $allOk = $false
}

try {
    $pythonVer = python --version 2>&1
    Write-Host "  [OK] Python: $pythonVer" -ForegroundColor Green
} catch {
    Write-Host "  [MISSING] Python 3.11+ - please install from https://python.org" -ForegroundColor Red
    $allOk = $false
}

try {
    $nodeVer = node --version 2>&1
    Write-Host "  [OK] Node.js: $nodeVer" -ForegroundColor Green
} catch {
    Write-Host "  [MISSING] Node.js 18+ - please install from https://nodejs.org" -ForegroundColor Red
    $allOk = $false
}

if (-not $allOk) {
    Write-Host "`nPlease install missing prerequisites and re-run this script." -ForegroundColor Red
    exit 1
}

# ============================================================
# Step 1: Stop any native MinIO (port 9000 conflict)
# ============================================================
Write-Host "`n[Step 1] Stopping any native MinIO process..." -ForegroundColor Yellow
$minioProcess = Get-Process -Name "minio" -ErrorAction SilentlyContinue
if ($minioProcess) {
    Stop-Process -Name "minio" -Force -ErrorAction SilentlyContinue
    Write-Host "  Stopped native minio.exe (will use Docker MinIO instead)" -ForegroundColor Green
} else {
    Write-Host "  No native MinIO process found" -ForegroundColor Gray
}

# ============================================================
# Step 2: Start Docker infrastructure
# ============================================================
Write-Host "`n[Step 2] Starting Docker containers (MySQL, Redis, MinIO)..." -ForegroundColor Yellow

Push-Location $ProjectRoot
try {
    docker compose down --remove-orphans 2>&1 | Out-Null
    docker compose up -d
    Write-Host "  Containers started, waiting for healthy status..." -ForegroundColor Gray
    
    # Wait for all services to be healthy (max 90 seconds)
    $maxWait = 90
    $waited = 0
    do {
        Start-Sleep -Seconds 3
        $waited += 3
        $mysqlHealthy = (docker inspect --format='{{.State.Health.Status}}' omniagent-mysql 2>$null) -eq "healthy"
        $redisHealthy = (docker inspect --format='{{.State.Health.Status}}' omniagent-redis 2>$null) -eq "healthy"
        $minioHealthy = (docker inspect --format='{{.State.Health.Status}}' omniagent-minio 2>$null) -eq "healthy"
        Write-Host "  Waiting... MySQL=$mysqlHealthy Redis=$redisHealthy MinIO=$minioHealthy ($waited s)" -ForegroundColor Gray
    } until (($mysqlHealthy -and $redisHealthy -and $minioHealthy) -or ($waited -ge $maxWait))

    if ($mysqlHealthy -and $redisHealthy -and $minioHealthy) {
        Write-Host "  [OK] All Docker services are healthy!" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Some services may not be healthy yet. Check: docker compose ps" -ForegroundColor Yellow
    }
} finally {
    Pop-Location
}

# ============================================================
# Step 3: Create / Update config.yaml
# ============================================================
Write-Host "`n[Step 3] Setting up config.yaml..." -ForegroundColor Yellow

$configDir = Join-Path $ProjectRoot "src\backend\agentchat"
$exampleConfig = Join-Path $configDir "config.example.yaml"
$configFile = Join-Path $configDir "config.yaml"

if (-not (Test-Path $configFile)) {
    Write-Host "  Creating config.yaml from config.example.yaml..." -ForegroundColor Gray
    Copy-Item $exampleConfig $configFile
    
    # Update with Docker credentials
    $content = Get-Content $configFile -Raw
    
    # MySQL
    $content = $content -replace 'mysql\+pymysql://agentchat_user:.*?@', 'mysql+pymysql://agentchat_user:agentchat_pass@'
    $content = $content -replace 'mysql\+aiomysql://agentchat_user:.*?@', 'mysql+aiomysql://agentchat_user:agentchat_pass@'
    
    # Redis (already correct, but ensure)
    $content = $content -replace 'redis://.*?$', 'redis://localhost:6379'
    
    # MinIO
    $content = $content -replace 'access_key_id: "example-minio-access-key-id"', 'access_key_id: "minioadmin"'
    $content = $content -replace 'access_key_secret: "example-minio-access-key-secret"', 'access_key_secret: "minioadmin"'
    
    Set-Content $configFile $content -NoNewline
    Write-Host "  [OK] config.yaml created with Docker credentials" -ForegroundColor Green
} else {
    Write-Host "  config.yaml already exists, skipping..." -ForegroundColor Gray
}

# ============================================================
# Step 4: Install Python dependencies
# ============================================================
Write-Host "`n[Step 4] Installing Python dependencies..." -ForegroundColor Yellow
$reqFile = Join-Path $ProjectRoot "requirements.txt"
pip install -r $reqFile --quiet
Write-Host "  [OK] Python dependencies installed" -ForegroundColor Green

# ============================================================
# Step 5: Install Node.js dependencies
# ============================================================
Write-Host "`n[Step 5] Installing Node.js dependencies..." -ForegroundColor Yellow
$frontendDir = Join-Path $ProjectRoot "src\frontend"
Push-Location $frontendDir
try {
    npm install --silent
    Write-Host "  [OK] Node.js dependencies installed" -ForegroundColor Green
} finally {
    Pop-Location
}

# ============================================================
# Done!
# ============================================================
Write-Host @"

╔══════════════════════════════════════════════╗
║           Setup Complete!                     ║
╚══════════════════════════════════════════════╝

  Infrastructure (Docker):
    MySQL  : localhost:3306  (agentchat_user / agentchat_pass)
    Redis  : localhost:6379
    MinIO  : localhost:9000  (API)  localhost:9001  (Console)
             (minioadmin / minioadmin)

  Dependencies installed:
    Python : pip install -r requirements.txt  ✅
    Node.js: npm install (src/frontend)       ✅

  To start the application:
    python scripts/start.py

  To stop Docker services:
    docker compose down

  To view Docker logs:
    docker compose logs -f

  IMPORTANT: Edit src/backend/agentchat/config.yaml
  and replace "example-dashscope-api-key" with your
  real DashScope API key from:
  https://dashscope.console.aliyun.com

"@ -ForegroundColor Cyan
