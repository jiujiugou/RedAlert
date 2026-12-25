$env:REDALERT_MAP_SCREENSHOT = "0"
$godot = "D:\Godot\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64.exe"
$project = "D:\Code\RedAlert\src\desktop"
$scenes = Get-ChildItem "D:\Code\RedAlert\data\ra2_maps\godot\campaign\scenes\*.tscn" | Sort-Object Name
foreach ($s in $scenes) {
    $out = & $godot --headless --path $project --quit-after 5 $s.FullName 2>&1 | Out-String
    $ready = if ($out -match 'Ra2CampaignMapShowcase ready: title="([^"]+)" regions=(\d+)') { "regions=$($Matches[2])" } else { "NO_READY" }
    $v2 = if ($out -match 'V2 relief\s+min=([-\d.]+) m\s+max=([-\d.]+) m\s+total=([-\d.]+) m.*\[(PASS|FAIL)\]') { "relief=$($Matches[3]) $($Matches[4])" } else { "NO_V2" }
    $v8 = if ($out -match 'V8 materials\s+violations=(\d+).*\[(PASS|FAIL)\]') { "viol=$($Matches[1]) $($Matches[2])" } else { "NO_V8" }
    Write-Output ("{0} | {1} | {2} | {3}" -f $s.BaseName, $ready, $v2, $v8)
}
