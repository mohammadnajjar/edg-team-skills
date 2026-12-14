# Android emulator helper for the android-emulator mod.
# Usage: emu.ps1 <action> [args]
#   status                -> "online <serial> <w>x<h>" or "offline"
#   start [avd]           -> starts the emulator detached (default: $env:EDG_EMU_AVD, else the first AVD listed)
#   frame <w> <h>         -> "<w> <h> <base64 RGB bytes>" of the screen scaled to w x h
#   elements              -> JSON [{label,x,y}] of tappable/text nodes (device pixels)
#   tap <x> <y> | swipe <x1> <y1> <x2> <y2> | key <code> | text <words>
param([string]$Action = 'status', [string]$A1 = '', [string]$A2 = '', [string]$A3 = '', [string]$A4 = '')
$Rest = @($A1, $A2, $A3, $A4)
$ErrorActionPreference = 'Stop'
$sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
$adb = Join-Path $sdk 'platform-tools\adb.exe'
$emu = Join-Path $sdk 'emulator\emulator.exe'

function Serial {
  $line = (& $adb devices) | Where-Object { $_ -match '^(emulator-\d+)\s+device$' } | Select-Object -First 1
  if ($line -match '^(emulator-\d+)') { return $Matches[1] } else { return $null }
}

switch ($Action) {
  'status' {
    $s = Serial
    if (-not $s) { 'offline'; break }
    $boot = ((& $adb -s $s shell getprop sys.boot_completed 2>$null) -join '').Trim()
    if ($boot -ne '1') { 'booting'; break }
    $size = ((& $adb -s $s shell wm size 2>$null) | Where-Object { $_ -match 'Physical size' } | Select-Object -First 1) -replace '.*:\s*', ''
    "online $s $(([string]$size).Trim())"
  }
  'start' {
    $avd = if ($Rest -and $Rest[0]) { $Rest[0] } elseif ($env:EDG_EMU_AVD) { $env:EDG_EMU_AVD } else { (& $emu -list-avds | Select-Object -First 1) }
    if (-not $avd) { 'no AVD found: create one in Android Studio > Device Manager'; break }
    Start-Process -FilePath $emu -ArgumentList @('-avd', $avd, '-no-snapshot-save') -WindowStyle Minimized
    "starting $avd"
  }
  'frame' {
    $s = Serial; if (-not $s) { 'offline'; break }
    $w = [int]$Rest[0]; $h = [int]$Rest[1]
    $png = Join-Path $env:TEMP ('claude-emu-' + [guid]::NewGuid().ToString('N') + '.png')
    cmd /c "`"$adb`" -s $s exec-out screencap -p > `"$png`""
    Add-Type -AssemblyName System.Drawing
    $src = [System.Drawing.Image]::FromFile($png)
    $bmp = [System.Drawing.Bitmap]::new($w, $h, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBilinear
    $g.DrawImage($src, 0, 0, $w, $h)
    $g.Dispose(); $src.Dispose(); Remove-Item $png -ErrorAction SilentlyContinue
    $rect = [System.Drawing.Rectangle]::new(0, 0, $w, $h)
    $data = $bmp.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $stride = $data.Stride
    $raw = New-Object byte[] ($stride * $h)
    [System.Runtime.InteropServices.Marshal]::Copy($data.Scan0, $raw, 0, $raw.Length)
    $bmp.UnlockBits($data); $bmp.Dispose()
    $out = New-Object byte[] ($w * $h * 3)
    for ($y = 0; $y -lt $h; $y++) {
      for ($x = 0; $x -lt $w; $x++) {
        $i = $y * $stride + $x * 3; $o = ($y * $w + $x) * 3
        $out[$o] = $raw[$i + 2]; $out[$o + 1] = $raw[$i + 1]; $out[$o + 2] = $raw[$i]   # BGR -> RGB
      }
    }
    "$w $h " + [Convert]::ToBase64String($out)
  }
  'jpeg' {
    # A real screenshot for surfaces that draw pictures: "<w> <h> <base64 JPEG>" scaled to width w.
    $s = Serial; if (-not $s) { 'offline'; break }
    $w = [int]$Rest[0]; $q = if ($Rest[1]) { [int]$Rest[1] } else { 55 }
    $png = Join-Path $env:TEMP ('claude-emu-' + [guid]::NewGuid().ToString('N') + '.png')
    cmd /c "`"$adb`" -s $s exec-out screencap -p > `"$png`""
    Add-Type -AssemblyName System.Drawing
    $src = [System.Drawing.Image]::FromFile($png)
    $h = [int]([double]$src.Height * $w / $src.Width)
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawImage($src, 0, 0, $w, $h); $g.Dispose(); $src.Dispose(); Remove-Item $png -ErrorAction SilentlyContinue
    $codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
    $ep = [System.Drawing.Imaging.EncoderParameters]::new(1)
    $ep.Param[0] = [System.Drawing.Imaging.EncoderParameter]::new([System.Drawing.Imaging.Encoder]::Quality, [long]$q)
    $ms = [System.IO.MemoryStream]::new()
    $bmp.Save($ms, $codec, $ep); $bmp.Dispose()
    "$w $h " + [Convert]::ToBase64String($ms.ToArray())
  }
  'elements' {
    $s = Serial; if (-not $s) { '[]'; break }
    & $adb -s $s shell uiautomator dump /sdcard/claude-ui.xml 2>$null | Out-Null
    try { $xml = [xml]((& $adb -s $s exec-out cat /sdcard/claude-ui.xml) -join "`n") } catch { '[]'; break }
    $items = @()
    foreach ($n in $xml.SelectNodes('//node')) {
      $label = if ($n.text) { $n.text } elseif ($n.'content-desc') { $n.'content-desc' } else { '' }
      $label = ($label -replace '\s+', ' ').Trim()
      if (-not $label -and $n.clickable -ne 'true') { continue }
      if (-not $label) { continue }
      if ($n.bounds -match '\[(\d+),(\d+)\]\[(\d+),(\d+)\]') {
        $x = [int](([int]$Matches[1] + [int]$Matches[3]) / 2); $y = [int](([int]$Matches[2] + [int]$Matches[4]) / 2)
        if ($label.Length -gt 40) { $label = $label.Substring(0, 40) + '...' }
        $items += [pscustomobject]@{ label = $label; x = $x; y = $y }
      }
    }
    $seen = @{}; $uniq = @()
    foreach ($i in $items) { $k = "$($i.label)|$([int]($i.y/40))"; if (-not $seen[$k]) { $seen[$k] = 1; $uniq += $i } }
    if ($uniq.Count -eq 0) { '[]' } else { ConvertTo-Json -InputObject @($uniq | Select-Object -First 40) -Compress }
  }
  'tap'   { $s = Serial; & $adb -s $s shell input tap $Rest[0] $Rest[1]; 'ok' }
  'swipe' { $s = Serial; & $adb -s $s shell input swipe $Rest[0] $Rest[1] $Rest[2] $Rest[3] 250; 'ok' }
  'key'   { $s = Serial; & $adb -s $s shell input keyevent $Rest[0]; 'ok' }
  'text'  {
    $s = Serial
    $t = ($Rest -join ' ') -replace '([\\"''`$&|;<>()])', '\$1' -replace ' ', '%s'
    & $adb -s $s shell input text "$t"; 'ok'
  }
  default { "unknown action $Action" }
}
