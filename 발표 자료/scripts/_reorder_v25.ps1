param([string]$Src, [string]$Out)
# v24 -> 본문 24장만 남기고 순서를 바꾼다
$order = @(1,2,3,7,4,5,6,8,9,10,11,12,13,14,15,16,18,19,20,21,22,17,23,24)
$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open($Src, $true, $false, $false)
for ($i = $p.Slides.Count; $i -gt 24; $i--) { $p.Slides($i).Delete() }
for ($i = $p.SectionProperties.Count; $i -ge 1; $i--) { if ($p.SectionProperties.SlidesCount($i) -eq 0) { $p.SectionProperties.Delete($i, $false) } }
$ids = @{}
for ($i = 1; $i -le 24; $i++) { $ids[$i] = $p.Slides($i).SlideID }
for ($k = 0; $k -lt 24; $k++) {
  $sl = $p.Slides.FindBySlideID($ids[$order[$k]])
  $sl.MoveTo($k + 1)
}
$p.SaveAs($Out)
"slides $($p.Slides.Count)"
for ($i = 1; $i -le $p.SectionProperties.Count; $i++) { "  sec $i first=$($p.SectionProperties.FirstSlide($i)) count=$($p.SectionProperties.SlidesCount($i))" }
$p.Close(); $pp.Quit()
