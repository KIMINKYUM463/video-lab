# (사용자가 직접 실행) 로그인할 때 자율 연구 루프를 자동 시작하는 Windows 작업 스케줄러 항목을 만든다.
# 해제: Unregister-ScheduledTask -TaskName "VideoLabResearch" -Confirm:$false
$lab = Split-Path $PSScriptRoot -Parent
$py = (Get-Command python).Source
$action = New-ScheduledTaskAction -Execute $py -Argument "automation/lab.py run" -WorkingDirectory $lab
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 23)
Register-ScheduledTask -TaskName "VideoLabResearch" -Action $action -Trigger $trigger -Settings $set -Description "AI 영상 편집 연구소 자율 루프"
Write-Host "등록 완료. 지금 시작: Start-ScheduledTask VideoLabResearch / 멈춤: python automation/lab.py stop"
