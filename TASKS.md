# TASKS

> 자동 생성 파일 (`python automation/lab.py tasks`). 직접 고치지 말고 `task-add`/`task-set`을 쓴다.

| ID | P | 상태 | 과제 | 담당 | 진행 | 다음 |
|---|---|---|---|---|---|---|
| T0010 | 1 | todo | 프로젝트 서브에이전트 실제 호출 확인 | knowledge-keeper |  |  |
| T0011 | 1 | todo | CT-001 실험: explainer 장면 전환을 문장 도중으로 옮기기 | engine-developer |  |  |
| T0012 | 1 | todo | 레퍼런스 자막 디자인 측정 (EO·김작가) | typography |  |  |
| T0003 | 2 | todo | 장면 전환 vs 자막/요소 교체 구분 | engine-developer |  |  |
| T0006 | 2 | todo | 자막 OCR·위치·크기 측정 도구 | engine-developer |  |  |
| T0007 | 2 | todo | 실사 말하기 영상 컷 편집 벤치마크 만들기 | cut-editor |  |  |
| T0013 | 3 | todo | 마스터링 기준 재검토 (−16.2 LUFS, −2.7 dBTP) | audio-mixer |  |  |
| T0002 | 1 | in_progress | 정보형 대형 채널 레퍼런스 후보 10편 선정 | reference-researcher | 3편 기록(인터뷰 2 측정 완료, 슈카월드 후보) | 장르 다양화: 인터뷰 1편 더(신사임당), 설명형 2편, 숏폼 2편 |
| T0005 | 2 | in_progress | 정지 화면 구간 분포 비교 (H2) | frame-analyst | EO 시각 변화 간격 p90 5.5s/정지 최장 8s, 우리 p90 23s/13.3s. 인터뷰라 직접 비교 한계 | 설명형 레퍼런스 측정 |
| T0008 | 1 | blocked | Claude Code CLI 설치 확인과 자율 루프 실제 1회 실행 | release-manager |  | 막힘: claude CLI 가 PATH에 없음. 사용자가 설치·로그인 필요: npm i -g @anthropic-ai/claude-code |
| T0004 | 2 | needs_review | 문장 간 쉼 길이 분포 비교 (H1) | cut-editor | 인터뷰 2편 vs 윙스팜 비교: 우리 TTS가 더 느리고(5.5 vs 6.5음절/s) 문장끝 쉼이 더 김(0.22 vs 0.12~0.15s).  | 슈카월드 glG__Zh1woE 측정 후 판정 |
| T0009 | 2 | needs_review | GitHub private 저장소 연결 | release-manager | https://github.com/KIMINKYUM463/video-lab 에 main push 완료 | 다른 PC에서 clone + scripts/update.ps1 실행 결과 확인 |
| T0001 | 1 | done | 레퍼런스 영상 접근 정책 결정 받기 | reference-researcher | 사용자 허용(2026-12-04): 분석용 다운로드 허용. 조건·저장 규칙 기록 |  |
