# (사용자가 직접 실행) 매일 05:00 저비용 분석을 Windows 작업 스케줄러에 등록한다. PC 가 꺼져 있었으면 켜진 뒤 실행.
# 해제: Unregister-ScheduledTask -TaskName "VideoLabResearch" -Confirm:$false
$lab = Split-Path $PSScriptRoot -Parent
$py = (Get-Command python).Source
$action = New-ScheduledTaskAction -Execute $py -Argument "automation/daily.py" -WorkingDirectory $lab
$trigger = New-ScheduledTaskTrigger -Daily -At 05:00
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName "VideoLabResearch" -Action $action -Trigger $trigger -Settings $set -Force -Description "AI 영상 편집 연구소 매일 저비용 분석" | Out-Null
Write-Host "등록 완료: 매일 05:00"
