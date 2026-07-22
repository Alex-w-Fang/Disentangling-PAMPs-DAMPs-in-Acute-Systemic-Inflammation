param(
    [Parameter(Mandatory = $true)]
    [string]$PythonExe,
    [string]$Root = (Join-Path $PSScriptRoot '..')
)

& $PythonExe (Join-Path $PSScriptRoot 'validate_task_state_model.py') --root $Root
exit $LASTEXITCODE
