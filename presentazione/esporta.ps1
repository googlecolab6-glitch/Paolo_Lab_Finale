# Esporta la presentazione in PDF e, con -Immagini <cartella>, una PNG per slide (serve PowerPoint).
param([string]$File, [string]$Pdf, [string]$Immagini)
$app = New-Object -ComObject PowerPoint.Application
$aperte = $app.Presentations.Count
$p = $app.Presentations.Open($File, $true, $false, $false)
if ($Pdf) { $p.SaveAs($Pdf, 32) }
if ($Immagini) { $p.Export($Immagini, 'PNG', 1600, 900) }
$p.Close()
if ($aperte -eq 0) { $app.Quit() }
