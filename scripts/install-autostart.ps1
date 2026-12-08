# (사용자가 직접 실행) 매일 05:00·13:00·21:00 저비용 분석(회당 3편 = 하루 9편)을 Windows 작업 스케줄러에 등록한다. PC 가 꺼져 있었으면 켜진 뒤 실행.
# 해제: Unregister-ScheduledTask -TaskName "VideoLabResearch" -Confirm:$false
$lab = Split-Path $PSScriptRoot -Parent
$py = (Get-Command python).Source
# 창을 숨긴다: 새벽에 뜬 검은 창을 닫으면 분석이 끊긴다 (2026-12-07 05:00 실행이 그렇게 끊김)
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"python automation/daily.py *> logs/daily_last.txt`"" -WorkingDirectory $lab
# 회당 3편은 유튜브 봇 확인 한도(docs/REFERENCE_POLICY.md), 8시간 간격으로 나눠 받는다
$trigger = @("05:00", "13:00", "21:00") | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName "VideoLabResearch" -Action $action -Trigger $trigger -Settings $set -Force -Description "AI 영상 편집 연구소 매일 저비용 분석" | Out-Null
Write-Host "등록 완료: 매일 05:00, 13:00, 21:00 (회당 3편)"
