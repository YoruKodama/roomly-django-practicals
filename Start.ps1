$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonPath = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    py -3.14 -m venv .venv
    & $pythonPath -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось установить зависимости' }
}
& $pythonPath manage.py migrate
if ($LASTEXITCODE -ne 0) { throw 'Ошибка миграций' }
& $pythonPath manage.py runserver 127.0.0.1:8000
