# Gera os executáveis e o instalador do ITR Util para Windows.
#
# Rodar NO WINDOWS (o PyInstaller não gera .exe a partir do Linux), na raiz do projeto:
#   powershell -ExecutionPolicy Bypass -File packaging\windows\build-windows.ps1
#
# Requisitos:
#   - Python 3 para Windows (python.org), com "Add python.exe to PATH" marcado
#   - Inno Setup 6 (https://jrsoftware.org/isdl.php) para gerar o instalador
#
# Resultado:
#   build\windows\dist\ITR-Util\ITR-Util.exe     interface gráfica (pasta inteira)
#   build\windows\dist\itr-util.exe              linha de comando (arquivo único)
#   build\windows\ITR-Util-<versão>-setup.exe    instalador

$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')

$versao = (Select-String -Path 'packaging\itr-util.spec' -Pattern '^Version:\s*(\S+)').Matches[0].Groups[1].Value
$build  = 'build\windows'
$icone  = 'packaging\windows\itr-util.ico'
Write-Host "ITR Util $versao"

# ambiente virtual isolado para o build
if (-not (Test-Path "$build\venv")) {
    python -m venv "$build\venv"
}
$py = "$build\venv\Scripts\python.exe"
& $py -m pip install --upgrade pip
& $py -m pip install pyinstaller pyside6-essentials tabulate

$comum = @('--noconfirm', '--clean', '--distpath', "$build\dist", '--workpath', "$build\work",
           '--specpath', $build, '--icon', (Resolve-Path $icone))

# interface gráfica: pasta (abre mais rápido que arquivo único com Qt), sem console
& $py -m PyInstaller @comum --windowed --name 'ITR-Util' 'itr-gui.py'
if ($LASTEXITCODE) { throw 'PyInstaller (GUI) falhou' }

# linha de comando: arquivo único, sem Qt
& $py -m PyInstaller @comum --onefile --console --name 'itr-util' --exclude-module PySide6 'itr-util-linux.py'
if ($LASTEXITCODE) { throw 'PyInstaller (CLI) falhou' }

# instalador
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
          "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc "/DVersao=$versao" 'packaging\windows\itr-util.iss'
    if ($LASTEXITCODE) { throw 'Inno Setup falhou' }
    Write-Host "Instalador: $build\ITR-Util-$versao-setup.exe"
} else {
    Write-Warning 'Inno Setup 6 não encontrado: os executáveis foram gerados, mas o instalador não.'
}
