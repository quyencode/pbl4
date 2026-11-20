# Cài Windows Scheduled Task chạy ai\predict.py định kỳ (mặc định 15 phút/lần, chạy ẩn không bật cửa sổ).
# Cách chạy (PowerShell, từ thư mục repo):
#   powershell -ExecutionPolicy Bypass -File scripts\install_predict_task.ps1 -DeviceId node-01
# Tùy chọn:
#   -IntervalMinutes 60   chạy mỗi giờ thay vì 15 phút
#   -ShowWindow           chạy py.exe trực tiếp (có cửa sổ console), dùng khi máy không hỗ trợ conhost --headless
param(
    [string]$DeviceId = "node-01",
    [int]$IntervalMinutes = 15,
    [string]$TaskName = "PBL4-AirQuality-Predict",
    [switch]$ShowWindow
)

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$predictScript = Join-Path $repoRoot "ai\predict.py"
if (-not (Test-Path -LiteralPath $predictScript)) {
    throw "Không tìm thấy ai\predict.py trong $repoRoot"
}

# Dùng đường dẫn đầy đủ của py.exe: Task Scheduler không phải lúc nào cũng có PATH giống PowerShell
$py = (Get-Command py.exe -ErrorAction SilentlyContinue).Source
if (-not $py) { throw "Không tìm thấy py.exe (Python Launcher). Cài Python 3.12 và chọn 'py launcher'." }

$pyArgs = "-3.12 `"ai\predict.py`" --device_id $DeviceId"
if ($ShowWindow) {
    $action = New-ScheduledTaskAction -Execute $py -Argument $pyArgs -WorkingDirectory $repoRoot
} else {
    # conhost --headless: chạy py.exe bình thường (vẫn có stdout cho TensorFlow) nhưng không hiện cửa sổ
    $action = New-ScheduledTaskAction -Execute "conhost.exe" -Argument "--headless `"$py`" $pyArgs" -WorkingDirectory $repoRoot
}
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes) -RepetitionDuration (New-TimeSpan -Days 3650)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Description "Chạy ai\predict.py cho $DeviceId mỗi $IntervalMinutes phút (PBL4)." -Force | Out-Null

Write-Host "Đã tạo Scheduled Task '$TaskName': chạy ai\predict.py cho $DeviceId mỗi $IntervalMinutes phút, bắt đầu sau 1 phút."
Write-Host "Xem trạng thái: Get-ScheduledTaskInfo -TaskName '$TaskName' | Format-List LastRunTime, LastTaskResult, NextRunTime"
