# Gera dist\SistemaCross.exe (arquivo único, com Python, bibliotecas, telas e sistema dentro).
# Uso, na pasta do projeto:  powershell -ExecutionPolicy Bypass -File scripts\gerar_exe.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

.venv\Scripts\pip install -q pyinstaller==6.22.3
.venv\Scripts\python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Testes falharam; exe não gerado." }

.venv\Scripts\pyinstaller --noconfirm --clean --onefile --console `
  --name SistemaCross `
  --paths . `
  --add-data "app\web\templates;app\web\templates" `
  --add-data "app\web\static;app\web\static" `
  --collect-submodules uvicorn `
  --collect-submodules app `
  --collect-data fpdf `
  app\executavel.py

# Arquivo de conferência que o atualizador exige na Release (anexar os dois arquivos).
$hash = (Get-FileHash dist\SistemaCross.exe -Algorithm SHA256).Hash.ToLower()
[System.IO.File]::WriteAllText("$PWD\dist\SistemaCross.exe.sha256", "$hash  SistemaCross.exe`n")

$versao = (Select-String -Path app\versao.py -Pattern 'VERSAO = "(.+)"').Matches[0].Groups[1].Value
Write-Host "Pronto: dist\SistemaCross.exe e dist\SistemaCross.exe.sha256 (versao $versao)"
Write-Host "Na Release v$versao do GitHub, anexe os dois arquivos."
