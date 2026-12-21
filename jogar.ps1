<#
  Sobe o Magical Athlete Online numa porta só (servidor + site), pronto para
  jogar sozinho contra a CPU ou com amigos na mesma rede.

  Uso (PowerShell, na pasta do projeto):
      .\jogar.ps1              # prepara o que faltar e inicia na porta 8080
      .\jogar.ps1 -Rebuild     # força recompilar o site depois de mudanças no código
      .\jogar.ps1 -Port 9000   # usa outra porta

  Se o Windows bloquear o script: powershell -ExecutionPolicy Bypass -File .\jogar.ps1
#>
param(
    [int]$Port = 8080,
    [switch]$Rebuild
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$server = Join-Path $root "apps\server"
$web = Join-Path $root "apps\web"
$dist = Join-Path $web "dist"

function Find-Uv {
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $userScripts = & py -3 -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))" 2>$null
    if ($userScripts -and (Test-Path (Join-Path $userScripts "uv.exe"))) { return (Join-Path $userScripts "uv.exe") }
    Write-Host "Instalando o gerenciador 'uv' (Python)..." -ForegroundColor Yellow
    & py -3 -m pip install --user --quiet uv
    $userScripts = & py -3 -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))"
    return (Join-Path $userScripts "uv.exe")
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js não encontrado. Instale o Node 20+ em https://nodejs.org e rode de novo."
}
$uv = Find-Uv

Write-Host "Preparando o servidor (Python)..." -ForegroundColor Cyan
Push-Location $server
& $uv sync --python 3.13
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Falha ao instalar as dependências do servidor." }
Pop-Location

if ($Rebuild -or -not (Test-Path (Join-Path $dist "index.html"))) {
    Push-Location $web
    if (-not (Test-Path "node_modules")) {
        Write-Host "Instalando dependências do site (npm)..." -ForegroundColor Cyan
        npm ci
        if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Falha no npm ci." }
    }
    Write-Host "Compilando o site..." -ForegroundColor Cyan
    npx vite build --mode selfhost
    if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Falha ao compilar o site." }
    Pop-Location
}

$ips = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.PrefixOrigin -ne "WellKnown" } |
    Select-Object -ExpandProperty IPAddress

Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
Write-Host " Magical Athlete rodando!" -ForegroundColor Green
Write-Host "  Você:              http://localhost:$Port" -ForegroundColor Green
foreach ($ip in $ips) {
    Write-Host "  Amigos na rede:    http://${ip}:$Port" -ForegroundColor Green
}
Write-Host " (Ctrl+C para parar. Na primeira vez, permita o acesso no Firewall do Windows.)"
Write-Host "==============================================" -ForegroundColor Green
Write-Host ""

Start-Process "http://localhost:$Port"
$env:MAGICAL_ATHLETE_STATIC_DIR = $dist
Push-Location $server
try {
    & $uv run uvicorn magical_athlete.main:app --host 0.0.0.0 --port $Port
} finally {
    Pop-Location
}
