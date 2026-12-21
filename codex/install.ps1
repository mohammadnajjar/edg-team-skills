# Link every EDG skill into ~/.agents/skills and copy the agents into ~/.codex/agents.
# Run from anywhere:  powershell -File codex\install.ps1
$root = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $env:USERPROFILE ".agents\skills"
New-Item -ItemType Directory -Force $dest | Out-Null
foreach ($plugin in "edg-work", "edg-unifyapps") {
  Get-ChildItem (Join-Path $root "$plugin\skills") -Directory | ForEach-Object {
    $link = Join-Path $dest $_.Name
    if (Test-Path $link) { Remove-Item $link -Recurse -Force }
    try { New-Item -ItemType Junction -Path $link -Target $_.FullName | Out-Null }
    catch { Copy-Item $_.FullName $link -Recurse -Force }
    Write-Host "linked $($_.Name)"
  }
}
# Custom agents
$agents = Join-Path $env:USERPROFILE ".codex\agents"
New-Item -ItemType Directory -Force $agents | Out-Null
Copy-Item (Join-Path $root ".codex\agents\*.toml") $agents -Force
Write-Host "copied agents to $agents"
Write-Host "Done. Restart Codex."
