$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$file = Join-Path $root 'Ecommerce_Sales_Analytics.SemanticModel\definition\expressions.tmdl'
$dataFolder = Join-Path $root 'data'
if (-not (Test-Path (Join-Path $dataFolder 'fact_sales.csv'))) {
    throw "Required report data not found in '$dataFolder'."
}

$text = [System.IO.File]::ReadAllText($file)
[regex]$pattern = '(?m)^(expression DataFolder = ")[^"]*(")'
if (-not $pattern.IsMatch($text)) {
    throw "Could not find the DataFolder parameter in '$file'."
}
$escapedDataFolder = $dataFolder.Replace('"', '""')
$text = $pattern.Replace($text, ('$1' + $escapedDataFolder + '$2'), 1)
[System.IO.File]::WriteAllText($file, $text, (New-Object System.Text.UTF8Encoding $false))
Write-Host "Power BI data folder set to: $dataFolder" -ForegroundColor Green
Write-Host "Open the PBIP and click Refresh."
