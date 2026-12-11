param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ExtraArgs
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent$MyInvocation.MyCommand.Path
$PyScript = Join-Path$ScriptDir "install.py"

if (Get-Command python -ErrorAction SilentlyContinue) {
    python $PyScript @ExtraArgs
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    py -3 $PyScript @ExtraArgs
} else {
    Write-Error "Python 3가 설치되어 있지 않습니다. python 설치 후 다시 실행하세요."
    exit 1
}
