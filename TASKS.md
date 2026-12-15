# TASKS

> 자동 생성 파일 (`python automation/lab.py tasks`). 직접 고치지 말고 `task-add`/`task-set`을 쓴다.

| ID | P | 상태 | 과제 | 담당 | 진행 | 다음 |
|---|---|---|---|---|---|---|
| T0051 | 1 | todo | 제이린 스타일 채널 5편 화면 분석 (Gemini 구간 + 프레임 눈 확인) | broll-visualizer | 2026-12-05 00:27 시작 후 사용자 요청(크레딧 절약)으로 중단 — 결과 저장 안 됐을 수 있음, 처음부터 다시 | 사용자: 적용 우선순위 판단. VJ-14·18·21 구현(새 과제), 본론 구간 빈도 측정은 미실시 |
| T0026 | 2 | todo | 부업 인터뷰 미확보 3편 측정 (B0a5ak9dxaU Zb5vC6OAMCk mtt8jIsIdQg) |  |  | 2026-12-04 09:10 이후 scripts/measure_refs.sh B0a5ak9dxaU Zb5v |
| T0029 | 2 | todo | P2 편집점 앞 여유(30~60ms)+크로스페이드 실험 | cut-editor |  |  |
| T0033 | 2 | todo | 재사용 시연 클립 쉼 자르기 (1540ms·1360ms → ≤300ms) | cut-editor |  |  |
| T0035 | 2 | todo | 과일장수 질문 카드 길이 = 질문 음성+0.3s, 반복 질문 발화 자르기 | cut-editor |  |  |
| T0038 | 2 | todo | 흰 아이콘 슬라이드 정지 해소 (W-5): 슬라이드 1장 ≤10s, 변화 간격 ≤5s | motion-camera |  |  |
| T0042 | 2 | todo | 자막 측정기(captions.py) 실사·박스·애니메이션 자막 검증 | typography |  |  |
| T0043 | 2 | todo | vlab audio: 클리핑·급상승 위치 보존 + 원본 삭제 전 근거 프레임 저장 | engine-developer |  |  |
| T0044 | 2 | todo | QC-001 v0.2: 배경음 위 하드 컷 탐지 (표본 불연속·클릭 또는 전사 결합) | cut-editor |  |  |
| T0045 | 2 | todo | CT-001 B 재편집: 새 컷을 whisper t0 대신 파형 에너지 onset 기준으로 실제 발화 도중에 두기 (T0022 QC 후속) | engine-developer |  |  |
| T0049 | 2 | todo | 쉼 줄이기 규칙을 파형 기반으로 다시 설계 | cut-editor | 파형 기준 pause_trim 구현·측정 완료(pause_trim.md). 적용 여부는 새 과제(듣고 결정)로 분리. |  |
| T0063 | 2 | todo | batch4 효과 재편집: 가림 범위(대상이 보이는 모든 구간)·blur 강도 + 화면 문구 잘라쓰기(aside2·logoSub·aside1) | typography |  |  |
| T0093 | 2 | todo | 효과 묶음 안 본 조합 시험 | motion-camera |  |  |
| T0031 | 3 | todo | P2 아이콘 슬라이드 정지 줄이기: 요소를 말 단어 시점에 순차 등장 | motion-camera |  |  |
| T0046 | 3 | todo | VFR 원본 측정 프레임 번호 재확인: vlab passthrough 수정(T0022) 전 측정본 중 frames_decoded != frames_expected 인 영상 찾아 재측정 | frame-analyst |  |  |
| T0090 | 3 | todo | 이른 효과·자막 허용값(0.25초) 다른 편에서 검증 | qc-inspector |  |  |
| T0091 | 3 | todo | 자막 보정 refine_subs 가 놓친 3줄 (speech_start) | typography |  |  |
| T0092 | 3 | todo | 질문 카드 없는 일반 컷의 말끝 잘림 검사 | qc-inspector |  |  |
| T0094 | 3 | todo | 쉼 줄이기(pause_trim) 적용 여부: 전/후 듣고 결정 | audio-mixer |  |  |
| T0052 | 2 | in_progress | 자막 디자인: 배경 따라 자막색 바뀜(VJ-12)·키워드 강조 규칙 | typography | 70편 강조 규칙 5개 도출(문서). 프리셋과 재현 렌더 비교 이미지는 아직 없음. | 규칙을 preset 로 만들고 재현 렌더 비교 이미지 생성 |
| T0061 | 2 | in_progress | 매일 분석 3편 | reference-researcher | 측정 중 |  |
| T0065 | 2 | in_progress | 7편 전체(W3) 재편집: 단계·체크 타이밍 2곳 + 기존 4프레임 컷 + check_flash 확대 오탐 |  | 검수 도구 쪽만 완료: check_flash 확대 오탐(8270) 제거, 시각 결함 2건 검출 재현. 7편 전체 재렌더·시각 수정은 이 기록에  | 결함 2곳(신청 30.08 등) 시각 수정 후 재렌더, 연속 프레임으로 확인 |
| T0072 | 2 | in_progress | 질문 카드 뒤 4프레임 근접 샷 | cut-editor | 원인 찾고 수정, 3구간 렌더에서 짧은 샷 0곳. 실제 build.py 반영은 승인 대기 | 7편 전체를 fixed props 로 렌더 후 check_video 전체 짧은 샷 0 확인 (분할창 끝 0. |
| T0041 | 3 | in_progress | 실사 컷 vs 자막·요소 교체 구분 (인터뷰) | frame-analyst | 정답 180개로 diff>=85.75 문턱: 시험 정밀도 0.82/재현율 0.875 (목표 0.9 미달, 표본이 diff 상위 20개뿐). 도구 | 전체 컷 표본 또는 다른 단서(자막 교체 구분)로 0.9 도전 |
| T0064 | 3 | in_progress | Wings 기존 1프레임 튐 2건(D부터 있음) + batch4 코드 잠재 위험 3건 | motion-camera | A(14.66초)는 v0.5.1, 자막/얼굴 원/가림 확대 추적은 v0.6.0 에서 이미 해결. 이번에 가림 누락 2가지 수정. 남은 것: B( | B 처리 방침 기록, 기존 효과 전체 회귀 렌더 |
| T0028 | 1 | blocked | 편집 Claude 연결: 연구 결과를 편집 스킬로 배포 | engine-developer | AI윙스랩·AI롱폼연구소는 같은 편집 방식(사용자 2026-12-04). 편집 프로젝트 위치·렌더 도구는 아직 미확인 | 막힘: 사용자 확인 필요: 다른 PC에서 인터뷰 편집에 쓰는 프로젝트 폴더/스킬 이름과 렌더 방식. .claude/skills 작성은 대화 세션에서 |
| T0032 | 1 | blocked | AI 인터뷰어 질문 카드 정지 줄이기: 질문 음성 1문장(≤4s)+카드 ≤5s | viewer-psychology | 이 PC 확인: ~/Downloads/윙스님_4주차_업로드/2026-12-02/V17~V19 폴더엔 최종 mp4·썸네일·제목txt 만 있음. s | 막힘: 사용자 확인 필요: V 계열(인터뷰짬뽕 질문 카드) 편집 파이프라인 소스(plan·질문 음성 대본 생성 코드·소재)가 어느 PC/경로에 있는지. 받으면 대본 규칙 수정+재렌더 가능 |
| T0055 | 1 | blocked | AI윙스 프로그램: 질문 카드 컴포넌트 누락·마지막 flow 시각 버그 (사용자 승인 후 원본 반영) | engine-developer | 원본 읽기 확인: v2 Wings.tsx EVENT·ORDER 에 question 없음(v1 866·893행엔 있음, themes.tsx 도 v | 막힘: 사용자 승인 필요: v2 원본 Wings.tsx 에 question 카드 반영(안 A v1 모양 / 안 B 종이 카드 선택) |
| T0010 | 1 | needs_review | 프로젝트 서브에이전트 실제 호출 확인 | knowledge-keeper | Agent 도구 목록에 프로젝트 에이전트 14개 모두 인식됨. qc-inspector 실제 호출 성공(도구 37회, 6분) → quality-c | T0014 해결 후 qc-inspector 재호출해 vlab probe/audio 재측정 일치 확인, QC  |
| T0012 | 1 | needs_review | 레퍼런스 자막 디자인 측정 (EO·김작가) | typography | EO(대사 자막 98.9%, Pretendard SemiBold 후보 -4%자간, 49px, 하단 8.8%) / 김작가(대사 자막 없음, Q 질 | findings 문서 정리, EO 자막-발화 타이밍 차이 계산 |
| T0020 | 1 | needs_review | 운영 4채널 기준선 측정 (AI윙스랩·코딩하는 과일장수·AI롱폼연구소·AI윙스스쿨) | frame-analyst | 8편 전부 vlab all+subs 측정 완료, compare.py 표와 시트 육안 확인(편당 1장) 기록 | qc-inspector/다음 세션이 시트를 더 보고 T0021 진단에 활용; 8편 분포 표 해석 보완 |
| T0021 | 1 | needs_review | 운영 채널 편집 진단 리포트 (레퍼런스 대비 차이와 개선안) | viewer-psychology | 8차: YT 해제 후 xfSY·0rFb0 다운로드·측정, 롱폼·스쿨 6편 같은 지표표(t21h_table.py). 4-D Gemini 추정을 측 | qc/별도 세션 리뷰. L-0(같은 편집 방식=강의형 파이프라인?) 사용자 확인 |
| T0027 | 1 | needs_review | 자막 문구 결합: subs.py 구간 + Gemini 문구 짝짓기 | engine-developer | engine/caption_join.py v0.1: subs.py 구간 시각·박스 + Gemini 질문 문구를 '자막 문구↔구간 전 15s~후  | 다른 채널(자막·질문 형식 다른 영상)에서 재검증 — 같은 영상으로 만든 규칙이라 과적합 가능. 발화 없는  |
| T0037 | 1 | needs_review | 새소재 파이프라인 마스터 TP 리미터 (T1 TP +0.8, 클리핑 24) | audio-mixer | T1 리미터 시험. compressor=anull·목표=원본 LUFS. 천장 0.55 는 100ms 블록 22.6% 감쇠라 과함, 0.65 →  | qc-inspector 로 v4 재검수(지연·청취 위험 7:13·8:18·19:07). LUFS 감소 해결안 |
| T0047 | 1 | needs_review | AI윙스 프로그램에 마스터링 단계 추가 (복사본에서) | audio-mixer | W1 복사본 mix.py 의 loudnorm+AAC 를 engine/loudness.fix(deliver-remotion-14)로 교체, 16비 | 사용자 승인 후 원본 mix.py 에 2곳 반영(문서 참고). 리미터 천장 조정은 T0040 에서 함께 |
| T0048 | 1 | needs_review | W1 B2 급시작 5곳 원인 찾기 (질문 음성·답변 경계 가설) | cut-editor | B2 급시작 5곳(4지점)을 audio.json 편집 이벤트·원본 소재 10ms 레벨과 대조: 4건 질문 TTS(q05·q07) 안 발화 시작, | B2 질문 TTS 아래 BGM 게이트 덜 열림 가설 확인(시청 평가), T0054 |
| T0050 | 1 | needs_review | C 버전: 제이린식 화면 편집을 AI윙스 7편 후킹+서론에 적용 (복사본) | motion-camera | lab-work/W1 복사본 Wings.tsx 에 question(VJ-01 종이 카드)·table(VJ-04)·bumper(VJ-07)·big | 사용자가 compare.html 에서 A vs C 시청 판단. 독립 qc-inspector 검수(미실시).  |
| T0002 | 2 | needs_review | 정보형 대형 채널 레퍼런스 후보 10편 선정 | reference-researcher | research/references/index.md 에 10편(§7 항목: 채널·URL·제목·업로드·구독·조회·길이·장르·해상도/FPS(미측정은 | 슈카월드 glG__Zh1woE 제목·채널ID 확인, 다음 측정 묶음(휴먼스토리 scQzcBEC9GA·지식인사 |
| T0004 | 2 | needs_review | 문장 간 쉼 길이 분포 비교 (H1) | cut-editor | 인터뷰 2편 vs 윙스팜 비교: 우리 TTS가 더 느리고(5.5 vs 6.5음절/s) 문장끝 쉼이 더 김(0.22 vs 0.12~0.15s).  | 슈카월드 glG__Zh1woE 측정 후 판정 |
| T0005 | 2 | needs_review | 정지 화면 구간 분포 비교 (H2) | frame-analyst | still_dist.py 로 레퍼런스 인터뷰 4편 + e20 + 과일장수 3편 + 외주 1편 정지/이벤트 분포 비교표. ≥3s정지 시간비 레퍼런 | 설명형 레퍼런스 3편 측정(T0020/T0026 YT 차단 해제 후) 후 재검; 윙스팜 추가 편 확보 |
| T0007 | 2 | needs_review | 실사 말하기 영상 컷 편집 벤치마크 만들기 | cut-editor | 실제 발화(FfWQ 300-420s) 단어 10곳 하드 컷 × 배경 4종 벤치. QC-001: 무음 10/10, -55dBFS 4/10, -40 | T0044(QC-001 v0.2). 사용자 원본(깨끗한 녹음) 확보 시 같은 벤치 재실행 |
| T0015 | 2 | needs_review | 부업 인터뷰 상위 5편 측정 결과 비교 분석 | viewer-psychology | subs.json 있는 5편(김작가·EO·윙스팜·oqnDkP1FEg8·FfWQMdOH5LY)으로 compare 표 작성. FfWQ subs.py | T0026 해결 시 3편 추가 측정해 표 갱신; T0025 노란 자막 측정 후 자막 지표 재계산; 독립 검토 |
| T0017 | 2 | needs_review | 구독자 100만+ 인터뷰 채널 측정 (지식인사이드·휴먼스토리·월급쟁이부자들·신사임당·삼프로) | reference-researcher | 5/5 채널 측정 완료(신사임당 rfMI·삼프로 kALU). compare 5편 표(findings/..._T0017_compare5.md)+자 | qc-inspector 검토; 분류기에 자막없음형 추가, subs.py 구간 카운트 불일치 확인 |
| T0018 | 2 | needs_review | 질문 챕터 자막 자동 생성 모듈 (TY-002 구현) | engine-developer | engine/question_chapters.py v0.1 구현, tests/test_question_chapters.py(합성 정답+김작가 실 | 다른 채널 질문 자막 정답으로 재검증(과적합 확인), preset 으로 렌더 비교, 독립 검토 |
| T0022 | 2 | needs_review | CT-001 실험 재설계: 운영 채널 영상에서 화면 전환을 발화 도중으로 | engine-developer | 운영 채널 46편 발화도중 컷 비율 재계산: 이미 0.59~0.95(CT-001 개선 여지 작음). T1 455~565s A/B 렌더(exper | T0045(파형 onset 보정 후 B 재편집) 결과로 CT-001 적용 여부 최종 판단; T0046 VFR |
| T0023 | 2 | needs_review | 운영 채널 영상 독립 검수 (qc-inspector) | qc-inspector | 4채널 최상위 영상 qc 4/4 리포트, 전부 PASS-WITH-ISSUES. 공통: 컷 경계 오디오 하드컷. 서브에이전트 쓰기 차단→메인이 옮 | 후속 과제 등록: 컷 페이드+게이트 감쇄, subs.py OCR, 자막-화면요소 겹침 검사 |
| T0025 | 2 | needs_review | subs.py 색 자막(노란 진행자 자막) 측정 확장 | typography | subs.py 흰+노랑 색별 마스크 분리 측정(color·by_color), 색 바뀌면 구간 분리. test_subs 노랑/흰 교대 정답 4/4 | 독립 검토(qc/typography); T0015 자막 지표를 by_color 로 재계산; 정지 노란 글씨  |
| T0030 | 2 | needs_review | OZ 외주 편집본 음량 정규화 기준 적용 (-27.3 -> -16 LUFS) | audio-mixer | qc-inspector 가 OZ_l65·OZ_dyn 독립 측정: l65 -16.2/TP-1.7/LRA6.9 배경차 감소 3.13/4.95/3.1 | 사용자 검토: 섞인 오디오 LRA·배경차 report_only 결정 승인 여부. 효과음 강조 소실은 스템 분 |
| T0040 | 2 | needs_review | 1206m 납품 재마스터링: 리미터 과다 완화 |  | 고정 천장 0.65 원인 확인 후 loudness.py 수정, 7개 소리 모두 목표 LUFS/TP 충족·감쇠 감소(W1 믹스 >3dB 10.3% | 사람이 W1_mix_old/final, 1206m_raw_old/final(413·670·722초), swe |
| T0058 | 2 | needs_review | 7편 전체에 효과 14개 적용 (W3) | qc-inspector | v5 독립 QC 통과. 사용자 비교 확인 대기 |  |
| T0036 | 3 | needs_review | gemini_video.py 구간 밖 시각 검출: --start/--end 지정 시 결과 시각이 범위 밖이면 경고·플래그 | engine-developer | out_of_range() 추가: --start/--end 지정 시 t/t0/t1/hook_ends_t 가 범위(±1s) 밖이면 경고 출력+ge | qc 검토. 구간 상대 시각(0 기준)으로 답하는 경우와 구분할지 결정 |
| T0053 | 3 | needs_review | subs.py 정지 노란 글씨 오검출 억제 + 다른 색(빨강·하늘) 자막 | typography | subs.py: 고정 색 글씨 제외 + 빨강/하늘 자막 추가. 합성·실영상 시험 통과(HcmWo 흰 구간 0/38->36/38, 실영상 13개  | oqn·FfWQ 로 노란 구간 정밀도 재확인, 독립 검수 |
| T0001 | 1 | done | 레퍼런스 영상 접근 정책 결정 받기 | reference-researcher | 사용자 허용(2026-12-04): 분석용 다운로드 허용. 조건·저장 규칙 기록 |  |
| T0008 | 1 | done | Claude Code CLI 설치 확인과 자율 루프 실제 1회 실행 | release-manager | run --once 실제 실행 성공(645s, 사용량 약 $2.66): 과제 선택→qc-inspector 호출→리포트→상태 기록. 문제 2건(P | run --once 결과 확인 |
| T0014 | 1 | done | 서브에이전트 tools 에 PowerShell 추가 (Windows 셸 실행) | release-manager | 사용자 승인(2026-12-04 '권한 줘'): 에이전트 14개 tools 에 PowerShell 추가, 자율 실행 allowedTools 에  | 승인 후 편집 → 새 세션에서 qc-inspector 로 vlab probe 실행 확인 |
| T0034 | 1 | done | 과일장수 hook 첫 슬라이드 정지 해소: 첫 10초 정지 8.2/8.7s → ≤3s | motion-camera | [2026-12-04 사용자 지시로 원복] 과일장수 edit/ 소스 8개를 lab-work/T0034/backup 에서 복구. 개선(MC-001 | T0039: 마스터링 단계 고정 후 e1204m·e1206m 전체 길이 재렌더 |
| T0039 | 1 | done | 과일장수 납품 마스터링 단계 고정 + e1204m·e1206m 전체 재렌더 | motion-camera | [2026-12-04 사용자 지시로 원복] deliver.py·out/deliver·raw_e1204m/e1206m·t0039 로그를 lab-w | T0040: 1206m 리미터 완화 후 재마스터링, 결과 좋으면 out/deliver 를 납품본으로 교체(사 |
| T0003 | 2 | done | 장면 전환 vs 자막/요소 교체 구분 | engine-developer | vlab.detect_events 하드 변화마다 kind=scene(앞1초 움직인 프레임<0.3)|motion. wingsfarm-e20 pla | T0041 실사 컷 vs 자막 교체; 압축 유튜브 그래픽 영상에서 0.05 문턱 검증 |
| T0006 | 2 | done | 자막 OCR·위치·크기 측정 도구 | engine-developer | analyze/captions.py(전 프레임, blackhat/tophat 글자 마스크, IoU 교체 검출, 글자색 k-means, Windo | 실사·박스·애니메이션 자막 검증은 신규 과제로 |
| T0009 | 2 | done | GitHub private 저장소 연결 | release-manager | https://github.com/KIMINKYUM463/video-lab push 완료, 자동 실행이 매 실행 push 중 | 다른 PC에서 clone + scripts/update.ps1 실행 결과 확인 |
| T0016 | 2 | done | 부업 인터뷰 지정 채널 측정 (돈터치·일터뷰·현장속으로·머니멘터리) | reference-researcher | 일터뷰 iHCmjnJRmIg 측정(vlab+subs+words) 후 index·findings 갱신, 4채널 모두 완료. 공통: 컷 간격 중앙  |  |
| T0054 | 2 | done | check_video 급시작을 편집점/소재 안 발화로 구분 | cut-editor | check_video --build: 클립 경계 +-30ms 안 급시작만 편집점으로, 나머지는 소재 안 소리 시작. B2 5건 편집점 0/소재  |  |
| T0056 | 2 | done | VJ-14·18·21 그래픽 컴포넌트 구현(소스 없이 재현 가능한 제이린식 기술) | motion-camera | xmark(VJ-14)·stepbar(VJ-21)는 이미 배포·검수 완료였고, 없던 누적 타이포 sumtype(VJ-18)을 레퍼런스 측정(5프 |  |
| T0057 | 2 | done | xfade 끝 1프레임 확대 튐 수정 (batch2 QC2) | editor | QC3 독립 재검수 PASS: xfade f221 단일 컷(27.03, 직후 0.35), check_flash 결함 2개 검출·정상 5개 통과, |  |
| T0059 | 2 | done | 효과 3차 묶음 (W4) | qc-inspector | 2차 독립 검수 PASS, v0.6.0 합치기 대기 |  |
| T0060 | 2 | done | 효과 4차 묶음 (W5) | typography | 재검수 PASS, v0.6.0 합치는 중 |  |
| T0062 | 2 | done | batch3 효과 재편집: 제목 카드 퇴장 겹침 + 흐림채움→분할 고스트 |  | 2차 독립 재검수 PASS: T-1 닦아내기 겹침 없음(f29-35), T-2 한 구절, F-1 f142->f143 컷 고스트 없음, F-2 f |  |
| T0066 | 2 | done | v0.6.0 합치기 (효과 23개) | release-manager | v0.6.0 출시(효과 24개, 최종 재검수 PASS) |  |
| T0067 | 2 | done | 기술 DB를 효과 23개와 맞추기 | knowledge-keeper | 효과 24개 DB 반영(검수 완료 19), 후보 21개, 규칙 8개 |  |
| T0068 | 2 | done | 그래픽 밀도 기준 | viewer-psychology | 7편이 레퍼런스보다 3~10배 빽빽. 밀도 규칙 후보(가설) 작성 |  |
| T0069 | 2 | done | 너무 짧은 샷 검사 | cut-editor | 0.4초 미만 샷 검출(100만+ 5채널 최단 0.5초), 7편 C에서 15곳 |  |
| T0070 | 2 | done | 효과음 규칙 | sound-designer | 레퍼런스는 강조 그래픽에만 효과음(후킹 5/분, 본문 0.06/분). 우리 C는 12.4/분 |  |
| T0071 | 2 | done | 검수 규칙: 효과 시각 onset·잘라 쓰기 자동 검사 | knowledge-manager | check_video 가 효과 시각을 plan_effects.speech_start 와 대조(허용 0.25초)하고 문구가 말 연속 구간에 있는지 |  |
| T0073 | 2 | done | 밀도 규칙을 자동 배치에 연결 | engine-developer | 실제 wav로 crest 확인(money 9.7, panel 11.8 = W3 값과 일치). Sonnet 58k 토큰 |  |
| T0074 | 2 | done | v0.6.0 가림 상자가 흐림 채움·B롤 위에 뜸 (합친 코드) | motion-camera | 독립 재검수 PASS (qc2): 흐림 채움 f4131~f4225 상자 영역 ≤1.05, B롤 중 상자 없음, 1.0·1.42배 인물 화면 가림 |  |
| T0075 | 2 | done | 7편 최종본(v2) 재편집: 패널 없는 SPLIT 구도 정리 + 카드 되살리기 점수 버그 |  | v3~v5 반영 |  |
| T0077 | 2 | done | 7편 v3 재편집: 1559 튐·카드 간격 0·step 효과음 크기·255.2 이중 컷 | engine-developer | v4에서 4건 해결 |  |
| T0078 | 2 | done | 7편 v4 재편집: 12.9s Q1 카드 퇴장 뒤 0.23초 짧은 샷(386→393) | engine-developer | v5 QC 통과 |  |
| T0013 | 3 | done | 마스터링 기준 재검토 (−16.2 LUFS, −2.7 dBTP) | audio-mixer | 납품 기준 -14 LUFS ±0.3, TP<=-1.5 유지 결정(12-09 TP -3.4 유지는 폐기). 근거: 레퍼런스 분포 + 리미터 전후  |  |
| T0076 | 3 | done | check_video 짧은 샷: 카메라 컷 직후 원본 점프 컷(면적<0.3) 놓침 |  | 255.2 포함 해결 |  |
| T0079 | 3 | done | 대기열 레퍼런스 선별·보충 | reference-researcher | 대기열 25편 추가(중복0, 뉴스·폭로 제외), 검색어 5개 추가 |  |
| T0080 | 3 | done | 레퍼런스 첫 30초 구조 통계 | viewer-psychology | 표본 38(조회 상·하 각12). 상위 전부 첫 그래픽 9초 이내. 규칙 5개는 가설 — 지속률 데이터 필요 |  |
| T0081 | 3 | done | 레퍼런스 음량 분포 | audio-mixer | 표본 107(외부 레퍼런스만은 82). 목표 -14 LUFS 유지. LRA 3.7 과압축 여부는 청취 필요 |  |
| T0082 | 3 | done | 레퍼런스 컷 리듬·무음 통계 | cut-editor | 레퍼런스 58편: 쉼 중앙 160ms, 평균 샷 4.19s. v5 3.61s. 규칙 5개(경향 수준) |  |
| T0083 | 3 | done | 오늘 분석 기술 후보 정리 | knowledge-keeper | 후보 9건 추가, 중복 16건 제외 (Haiku 65k 토큰) |  |
| T0084 | 3 | done | 레퍼런스 자막 스타일 통계 | typography | 65편 4.7만 구간: 글자 높이 5.65%, 하단 8.6%, 1줄 75%, 흰색 89%. ep7 비교는 subs 측정 후 |  |
| T0085 | 3 | done | 레퍼런스 줌·컷 리듬 | motion-camera | 레퍼런스 첫 2분 화면 변화 분당 23회 vs ep7 15~17회. 줌은 주로 증거 화면 클로즈업 |  |
| T0086 | 3 | done | 실제 증거 화면 촬영 목록 | broll-visualizer | 38편 중 18편 실촬영 증빙. 직접 촬영 샷리스트 11개 |  |
| T0087 | 3 | done | 효과음 라이브러리 측정 | sound-designer | 효과음 53개 측정 → presets/sfx_library.json |  |
| T0088 | 3 | done | 새 후보 9건 근거 검증 | frame-analyst | RC-17~25: 근거 있음 8, 약함 1(RC-25), 틀림 0 |  |
| T0089 | 3 | done | v0.7.0 변경 기록 초안 | release-manager | CHANGELOG 0.7.0 초안(미배포). 배포는 사용자 승인 필요 |  |
| T0011 | 1 | dropped | CT-001 실험: explainer 장면 전환을 문장 도중으로 옮기기 | engine-developer | 사용자 지시(2026-12-04): 윙스팜은 개선 대상 아님. CT-001 실험은 운영 채널 영상으로 재설계(T0022) |  |
| T0019 | 2 | dropped | 윙스팜 20편 QC 지적사항 실험 (E1 스크롤 저더·E2 흰 화면·E4 정지 장면) | engine-developer | 사용자 지시(2026-12-04): 윙스팜은 개선 대상 아님 |  |
| T0024 | 2 | dropped | 유튜브 차단 해제 후 실패한 3편 재측정 (B0a5ak9dxaU Zb5vC6OAMCk mtt8jIsIdQg) | reference-researcher | T0026 과 중복 |  |
