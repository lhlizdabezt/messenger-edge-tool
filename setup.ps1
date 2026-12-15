$ErrorActionPreference = "Stop"
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = ".\.venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath ".\.venv")) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            py -3 -m venv .venv
        } else {
            python -m venv .venv
        }
        if ($LASTEXITCODE -ne 0) { throw "Python could not create the virtual environment." }
    }

    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        throw "The existing .venv is incomplete. Move it aside manually before trying again."
    }
    & $python -X utf8 -c "import sys, tkinter; sys.exit(int(sys.version_info < (3, 10)))"
    if ($LASTEXITCODE -ne 0) { throw "Use Python 3.10 or newer with Tkinter." }
    & $python -X utf8 -m pip install --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed. Check the pip output." }
    & $python -X utf8 -m pip check
    if ($LASTEXITCODE -ne 0) { throw "Dependency check failed." }
    Write-Host "Setup complete. Open run.bat to start the app."
} finally {
    Pop-Location
}
