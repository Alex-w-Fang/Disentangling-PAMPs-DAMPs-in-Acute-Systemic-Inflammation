$ErrorActionPreference = 'Stop'
$python = 'C:\Users\27fan\AppData\Local\Programs\Python\Python312\python.exe'
& $python (Join-Path $PSScriptRoot 'validate_wave_a.py')
exit $LASTEXITCODE
