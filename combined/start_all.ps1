$env:PYTHONIOENCODING = "utf-8"
$env:PORT = "9100"
# Launches the 4 backend services + the MedAI Suite gateway, each in its own window.
# Usage:  powershell -ExecutionPolicy Bypass -File .\start_all.ps1
$Root = Split-Path -Parent $PSScriptRoot
$Py   = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

$services = @(
  @{ Name = "ProWellChatDoc (8010)"; Dir = "ProWellChatDoc";                       Mod = "app:app";      Port = 8010 },
  @{ Name = "Insight API (8001)";    Dir = "LLMSMedicalnsightAPIWithJSONRefRanges"; Mod = "app:app";      Port = 8001 },
  @{ Name = "Bio-Age XGB (8002)";    Dir = "Biological_Age_Prediction";             Mod = "main:app";     Port = 8002 },
  @{ Name = "Bio-Age v2 (8003)";     Dir = "Biological_age";                        Mod = "Modelapi:app"; Port = 8003 }
)

foreach ($s in $services) {
  $dir = Join-Path $Root $s.Dir
  Write-Host "Starting $($s.Name) in $dir"
  Start-Process -FilePath $Py -WorkingDirectory $dir `
    -ArgumentList "-m", "uvicorn", $s.Mod, "--host", "0.0.0.0", "--port", $s.Port
}

Write-Host "Starting MedAI Suite gateway on http://localhost:9100"
Start-Process -FilePath $Py -WorkingDirectory $PSScriptRoot `
  -ArgumentList "-m", "uvicorn", "gateway:app", "--host", "0.0.0.0", "--port", "9100"

Write-Host ""
Write-Host "Open http://localhost:9100  (Avatar tab expects DocAva frontend at http://localhost:5173 - start it separately with npm run dev in ..\DocAva)"
