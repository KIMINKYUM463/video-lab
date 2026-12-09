# (사용자가 직접 실행) 저비용 분석을 1시간마다(회당 10편, 실행 중이면 잠금으로 건너뜀 = 사실상 연속 실행) Windows 작업 스케줄러에 등록한다. PC 가 꺼져 있었으면 켜진 뒤 실행.
# 해제: Unregister-ScheduledTask -TaskName "VideoLabResearch" -Confirm:$false ; Unregister-ScheduledTask -TaskName "VideoLabResearch2" -Confirm:$false
# 주의: 실행 중에 다시 등록하면 돌던 분석이 끊긴다 (2026-12-08 사고)
$lab = Split-Path $PSScriptRoot -Parent
$py = (Get-Command python).Source
# 창을 숨긴다: 새벽에 뜬 검은 창을 닫으면 분석이 끊긴다 (2026-12-07 05:00 실행이 그렇게 끊김)
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"python automation/daily.py --n 10 *> logs/daily_last.txt`"" -WorkingDirectory $lab
# 영상마다 측정·분석에 15분쯤 걸려 다운로드가 자연히 띄엄띄엄 된다(연속 3편 몰아 받기 아님). 막히면 daily.py 가 6시간 쉰다
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddHours(5) -RepetitionInterval (New-TimeSpan -Hours 1)
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName "VideoLabResearch" -Action $action -Trigger $trigger -Settings $set -Force -Description "AI 영상 편집 연구소 매일 저비용 분석" | Out-Null
# 작업자 2: 같은 대기열을 선점 방식으로 나눠 받는다(같은 영상 중복 없음). GPU 를 둘이 같이 쓴다 — 메모리 부족이면 이 작업만 지운다
$action2 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"python automation/daily.py --n 10 --worker 2 *> logs/daily_last2.txt`"" -WorkingDirectory $lab
$trigger2 = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddHours(5).AddMinutes(30) -RepetitionInterval (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "VideoLabResearch2" -Action $action2 -Trigger $trigger2 -Settings $set -Force -Description "AI 영상 편집 연구소 분석 작업자 2" | Out-Null
Write-Host "등록 완료: 작업자 2명, 각자 1시간마다 (회당 10편, 실행 중이면 건너뜀)"
