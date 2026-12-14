<#
.SYNOPSIS
  Build DTV client documents from JSON specs: .docx (EDG brand) + .pdf + page previews + leak check.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File build_dtv_doc.ps1 -Specs .\my_doc_en.json,.\my_doc_ar.json -OutDir "C:\work\DTV\Final"

.NOTES
  Needs: Python 3 with python-docx, Pillow and pymupdf (pip install python-docx pillow pymupdf), and Microsoft Word.
  Word cannot export PDF to long paths, so the PDF is made in a short temp folder and copied back.
  Page previews (PNG, one sheet per document) go to <OutDir>\_pages: look at them before sending.
  Stops with exit 1 if a spec still holds a [[fill-in]] or the leak check finds something.
#>
param(
  [Parameter(Mandatory = $true)][string[]]$Specs,
  [string]$OutDir = "",
  [switch]$AllowFillIns
)
$ErrorActionPreference = "Stop"
# powershell -File passes "a.json,b.json" as one string: split it.
$Specs = @($Specs | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$Shared = Join-Path (Split-Path -Parent $PSScriptRoot) "shared"
$Tmp = Join-Path $env:TEMP "dtvdoc"
New-Item -ItemType Directory -Force $Tmp | Out-Null
$built = @()

foreach ($s in $Specs) {
  $spec = (Resolve-Path $s).Path
  $raw = Get-Content $spec -Raw -Encoding utf8
  if (-not $AllowFillIns -and $raw -match '\[\[[^\]]*\]\]') {
    $left = ([regex]::Matches($raw, '\[\[[^\]]*\]\]') | Select-Object -First 5 | ForEach-Object Value) -join ', '
    throw "$([IO.Path]::GetFileName($spec)) still has fill-ins: $left. Fill them, or pass -AllowFillIns for a draft."
  }
  $j = $raw | ConvertFrom-Json
  $name = [IO.Path]::GetFileName(($j.out -replace '\{VERSION\}', $j.version))
  $dest = if ($OutDir) { $OutDir } else { Split-Path -Parent $spec }
  New-Item -ItemType Directory -Force $dest | Out-Null
  $docx = Join-Path $dest $name

  python (Join-Path $Shared "docx\edg_docx.py") $spec $docx
  if ($LASTEXITCODE -ne 0) { throw "edg_docx failed for $spec" }

  $tmpDocx = Join-Path $Tmp $name
  Copy-Item -LiteralPath $docx $tmpDocx -Force
  powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Shared "scripts\office_topdf.ps1") -Paths ([string]$tmpDocx) -OutDir ([string]$Tmp) -TimeoutSec 240
  if ($LASTEXITCODE -ne 0) { throw "PDF export failed for $name" }
  $pdfName = [IO.Path]::ChangeExtension($name, ".pdf")
  Copy-Item -LiteralPath (Join-Path $Tmp $pdfName) (Join-Path $dest $pdfName) -Force

  python (Join-Path $Shared "scripts\render_pages.py") (Join-Path $Tmp $pdfName) --out (Join-Path $dest "_pages") --dpi 70 --sheet
  $built += $docx, (Join-Path $dest $pdfName)
  Write-Host "built: $docx (+ pdf)" -ForegroundColor Green
}

python (Join-Path $Shared "scripts\leak_check.py") @built
if ($LASTEXITCODE -ne 0) { Write-Host "Leak check found something: fix it before sending." -ForegroundColor Red; exit 1 }
Write-Host "Done. Look at the page sheets in _pages before sending." -ForegroundColor Cyan
