# TASKS

> 자동 생성 파일 (`python automation/lab.py tasks`). 직접 고치지 말고 `task-add`/`task-set`을 쓴다.

| ID | P | 상태 | 과제 | 담당 | 진행 | 다음 |
|---|---|---|---|---|---|---|
| T0011 | 1 | todo | CT-001 실험: explainer 장면 전환을 문장 도중으로 옮기기 | engine-developer |  |  |
| T0002 | 2 | todo | 정보형 대형 채널 레퍼런스 후보 10편 선정 | reference-researcher | 후보 64편(research/references/side_hustle_interview_candidates.md). 상위 5편은 대화 세션이 s | N잡연구소 채널 확인(사용자), 다음 측정 묶음 선정 |
| T0003 | 2 | todo | 장면 전환 vs 자막/요소 교체 구분 | engine-developer |  |  |
| T0005 | 2 | todo | 정지 화면 구간 분포 비교 (H2) | frame-analyst | EO 시각 변화 간격 p90 5.5s/정지 최장 8s, 우리 p90 23s/13.3s. 인터뷰라 직접 비교 한계 | 설명형 레퍼런스 측정 |
| T0006 | 2 | todo | 자막 OCR·위치·크기 측정 도구 | engine-developer |  |  |
| T0007 | 2 | todo | 실사 말하기 영상 컷 편집 벤치마크 만들기 | cut-editor |  |  |
| T0013 | 3 | todo | 마스터링 기준 재검토 (−16.2 LUFS, −2.7 dBTP) | audio-mixer |  |  |
| T0014 | 1 | blocked | 서브에이전트 tools 에 PowerShell 추가 (Windows 셸 실행) | release-manager | 원인 확인: tools 에 Bash만 있고 이 PC 셸 도구는 PowerShell. 수정 내용 = 각 파일 4행 'Grep, Bash' → 'G | 막힘: 자율 세션 권한에서 .claude/agents 쓰기와 python 실행(lab.py·vlab.py)이 거부됨. 사용자 승인 필요: (1) .claude/agents/*.md 14개 편집 (2) 자율 실행 시 python 명령 허용 설정 |
| T0008 | 1 | needs_review | Claude Code CLI 설치 확인과 자율 루프 실제 1회 실행 | release-manager | CLI 2.1.335 설치·로그인 완료(2026-12-04), python→claude.CMD 표준입력 호출 확인 | run --once 결과 확인 |
| T0010 | 1 | needs_review | 프로젝트 서브에이전트 실제 호출 확인 | knowledge-keeper | Agent 도구 목록에 프로젝트 에이전트 14개 모두 인식됨. qc-inspector 실제 호출 성공(도구 37회, 6분) → quality-c | T0014 해결 후 qc-inspector 재호출해 vlab probe/audio 재측정 일치 확인, QC  |
| T0012 | 1 | needs_review | 레퍼런스 자막 디자인 측정 (EO·김작가) | typography | EO(대사 자막 98.9%, Pretendard SemiBold 후보 -4%자간, 49px, 하단 8.8%) / 김작가(대사 자막 없음, Q 질 | findings 문서 정리, EO 자막-발화 타이밍 차이 계산 |
| T0004 | 2 | needs_review | 문장 간 쉼 길이 분포 비교 (H1) | cut-editor | 인터뷰 2편 vs 윙스팜 비교: 우리 TTS가 더 느리고(5.5 vs 6.5음절/s) 문장끝 쉼이 더 김(0.22 vs 0.12~0.15s).  | 슈카월드 glG__Zh1woE 측정 후 판정 |
| T0009 | 2 | needs_review | GitHub private 저장소 연결 | release-manager | https://github.com/KIMINKYUM463/video-lab 에 main push 완료 | 다른 PC에서 clone + scripts/update.ps1 실행 결과 확인 |
| T0001 | 1 | done | 레퍼런스 영상 접근 정책 결정 받기 | reference-researcher | 사용자 허용(2026-12-04): 분석용 다운로드 허용. 조건·저장 규칙 기록 |  |
