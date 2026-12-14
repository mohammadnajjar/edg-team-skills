<#
.SYNOPSIS
  Convert .docx / .pptx / .xlsx to PDF with Microsoft Office COM (no LibreOffice needed).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File office_topdf.ps1 -Paths "C:\a\Summary.docx","C:\a\Deck.pptx" -OutDir "C:\out" [-TimeoutSec 180]

.NOTES
  Word:       fresh private instance per file (never attaches to a running Word). Opens a copy in %TEMP%,
              updates TOC + fields, RemoveDocumentInformation(99), ExportAsFixedFormat (17 = PDF),
              closes without saving. The source file is never opened by Word.
  PowerPoint: opens read-only without a window, SaveAs ppSaveAsPDF (32). PowerPoint is single-instance:
              if the user already has it open, their instance is used and is never quit or killed.
  Excel:      fresh private instance, ExportAsFixedFormat xlTypePDF (0).
  Timeout:    each file gets -TimeoutSec (default 180). On timeout only the Office process this script
              started is killed (identified by its window handle -> PID), the file is reported FAIL,
              and the next file gets a new instance.
  Rule:       every path handed to COM is a plain [string]. A PSObject-wrapped string (e.g. straight from
              Join-Path) makes Word hang forever inside ExportAsFixedFormat.
  Prints "<pdf> : <n> pages" per output. Exit 1 if any file failed.
#>
param(
  [Parameter(Mandatory = $true)][string[]]$Paths,
  [string]$OutDir = "",
  [int]$TimeoutSec = 180
)
$ErrorActionPreference = "Stop"

Add-Type -Namespace EdgTopdf -Name Win -MemberDefinition @'
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr hWnd, out uint pid);
'@

# Accept an array or one comma-joined string (from topdf.cmd).
$list = @()
foreach ($p in $Paths) { foreach ($q in ($p -split ',')) { $q = $q.Trim().Trim('"'); if ($q) { $list += [string]$q } } }

if ($OutDir) {
  if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Force -Path $OutDir | Out-Null }
  $OutDir = [string](Resolve-Path -LiteralPath $OutDir).Path
}

function Get-PidFromHwnd($hwnd) {
  try { $procId = [uint32]0; [void][EdgTopdf.Win]::GetWindowThreadProcessId([IntPtr][long]$hwnd, [ref]$procId); return [int]$procId } catch { return 0 }
}

function Start-Watchdog([int]$procId, [string]$flag, [int]$sec) {
  # Kills $procId after $sec seconds unless $flag (a file) has been deleted by then.
  if ($procId -le 0) { return $null }
  return Start-Job -ArgumentList $procId, $flag, $sec -ScriptBlock {
    param($procId, $flag, $sec)
    $end = (Get-Date).AddSeconds($sec)
    while ((Get-Date) -lt $end) { if (-not (Test-Path -LiteralPath $flag)) { return }; Start-Sleep -Milliseconds 500 }
    if (Test-Path -LiteralPath $flag) { Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue; "killed $procId" }
  }
}

function Stop-Watchdog($job, [string]$flag) {
  Remove-Item -LiteralPath $flag -Force -ErrorAction SilentlyContinue
  if ($job) { $r = Receive-Job $job -Wait -AutoRemoveJob; return [bool]($r -match 'killed') }
  return $false
}

function Get-PdfPages([string]$pdf) {
  try { $n = & python -c "import sys,pymupdf; print(pymupdf.open(sys.argv[1]).page_count)" $pdf 2>$null; if ($LASTEXITCODE -eq 0 -and $n) { return [int]$n } } catch {}
  $raw = [IO.File]::ReadAllText($pdf, [Text.Encoding]::GetEncoding(28591))
  return ([regex]::Matches($raw, '/Type\s*/Page[^s]')).Count
}

function Close-App($h) {
  # Quit only what we own. Never Word.Quit(0): it needs [ref] in PowerShell and fails silently.
  if (-not $h) { return }
  try {
    if ($h.Owned) {
      if ($h.Kind -eq "ppt") { if ($h.App.Presentations.Count -eq 0) { $h.App.Quit() } } else { $h.App.Quit() }
    }
  } catch {}
  try { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($h.App) } catch {}
  if ($h.Owned -and $h.ProcId -gt 0) {
    # Give Quit up to 10 s, then make sure our own instance is gone.
    for ($i = 0; $i -lt 20 -and (Get-Process -Id $h.ProcId -ErrorAction SilentlyContinue); $i++) { Start-Sleep -Milliseconds 500 }
    Stop-Process -Id $h.ProcId -Force -ErrorAction SilentlyContinue
  }
}

$failed = 0
$ppt = $null
foreach ($item in $list) {
  $tmp = $null; $flag = $null; $job = $null; $h = $null; $ext = ""
  try {
    $src = [string](Resolve-Path -LiteralPath $item).Path
    $ext = [string]([IO.Path]::GetExtension($src).ToLower())
    $dir = if ($OutDir) { $OutDir } else { [string][IO.Path]::GetDirectoryName($src) }
    $pdf = [string](Join-Path $dir ([IO.Path]::GetFileNameWithoutExtension($src) + ".pdf"))
    if ($pdf -eq $src) { throw "output would overwrite input" }
    $flag = [string](Join-Path $env:TEMP ("edg_topdf_" + [guid]::NewGuid().ToString("N") + ".run"))
    Set-Content -LiteralPath $flag -Value $PID

    switch -Regex ($ext) {
      '^\.(docx?|docm|dotx|rtf)$' {
        $tmp = [string](Join-Path $env:TEMP ("edg_topdf_" + [guid]::NewGuid().ToString("N").Substring(0, 12) + $ext))
        Copy-Item -LiteralPath $src -Destination $tmp
        $app = New-Object -ComObject Word.Application          # always a new private instance
        $h = @{ App = $app; Owned = $true; Kind = "word"; ProcId = 0 }
        $app.Visible = $false; $app.DisplayAlerts = 0
        $doc = $app.Documents.Open($tmp, $false, $false, $false)
        $h.ProcId = Get-PidFromHwnd $doc.ActiveWindow.Hwnd
        $job = Start-Watchdog $h.ProcId $flag $TimeoutSec
        try {
          foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
          [void]$doc.Fields.Update()
          foreach ($toc in $doc.TablesOfContents) { $toc.Update() }    # page numbers settle after fields
          $doc.RemoveDocumentInformation(99)                            # wdRDIAll (on the temp copy)
          # (OutputFileName, 17=PDF, OpenAfterExport, OptimizeFor=0 print, Range=0 all, From, To,
          #  Item=0 content, IncludeDocProps=false, KeepIRM, CreateBookmarks=1 headings)
          $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $false, $true, 1)
        } finally { try { $doc.Close(0) } catch {} }
      }
      '^\.(pptx?|pptm|potx)$' {
        if (-not $ppt) {
          $pre = @(Get-Process -Name POWERPNT -ErrorAction SilentlyContinue).Count -gt 0
          $app = New-Object -ComObject PowerPoint.Application
          $procId = 0; try { $procId = Get-PidFromHwnd $app.HWND } catch {}
          $ppt = @{ App = $app; Owned = (-not $pre); Kind = "ppt"; ProcId = $(if ($pre) { 0 } else { $procId }) }
        }
        $job = Start-Watchdog $ppt.ProcId $flag $TimeoutSec             # never a watchdog on the user's PowerPoint
        $pres = $ppt.App.Presentations.Open($src, -1, 0, 0)            # ReadOnly, not Untitled, no window
        try { $pres.SaveAs($pdf, 32) } finally { try { $pres.Close() } catch {} }
      }
      '^\.(xlsx?|xlsm)$' {
        $app = New-Object -ComObject Excel.Application
        $h = @{ App = $app; Owned = $true; Kind = "xl"; ProcId = (Get-PidFromHwnd $app.Hwnd) }
        $app.Visible = $false; $app.DisplayAlerts = $false
        $job = Start-Watchdog $h.ProcId $flag $TimeoutSec
        $wb = $app.Workbooks.Open($src, 0, $true)
        try { $wb.ExportAsFixedFormat(0, $pdf) } finally { try { $wb.Close($false) } catch {} }
      }
      default { throw "unsupported extension $ext" }
    }
    $killed = Stop-Watchdog $job $flag; $job = $null
    if ($killed) { throw "timed out after $TimeoutSec s" }
    Write-Output ("{0} : {1} pages" -f $pdf, (Get-PdfPages $pdf))
  } catch {
    $failed++
    $timedOut = $false
    if ($job) { $timedOut = Stop-Watchdog $job $flag; $job = $null }
    $msg = if ($timedOut) { "timed out after $TimeoutSec s; killed only the Office instance this script started" } else { $_.Exception.Message }
    Write-Output ("FAIL {0} : {1}" -f $item, $msg)
    if ($ext -match 'ppt' -and $ppt -and $ppt.Owned -and -not (Get-Process -Id $ppt.ProcId -ErrorAction SilentlyContinue)) { $ppt = $null }
  } finally {
    if ($flag) { Remove-Item -LiteralPath $flag -Force -ErrorAction SilentlyContinue }
    Close-App $h
    if ($tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
  }
}
Close-App $ppt
[GC]::Collect(); [GC]::WaitForPendingFinalizers()
if ($failed -gt 0) { exit 1 } else { exit 0 }
