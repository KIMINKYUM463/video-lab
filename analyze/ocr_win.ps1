# Windows built-in OCR (Windows.Media.Ocr): no install, nothing sent outside. Usage: powershell -File ocr_win.ps1 <png dir> [lang=ko]
# Output: one JSON line per png {"file","text","lines":[{"text","x0","y0","x1","y1"}]}. File kept ASCII: PS 5.1 reads BOM-less UTF-8 as cp949.
param([string]$Dir, [string]$Lang = "ko")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, [Type]$t) { $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(); $task.Result }
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new($Lang))
if (-not $engine) { throw "OCR language not installed: $Lang" }
Get-ChildItem -Path $Dir -Filter *.png | Sort-Object Name | ForEach-Object {
    $f = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($_.FullName)) ([Windows.Storage.StorageFile])
    $s = Wait-Op ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Wait-Op ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $lines = @($r.Lines | ForEach-Object {
        $ws = @($_.Words | ForEach-Object { $_.BoundingRect })
        @{ text = $_.Text; x0 = [int]($ws | ForEach-Object { $_.X } | Measure-Object -Minimum).Minimum
           y0 = [int]($ws | ForEach-Object { $_.Y } | Measure-Object -Minimum).Minimum
           x1 = [int]($ws | ForEach-Object { $_.X + $_.Width } | Measure-Object -Maximum).Maximum
           y1 = [int]($ws | ForEach-Object { $_.Y + $_.Height } | Measure-Object -Maximum).Maximum } })
    $s.Dispose()
    @{ file = $_.Name; text = $r.Text; lines = $lines } | ConvertTo-Json -Compress -Depth 5
}
