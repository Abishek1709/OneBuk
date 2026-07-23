$logFile = "C:\Users\abish\.gemini\antigravity-ide\brain\d887d013-822c-4496-ac0a-266cb617211e\.system_generated\logs\transcript.jsonl"
$lines = Get-Content $logFile
$line = $lines[391]
$obj = $line | ConvertFrom-Json
$content = $obj.content

# Extract the HTML code from the user message
# The user message starts with "some of my code suggestions:\n" then has the HTML
$startIdx = $content.IndexOf("<!DOCTYPE html>")
if ($startIdx -ge 0) {
    $htmlCode = $content.Substring($startIdx)
    # Remove trailing metadata tags
    $endIdx = $htmlCode.IndexOf("</USER_REQUEST>")
    if ($endIdx -ge 0) {
        $htmlCode = $htmlCode.Substring(0, $endIdx).TrimEnd()
    }
    $htmlCode | Out-File -FilePath "C:\Users\abish\OneDrive\Desktop\Offline_Ai\scratch\user_brain_map.html" -Encoding utf8
    Write-Host "Extracted HTML code, length: $($htmlCode.Length)"
} else {
    Write-Host "Could not find HTML start"
    Write-Host "Content preview: $($content.Substring(0, 200))"
}
