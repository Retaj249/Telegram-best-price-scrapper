$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$project=Split-Path -Parent $PSScriptRoot
$icon=Join-Path $PSScriptRoot 'AccuUp.ico'
$exe=Join-Path $project 'AccuUp Price Finder.exe'
$compiler=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$frames=@()
# Render the dashboard's mint A mark at Windows icon sizes.
foreach($size in 16,20,24,32,40,48,64,96,128,256){
    $bitmap=[Drawing.Bitmap]::new($size,$size)
    $graphics=[Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode=[Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.ScaleTransform($size/40.0,$size/40.0)
    $outline=[Drawing.Drawing2D.GraphicsPath]::new()
    $outline.AddArc(1,1,20,20,180,90)
    $outline.AddArc(19,1,20,20,270,90)
    $outline.AddArc(19,19,20,20,0,90)
    $outline.AddArc(1,19,20,20,90,90)
    $outline.CloseFigure()
    $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#61ebbc'))
    $graphics.FillPath($brush,$outline)
    $pen=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#102637'),4)
    $pen.LineJoin=[Drawing.Drawing2D.LineJoin]::Round
    $graphics.DrawLines($pen,[Drawing.Point[]]@([Drawing.Point]::new(8,30),[Drawing.Point]::new(20,9),[Drawing.Point]::new(32,30)))
    $graphics.DrawLine($pen,13,24,27,24)
    $stream=[IO.MemoryStream]::new()
    $bitmap.Save($stream,[Drawing.Imaging.ImageFormat]::Png)
    $frames+= [pscustomobject]@{Size=$size;Bytes=$stream.ToArray()}
    foreach($item in $pen,$brush,$outline,$graphics,$bitmap,$stream){$item.Dispose()}
}
$writer=[IO.BinaryWriter]::new([IO.File]::Create($icon))
try {
    $writer.Write([uint16]0)
    $writer.Write([uint16]1)
    $writer.Write([uint16]$frames.Count)
    $offset=6+16*$frames.Count
    foreach($frame in $frames){
        $width=$frame.Size%256
        $writer.Write([byte[]]@($width,$width,0,0))
        $writer.Write([uint16]1)
        $writer.Write([uint16]32)
        $writer.Write([uint32]$frame.Bytes.Length)
        $writer.Write([uint32]$offset)
        $offset+=$frame.Bytes.Length
    }
    foreach($frame in $frames){$writer.Write([byte[]]$frame.Bytes)}
} finally {$writer.Dispose()}
& $compiler /nologo /target:winexe /optimize+ "/win32icon:$icon" "/out:$exe" /reference:System.Windows.Forms.dll (Join-Path $PSScriptRoot 'Launcher.cs')
if($LASTEXITCODE -ne 0){throw 'Launcher build failed.'}
Get-Item -LiteralPath $exe | Select-Object Name,Length
