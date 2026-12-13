# (사용자가 직접 실행) 저비용 분석을 하루 세 번(05·13·21시) 회당 10편 돌린다. PC 가 꺼져 있었으면 켜진 뒤 실행.
# 2026-12-12: 1시간마다·작업자 2명으로 돌리다 12-11 03:58 유튜브 봇 확인에 막히고 403 도 늘어(12-11: 완료 67편, 실패 11편) 하루 3회·1명으로 줄였다. 시작 때 yt-dlp 를 최신으로 올린다.
# 해제: Unregister-ScheduledTask -TaskName "VideoLabResearch" -Confirm:$false
# 주의: 실행 중에 다시 등록하면 돌던 분석이 끊긴다 (2026-12-08 사고)
$lab = Split-Path $PSScriptRoot -Parent
# 창을 숨긴다: 새벽에 뜬 검은 창을 닫으면 분석이 끊긴다 (2026-12-07 05:00 실행이 그렇게 끊김)
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"python -m pip install -q -U yt-dlp; python automation/daily.py --n 10 *> logs/daily_last.txt`"" -WorkingDirectory $lab
$trigger = @((New-ScheduledTaskTrigger -Daily -At 5am), (New-ScheduledTaskTrigger -Daily -At 1pm), (New-ScheduledTaskTrigger -Daily -At 9pm))  # 8시간 간격: 몰아 받으면 403
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName "VideoLabResearch" -Action $action -Trigger $trigger -Settings $set -Force -Description "AI 영상 편집 연구소 매일 저비용 분석" | Out-Null
if (Get-ScheduledTask -TaskName "VideoLabResearch2" -ErrorAction SilentlyContinue) { Disable-ScheduledTask -TaskName "VideoLabResearch2" | Out-Null }
Write-Host "등록 완료: 매일 05·13·21시, 회당 10편 (작업자 2는 꺼짐)"