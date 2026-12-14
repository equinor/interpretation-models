# Simple script to help check code syntax, type hints and source code compilation in the interpretation models package

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")

function Write-Step($message) {
    $stepColour = "Cyan"
    $separator = "=" * 40

    Write-Host "`n$separator" -ForegroundColor $stepColour
    Write-Host " $message" -ForegroundColor $stepColour
    Write-Host "$separator`n" -ForegroundColor $stepColour
}

function Main() {
    Write-Host "Starting code syntax check"

    Assert-Prerequisites
    Sync-Environment
    Test-Format
    Test-Types
    Build-SourceCode
    Test-UnitTests

    Write-Host "Code syntax check completed"
}

function Assert-Prerequisites() {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        Write-Error "FAILED: 'uv' was not found on PATH. Install it from https://docs.astral.sh/uv/ and try again."
        exit 1
    }
}

function Sync-Environment() {
    try {
        Write-Step "Synchronising project dependencies"

        Push-Location $repoRoot
        Write-Host "Working in folder '$PWD'"
        uv lock --check
        if ($LASTEXITCODE -ne 0) {
            Write-Error "FAILED: 'uv.lock' is out of date with 'pyproject.toml'. Run 'uv lock' and commit the result."
            exit 1
        }

        uv sync --locked --dev
        Assert-Success "uv sync"
    }
    finally {
        Pop-Location
    }
}

function Test-Format() {
    try {
        Write-Step "Checking code formatting"

        Push-Location $repoRoot
        Write-Host "Working in folder '$PWD'"
        uv run --locked ruff format --check
        Assert-Success "ruff format --check"
    }
    finally {
        Pop-Location
    }
}

function Test-Types() {
    try {
        Write-Step "Checking source code types"

        Push-Location $repoRoot
        Write-Host "Working in folder '$PWD'"
        uv run --locked mypy src
        Assert-Success "mypy src"
    }
    finally {
        Pop-Location
    }
}

function Build-SourceCode() {
    try {
        Write-Step "Compiling source code"

        Push-Location $repoRoot
        Write-Host "Working in folder '$PWD'"
        uv run --locked python -m compileall src tests
        Assert-Success "compileall"
    }
    finally {
        Pop-Location
    }
}

function Test-UnitTests() {
    try {
        Write-Step "Running unit tests"

        Push-Location $repoRoot
        Write-Host "Working in folder '$PWD'"
        uv run --locked pytest
        Assert-Success "pytest"
    }
    finally {
        Pop-Location
    }
}

function Assert-Success($step) {
    if ($LASTEXITCODE -ne 0) {
        Write-Error "FAILED: $step (exit code: $LASTEXITCODE)"
        exit $LASTEXITCODE
    }
}

Main
