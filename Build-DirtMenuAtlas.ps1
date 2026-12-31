param([string]$OutputDir=$PSScriptRoot)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
if (-not (Test-Path -LiteralPath $OutputDir -PathType Container)) { throw 'Output directory does not exist' }
$target=Join-Path $OutputDir 'DirtMenuAtlas.dds'
if (Test-Path -LiteralPath $target) { throw 'Refusing to overwrite existing atlas' }
$bmp=New-Object Drawing.Bitmap(640,1088,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
$gr=[Drawing.Graphics]::FromImage($bmp)
$gr.Clear([Drawing.Color]::FromArgb(255,20,24,28))
$gr.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$gr.SmoothingMode=[Drawing.Drawing2D.SmoothingMode]::AntiAlias
function BrushHex($hex){New-Object Drawing.SolidBrush([Drawing.ColorTranslator]::FromHtml($hex))}
$bg=BrushHex '#20282D';$line=BrushHex '#3B494F';$accent=BrushHex '#A7CB96';$text=BrushHex '#F2F3F1';$dim=BrushHex '#A2AAAB';$green=BrushHex '#3A5A42';$red=BrushHex '#503F41';$blue=BrushHex '#374D5B'
$title=New-Object Drawing.Font('Segoe UI Semibold',30,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
$normal=New-Object Drawing.Font('Segoe UI',22,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
$small=New-Object Drawing.Font('Segoe UI',17,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
$gr.FillRectangle($accent,0,0,640,5);$gr.DrawString('THE DIRT MOD',$title,$text,24,15);$gr.DrawString('v1.7  |  Live weather settings',$small,$dim,26,53);$gr.FillRectangle($line,20,88,600,1)
$labels=@('Weathering enabled','Dirt / snow intensity','Wetness intensity','Boots','Gloves','Chest / jacket','Pants','Headwear','Vest / backpack','Belt','Night vision')
for($i=0;$i -lt 11;$i++){$y=110+52*$i;$gr.FillRectangle($bg,20,$y,600,46);$gr.DrawString($labels[$i],$normal,$text,36,$y+9)}
$gr.DrawString('Arrow keys / Enter to change  |  F12 to close',$small,$dim,25,715)
$gr.DrawString('Open a game menu for mouse control. Changes are live.',$small,$dim,25,743)
$values=@('OFF','ON','0%','25%','50%','75%','100%');$fmt=New-Object Drawing.StringFormat;$fmt.Alignment=[Drawing.StringAlignment]::Center;$fmt.LineAlignment=[Drawing.StringAlignment]::Center
for($i=0;$i -lt 7;$i++){$y=800+40*$i;$brush=if($i -eq 0){$red}elseif($i -eq 1){$green}else{$blue};$gr.FillRectangle($brush,0,$y,180,40);$rect=New-Object Drawing.RectangleF(0,$y,180,40);$gr.DrawString($values[$i],$normal,$text,$rect,$fmt)}
$gr.Dispose();$rect=New-Object Drawing.Rectangle(0,0,$bmp.Width,$bmp.Height);$bd=$bmp.LockBits($rect,[Drawing.Imaging.ImageLockMode]::ReadOnly,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
$bytes=New-Object byte[] ($bmp.Width*$bmp.Height*4);[Runtime.InteropServices.Marshal]::Copy($bd.Scan0,$bytes,0,$bytes.Length);$bmp.UnlockBits($bd);$bmp.Dispose();$fs=[IO.File]::Create($target);$w=New-Object IO.BinaryWriter($fs);$w.Write([byte[]]@(68,68,83,32));$hdr=@(124,0x100f,1088,640,2560,0,0)+(@(0)*11)+@(32,0x41,0,32,0x00ff0000,0x0000ff00,0x000000ff,0xff000000,0x1000,0,0,0,0);foreach($n in $hdr){$w.Write([uint32]([int64]$n -band 0xffffffffL))};$w.Write($bytes);$w.Close();Get-FileHash -LiteralPath $target -Algorithm SHA256
