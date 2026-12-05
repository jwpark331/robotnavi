param([string]$F)
function K([int[]]$c) { -join ($c | ForEach-Object { [char]$_ }) }
$names = @((K 0xBB38,0xC81C), (K 0xC9C8,0xBB38), (K 0xC81C,0xC548), (K 0xC2E4,0xD5D8), (K 0xACB0,0xACFC), (K 0xC815,0xB9AC))
$starts = @(1, 6, 9, 11, 16, 23)
$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open($F, $false, $false, $false)
for ($i = $p.SectionProperties.Count; $i -ge 2; $i--) { $p.SectionProperties.Delete($i, $false) }
$p.SectionProperties.Rename(1, $names[0])
for ($j = 1; $j -lt 6; $j++) { $p.SectionProperties.AddBeforeSlide($starts[$j], $names[$j]) | Out-Null }
$p.Save()
for ($i = 1; $i -le $p.SectionProperties.Count; $i++) { "sec $i $($p.SectionProperties.Name($i)) first=$($p.SectionProperties.FirstSlide($i)) count=$($p.SectionProperties.SlidesCount($i))" }
$p.Close(); $pp.Quit()
