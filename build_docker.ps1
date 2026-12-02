$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$wheelDir = Join-Path $root 'docker_wheels'
$wheel = Join-Path $wheelDir 'torch-2.15.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl'
$expected = '0955C7E3446326293F48AF18FAD67872FA31DEE5A36A87690EB9E5BE8B465BE3'
New-Item -ItemType Directory -Path $wheelDir -Force | Out-Null
if (-not (Test-Path -LiteralPath $wheel)) {
    python -m pip download --no-deps --dest $wheelDir --platform manylinux_2_28_x86_64 --python-version 3.12 --implementation cp --abi cp312 --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu 'torch==2.15.0+cpu'
    if ($LASTEXITCODE -ne 0) { throw 'Falha no download TLS da wheel CPU oficial.' }
}
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $wheel).Hash -ne $expected) { throw 'SHA-256 da wheel CPU não confere.' }
Push-Location (Join-Path $root 'frontend_premium')
try {
    npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw 'npm ci falhou.' }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Build React falhou.' }
} finally { Pop-Location }
docker build -t geonexo-frontend-premium:local $root
if ($LASTEXITCODE -ne 0) { throw 'Falha no build Docker do frontend.' }
