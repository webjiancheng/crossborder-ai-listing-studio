$ErrorActionPreference = "Stop"

Push-Location "$PSScriptRoot\backend"
try {
    python -m unittest discover -s tests
}
finally {
    Pop-Location
}

Push-Location "$PSScriptRoot\frontend"
try {
    cmd /c npm run build
}
finally {
    Pop-Location
}
