[CmdletBinding()]
param(
    [ValidateSet("x86_64", "arm64")]
    [string]$Architecture = "x86_64",

    [string]$PythonExecutable = "python"
)

$ErrorActionPreference = "Stop"
$BackendDir = Split-Path -Parent $PSScriptRoot
$PackageDir = Join-Path $BackendDir ".lambda-build"
$ZipPath = Join-Path $BackendDir "lambda.zip"

if ($Architecture -eq "x86_64") {
    $Platform = "manylinux2014_x86_64"
} else {
    $Platform = "manylinux2014_aarch64"
}

Set-Location $BackendDir
Remove-Item -LiteralPath $PackageDir -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $ZipPath -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $PackageDir | Out-Null

& $PythonExecutable -m pip install `
    --target $PackageDir `
    --platform $Platform `
    --python-version 313 `
    --implementation cp `
    --abi cp313 `
    --only-binary=:all: `
    --no-cache-dir `
    --no-compile `
    -r requirements.txt

if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed."
}

Copy-Item -LiteralPath "app" -Destination $PackageDir -Recurse
Copy-Item -LiteralPath "lambda_handler.py" -Destination $PackageDir

Get-ChildItem -LiteralPath $PackageDir -Directory -Recurse |
    Where-Object { $_.Name -eq "__pycache__" } |
    Remove-Item -Recurse -Force

Get-ChildItem -LiteralPath $PackageDir -File -Recurse -Filter "*.pyc" |
    Remove-Item -Force

Compress-Archive `
    -Path (Join-Path $PackageDir "*") `
    -DestinationPath $ZipPath `
    -Force

$ZipInfo = Get-Item -LiteralPath $ZipPath
Write-Host "Created $($ZipInfo.FullName) ($([math]::Round($ZipInfo.Length / 1MB, 2)) MB)"
