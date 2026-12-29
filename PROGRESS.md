# PROGRESS

> 이 문서는: 연구소가 지금까지 한 일과 현재 상태의 사람용 요약.

> 수치는 `python automation/lab.py status` 에서 온다. 이 파일은 사람이 읽는 요약이다.

## 현재 단계 (지침 §62 기준)
| 단계 | 상태 | 근거 |
|---|---|---|
| 1 기존 환경 파악 | 완료 | 아래 '환경' |
| 2 연구 시스템 기반 | 완료(검증 일부) | 과제 DB·기술 DB·검증기·체크포인트 동작, tests/test_runner.py 통과. 서브에이전트 실제 호출은 미확인(T0010) |
| 3 영상 분석 환경 | 1차 완료 | vlab.py 5개 명령 실제 영상에 실행, 테스트·벤치마크 통과. OCR·객체 추적 미구현(T0006) |
| 4 레퍼런스 연구 | 진행 중 | 다운로드 허용(2026-12-04). 인터뷰 2편 전 구간 측정 완료 |
| 5~6 기술 구현·비교 실험 | 시작 전 | 기준선 측정만 있음 |
| 7 자율 연구 | 코드 완료, 실제 실행 미검증 | 가짜 claude로 정상/한도/오류 경로 검증. 실제 CLI 미설치(T0008) |
| 8 GitHub 공통 엔진 | 저장소 연결 | github.com/KIMINKYUM463/video-lab (private) push 완료. 다른 PC 미검증, 안정 태그 없음 |
| 9~10 | 시작 전 | |

## 환경 (연구 PC = DESKTOP-37OLVVQ, 2026-12-04)
i5-10400F · RAM 32GB · RTX 3060 12GB (CUDA 전사 동작) · 여유 디스크 약 33GB(부족한 편 — 레퍼런스 영상은 lab-work 에 쌓이므로 정리 규칙 필요)
Python 3.13 · ffmpeg 9.0.2 · Node 24 · git 2.56 · gh 없음 · Claude Code CLI 없음(데스크톱 앱만)
기존 시스템: explainer(Remotion), shopping-shorts 엔진(venv에 torch·librosa), studio(웹 UI).

## 최근 기록
- 2026-12-30 (898b8b8 이후) 화면 효과 74 → 77개(8차: wipe=DT-70·laugh=DT-02·preview=RC-15, bc20558·285eef7). 질문 카드·프롬프트 카드·연도 숫자·punch 의 흐림 배경이 한 프레임에 켜지거나 꺼지던 것 고침(285eef7·70568cb; 한 프레임 밝기 변화 최대 비중 프롬프트 카드 58→23%, 연도 숫자 74→28%, punch 77→37%). check_flash 에 한 프레임 밝기 계단 검사 추가(6c58db0: 74개판 질문 카드 f19·f93 을 잡고 고친 렌더는 통과, 실제 편집본 약 3만 프레임에서 새 검출 없음; 밝기 변화 없는 흐림만의 계단·작은 카드 크기 계단은 못 잡음). 설치기 시험: 강제 종료 130 지점·예전 설치본 13개 rc=0(285eef7). 새 효과 3개는 합성 시험 소재·CPU 렌더로만 확인했고 실제 출연자 영상·GPU 렌더·소리·시청 효과는 확인 전. status 기준: 과제 todo 19·in_progress 6·blocked 3·needs_review 24·done 39·dropped 3, 기술 DB 검수 대기 1·분석 완료 151·구현 완료 56·테스트 중 10·검수 완료 19, 오류 0. research/findings/2026-12-30_new_effects8.md
- 2026-12-30 (12-29 밤 작업, 3e96ba1 이후) 화면 효과 63 → 74개: 4차까지 63(4차: loop·rank·pile·toolmap·level), 5차 68(tier·income·lens·click·factcheck), 6차 71(facecam·slide·pick), 7차 74(msg·notify·frame). 모두 합성 시험 소재로만 확인했고 실제 영상·GPU 렌더·소리·시청 효과는 확인 전. 가림(redact)이 slide·quad·lens·scan 의 다시 그린 영상에서 새던 것과 시각 없는 가림을 겹침 검사가 못 잡던 것 고침(5f9a7ef, 배포 전 효과만 해당). 설치기: 효과 파일만 바뀐 새 판 올리기 + 올리다 강제 종료돼도 기록 맞추기(32675a5·6fd438d·76c3e31, 시험 124 지점·예전 설치본 12개 통과). 검수 도구: cutaudit 머리T·ghostqc 머리 손질(e25f436), qcall 원고 자막 없음 표기(ba90c42), judge_head 규칙에 안 쓴 편 1개 점검에서 judge_head 는 T 결함 3곳을 모두 놓치고 judge_in 이 3곳 모두 잡음(docs/QC.md). status 기준: 과제 todo 19·in_progress 6·blocked 3·needs_review 24·done 39·dropped 3, 기술 DB 검수 대기 1·분석 완료 154·구현 완료 53·테스트 중 10·검수 완료 19, 오류 0. research/findings/2026-12-29_new_effects5.md·new_effects6.md·new_effects7.md·qc_head_recall.md
- 2026-12-29 검수 도구 보강(a3eff92) 기술 DB 반영: QC-005 들어옴 머리 검사(M·T), QC-006 시작 쪽 유령(head·dup), QC-007 subqc 3차(split·asr_num·숨은 자막·띠 대조 10% 문턱), QC-008 qcall 심각도. 상태는 모두 '테스트 중' 유지(문턱을 같은 표본에서 정함, 청취 안 함). status 기준: 과제 todo 19·in_progress 6·blocked 3·needs_review 24·done 39·dropped 3, 기술 DB 검수 대기 1·분석 완료 169·구현 완료 38·테스트 중 10·검수 완료 19, 오류 0. research/findings/2026-12-29_subqc_3cha.md, research/findings/2026-12-29_qc_head.md
- 2026-12-16 마무리 정리(status 기준: 과제 todo 19·in_progress 6·blocked 3·needs_review 24·done 39·dropped 3, 기술 DB 오류 0): T0013·T0054·T0056·T0071 done, T0040·T0053 needs_review(사람이 듣기/독립 검수 대기), T0041·T0052·T0064·T0065 in_progress(일부만 끝남). 새 과제 T0090~T0094(이른 효과 허용값 검증·speech_start 놓친 3줄·일반 컷 말끝 잘림 검사·효과 묶음 안 본 조합·쉼 줄이기 듣고 결정). 기술 DB: VJ-18 설명 정정(5프레임 상승), DT-04·05·06·07·08·14·DT-09·VJ-19 에 구현 위치 기록(효과 묶음 검수 통과, 미배포, 시청 효과 미확인).
- 2026-12-05 T0055(blocked, 승인 대기): 원본 v2 Wings.tsx 에 question 이벤트 처리 없음(v1 에는 있음) → v2 인터뷰형 편 전부 질문 카드 미표시 확인. flow t1=TOTAL 버그는 lab-work build_ep7.py 에만 있음. 수정안 A(v1 모양)/B(종이 카드) + diff, 원본 미수정. research/findings/2026-12-05_T0055_wings-question-card-proposal.md
- 2026-12-05 T0051(needs_review): 제이린식 후보 5편 첫 120s — Gemini + 1fps 시트 600프레임 눈 확인 → 새 기술 VJ-14~22(빨간 X 부정·지폐 쏟아짐·서류 배경·3분할·누적 타이포·실물 촬영 증거·이름 카드·단계 바·메모장 목록) 등록. 실물 촬영 증거 4/5편 공통, 성과 1위급 l5tZ 는 그래픽 거의 없음. Gemini 시각 오류 최대 40s. 구현 → T0056. research/findings/2026-12-05_T0051_jaelin-style-5.md
- 2026-12-05 T0050(needs_review): AI윙스 7편 C 버전(복사본) — 종이 질문 카드(VJ-01)·수익 표(VJ-04)·로고 범퍼(VJ-07)·거대 금액 글씨(VJ-11), 시간·소리는 A 그대로. C 3:58.0 -14.1 LUFS/TP -3.4/클리핑 0, compare.html 에 C 추가. 발견: v2 스킬에 질문 카드 컴포넌트 없음(A 질문 카드 0개)·마지막 flow 시각 버그 → T0055. 사용자 시청 판단 대기. research/findings/2026-12-05_T0050_wings-C-jaelin.md
- 2026-12-04 T0048(needs_review): W1 B2 급시작 5건 = 편집점 0건(질문 TTS 안 발화 시작 4, 출연자 원본 게이트 뒤 1, 원본과 같은 레벨 모양). A 는 바닥 레벨이 높아 미검출. 검출기 편집점 대조 → T0054. research/findings/2026-12-04_T0048_B2-onsets.md
- 2026-12-04 T0047(needs_review): AI윙스 mix.py 복사본(lab-work/W1)에 마스터링(engine/loudness.fix, deliver-remotion-14) 연결 → A/B2 TP -3.5/-1.6, -14.2 LUFS, 클리핑 0, 싱크 유지(qc PASS-WITH-ISSUES: 천장 0.65 과다 → T0040). 원본 미수정, 승인용 변경안 research/findings/2026-12-04_T0047_wings-master-proposal.md
- 2026-12-04 T0025(needs_review): subs.py 흰+노란 자막 색별 측정(color·by_color), test_subs 노랑/흰 교대 정답 4/4·±0.2s. oqn 노랑 132구간(점유 9.5%)·FfWQ 363구간(33.1%), 눈 확인 48/48 진행자 자막. 색 합친 마스크가 흰 구간을 쪼개는 회귀 발견·수정. 정지 노란 글씨 오검출 → T0053. research/findings/2026-12-04_T0025_color-subs.md
- 2026-12-04 T0023(in_progress): 운영 채널 최상위 영상 qc 3/4(전부 PASS-WITH-ISSUES): 컷 경계 오디오 하드컷·디지털 무음 게이트 공통, 과일장수 -25.2 LUFS, 롱폼 TP +1.2 클리핑·'재미나이' 오표기. 윙스스쿨 NMdI0vUGIXc 남음. quality-control/<ID>/report.md
- 2026-12-04 T0022(needs_review): 운영 채널 46편 전면 컷 발화도중 비율 이미 0.59~0.95 → CT-001 적용 보류. T1 455~565s A/B(experiments/ct001) qc PASS-WITH-ISSUES: whisper 단어 시작 0.14~0.30s 이름 → 새 컷 무음 안(T0045). vlab VFR 프레임 복제 버그 수정(T0046). research/findings/2026-12-04_T0022_ct001-own-channels.md
- 2026-12-04 T0017 5/5 채널 측정 완료(신사임당·삼프로 추가): compare5 표, 자막유형 대사3/질문1/자막없음1, needs_review
- 2026-12-04 연구소 구축. wingsfarm-e20 기준선 측정 → research/findings/2026-12-04_wingsfarm-e20_baseline.md. 측정 도구 오류 4건 발견·수정.
- 2026-12-04 인터뷰 레퍼런스 2편(김작가TV·EO) 측정·비교 → research/findings/2026-12-04_interview-vs-wingsfarm.md. 기술 CT-001(발화 도중 화면 컷) 분석 완료. cutqc 오검출 규칙 제거.
- 2026-12-04 T0010: 프로젝트 에이전트 14개 인식 확인, qc-inspector 실제 호출 → quality-control/2026-12-04_wingsfarm-e20_qc.md (PASS-WITH-ISSUES). 에이전트 tools 에 PowerShell 이 없어 Windows 에서 셸 불가 → T0014(승인 대기). 이 세션은 python 실행 권한도 없어 tasks.json 을 직접 고침(TASKS.md 재생성 필요).
- 2026-12-04 T0015: 부업 인터뷰 상위편 2/5편(oqnDkP1FEg8·FfWQMdOH5LY) 비교 → research/findings/2026-12-04_side-hustle-top5-compare.md. compare.py 자막 지표 추가. 화자별 자막 색(출연자 흰/진행자 노랑) 발견, subs.py 는 흰색만 → T0025. 나머지 3편 yt-dlp 봇 차단 → T0026 blocked(정책상 6시간 대기 후 재시도, 쿠키 우회 금지).
- 2026-12-04 T0020: 유튜브 차단(YT_BLOCKED 03:14, 6시간 대기) 중이라 측정 못 함 → todo 유지(09:14 이후 재시도). 대신 T0018: engine/question_chapters.py(질문 챕터 자막 TY-002 v0.1) 구현, 김작가 실측 질문 자막 7개 대비 재현율 6/7·정밀도 6/7(±5s), tests/test_question_chapters.py. 같은 영상으로 규칙을 맞춰 과적합 가능 → 다른 채널 재검증 필요.
T0020 03:31 YT_BLOCKED 6시간 대기 중, 측정 못함(blocked). 09:14 이후 재시도
- 2026-12-04 T0021(1차): AI윙스랩 로컬 편집본 2편 진단 → research/findings/2026-12-04_own-channel-diagnosis.md. 외주본 음량 -27.3 LUFS(레퍼런스보다 9~13 LU 작음), P2 편집점 소리 급상승 4.0/분·아이콘 슬라이드 정지 7.7s·문장 안 쉼 11.1/분. analyze/evidence.py 추가. 후속 T0029~T0031. 다른 3채널은 YT 차단으로 미진단.
- 2026-12-04 T0021(2차): AI윙스랩 업로드 대응 로컬본 V17~V19 측정(길이·제목으로 NwIzk·zJP4·Qz_S 확인). 신규 최우선: AI 인터뷰어 질문 카드 정지 9~16s(첫 1~2분) → T0032. 문장 안 쉼 과다는 3편 공통(재사용 시연 클립 1540/1360ms) → T0033. 3채널은 여전히 미진단(YT 차단).
- 2026-12-04 T0030: engine/loudness.py + presets/audio/mixed-loudness-16.json + tests/test_loudness.py. OZ 외주본 -27.3 → -16.5 LUFS, TP -2.0, LRA 10.6→6.6. 단, 압축으로 음성-배경 차이 3.3~5.3dB 감소·초반 효과음 강조 소실 → qc PASS-WITH-ISSUES(quality-control/2026-12-04_T0030_OZ-loudness_qc.md). 다음: 느린 이득(dynaudnorm) 재시험.
- 2026-12-04 T0021(3차): 코딩하는 과일장수 로컬 합본 3편 진단(4-C). 최우선 F-1 hook 첫 8초 정지 슬라이드(1204m·1206m) → T0034, 질문 카드 뒤 1.4s 무음·반복 질문 → T0035. 과일장수 질문 카드(3~5s)는 윙스랩 W-1 참고안. AI윙스스쿨·AI롱폼은 여전히 미측정(YT 차단).
- 2026-12-04 T0021(4차): YT 차단 중 AI롱폼·AI윙스스쿨 상위 2편씩 첫 120s 를 Gemini 로 1차 진단(추정, 4-D). 조회수 1만+ 3편은 첫 2초 결과물/수익 화면·정지 없음 → F-1·W-1 방향 지지(G-1). AI롱폼은 화면녹화 강의라 W-1 적용 보류(L-0, 사용자 확인 필요). Gemini 구간 밖 시각 4/4편 → T0036.
- 2026-12-04 T0036: analyze/gemini_video.py 에 out_of_range(요청 구간 밖 시각 검출·경고·JSON 기록) + tests/test_gemini_range.py. 4차 응답 4/4편에서 검출.
- 2026-12-04 T0021(5차): YT 차단 중 로컬 AI윙스랩 새소재 T1(토스쇼핑 강의형) 측정 → 4-E. 신규 T-1 TP +0.8 dBTP·클리핑 24(STEP 카드 와이프 7:13·8:18, 아웃트로 19:07) → T0037. 문장 안 무음 0.47/분·첫 10초 정지 없음(잘 됨) → W-2 는 인터뷰짬뽕 소재만.
- 2026-12-04 T0037: T1 클리핑 리미터 시험. QC 가 리미터 5ms 지연 발견 → preset 에 atrim 보정 + test_loudness 지연 검사, AAC 오버슈트 불규칙(0.5~3.6dB) → loudness.fix 에 인코딩 후 TP 재시도. v4 TP -2.6·클리핑 0·지연 -1표본, 단 LUFS -0.8 LU → needs_review. T0030 OZ 결과물도 재렌더 필요.
- 2026-12-04 T0021(6차): YT 차단 중 로컬 AI윙스랩 새소재 인터뷰짬뽕 P3~P12 10편 측정 → 4-F. 신규 W-5 얼굴 없는 아이콘 슬라이드 정지 8~15s(10/10편, P8 1:27·P12 1:57) → T0038. W-1 질문 카드는 V 계열 한정, 편집점 급상승 1.1~10.5/분(T0029 상향), 클리핑 0(T-1 은 T1 한정).
- 2026-12-04 T0021(7차): YT 차단 중 P3~P12 정지≥8s 24곳 전부 눈 확인·분류(4-G). 흰 아이콘 슬라이드 9곳, 슬라이드 길이 16.3~30.8s(중앙 21.4). W-5 정정: 아이콘 순차 등장은 이미 구현됨 → 슬라이드 ≤10s·변화 간격 ≤5s 로 수정, T0038 갱신. AI롱폼·윙스스쿨 측정은 09:14 이후.
- 2026-12-04 T0021(8차) 06:30 YT 차단 미해제로 진행 없음(09:14 이후). T0027: engine/caption_join.py — subs.py 측정 시각 + Gemini 질문 문구를 발화 전사 유사도로 짝짓기(Gemini 시각 오류 무시). 김작가 정답 7개 중 6개 정답·오답 0, tests/test_caption_join.py. 같은 영상 기반이라 다른 채널 재검증 필요 → needs_review.
- 2026-12-04 T0021(9차) 06:33 YT 차단 미해제 → blocked(09:14 해제). T0030: 수정 엔진으로 OZ 재렌더 -16.5/TP-3.1, 지연 4.96→-0.05ms 확인(qc-inspector), 그러나 음성-배경 차이 감소 4.1~6.2dB 로 PASS-WITH-ISSUES. dynaudnorm 변형 LRA 개선 없음, 천장 0.65 변형 TP-1.7 — 배경차 측정 남음.
- 2026-12-04 T0030(needs_review): OZ_l65·OZ_dyn QC → 천장 0.65 채택(배경차 감소 3.13~4.95dB, 4안 중 최선), dynaudnorm 버림. 섞인 오디오는 LRA·배경차 report_only 결정 → 사용자 검토 대기. quality-control/2026-12-04_T0030_OZ-l65-dyn_qc.md
- 2026-12-04 T0032 blocked: V17~V19 는 최종 mp4 만 있고 질문 카드/질문 음성 생성 파이프라인 소스가 이 PC에 없음 → 위치 확인 요청.
- 2026-12-04 T0034: 과일장수 hook 정지 슬라이드에 발화 동기 카메라 이동(MC-001, edit/src/Video.tsx Cam + build.py clip cam=). 첫 10초 정지 최장 1204m 8.17→2.17s, 1206m 8.70→2.17s(첫 15초 부분 렌더, qc 확인). 오디오는 기존/새 plan wav 표본 동일 — 납품 mp4 의 렌더 후 마스터링(-14 LUFS/-1.5 dBTP 추정) 단계가 기록 없음 → T0039. 전체 길이 재렌더 미실시.
- 2026-12-04 T0039(done): 과일장수 납품 단계 고정 — edit/scripts/deliver.py(Remotion 렌더→engine/loudness.fix, preset deliver-remotion-14, 출력 out/deliver/). loudness.fix 버그 2건(이득 1회 보정 부족, TP 재시도 시 이득 재보정 없음) 수정. 전체 재렌더 1204m/1206m -14.1/-14.2 LUFS(기존 -14.0/-14.1), TP -3.1/-3.2, 클리핑 0, 첫10초 정지 2.17s. qc PASS-WITH-ISSUES: 1206m 리미터 과다(LRA 8.2→6.5) → T0040. 기존 납품본 교체는 안 함.
- 2026-12-04 T0002(needs_review): research/references/index.md 에 1차 연구 대상 10편(§7 항목·장르 분산·성과 대조) 정리. 다운로드 없음.
- 2026-12-04 T0003(done): vlab 하드 변화에 kind=scene|motion (앞 1초 움직인 프레임 비율 <0.3 = scene). wingsfarm-e20 plan 기준 scene precision 29/29·recall 29/31 (전체 하드 변화 precision 0.45→ scene 만 1.0), test_vlab 에 강제. 오검출 37개는 전부 임베드 화면녹화 안 페이지 변화. 실사는 카메라 컷도 motion → T0041. research/findings/2026-12-04_T0003_scene-vs-inner-change.md
- 2026-12-04 T0005(needs_review): analyze/still_dist.py — 정지구간 분포 9편 비교표. ≥3s 정지 시간비 레퍼런스(인터뷰4) 0.1~2.8% vs e20 82.6%·과일장수 12.9~16.7%, 정지 최장 3.1~7.9s vs e20 13.3s. 설명형 레퍼런스 미측정이라 인터뷰 기준 가설. research/findings/2026-12-04_T0005_still-distribution.md
- 2026-12-04 T0006(done): analyze/captions.py — 색 무관 자막 측정(전 프레임, 등장/퇴장·bbox·글자 높이·색·Windows 내장 OCR). explainer sample 자막有/無 렌더 차이 정답 대비 16/16 구간, 프레임 오차 0, bbox 최대 1px, OCR 문자오류율 0.004 (tests/test_captions.py). cv2.imwrite 한글 경로 조용한 실패 → subs.py crop 도 그동안 비어 있었음, 수정. 실사·박스 자막 검증 → T0042. research/findings/2026-12-04_T0006_caption-measure.md
- 2026-12-04 T0020: 운영 4채널 8편 측정(vlab+subs)·compare 표·시트 육안 확인 → research/findings/2026-12-04_T0020_own-channels-baseline.md (과일장수 상위 -25.2 LUFS, 롱폼연구소 상위 TP +1.2)
- 2026-12-04 T0021(10차, needs_review): YT 해제 후 AI롱폼 xfSY·AI윙스스쿨 0rFb0 다운로드·측정, 6편 지표표(research/scripts/t21h_table.py) → 4-H. 4채널 모두 측정 진단 완료. 신규 S-1 스쿨 편집점 급상승 6.5~9.7/분(T0029 1순위), S-2 문장 안 쉼 13~19.6/분, S-3 소재 재사용(0rFb0↔uQI8W), R-1 롱폼 lyfd5k TP+1.2·클리핑 291, R-2 xfSY -20.4 LUFS. Gemini 26s 끊김 주장은 측정상 틀림. 원본 삭제로 위치 확인 불가 → T0043.
- 2026-12-04 T0007(needs_review): QC-001 실제 발화 벤치(tests/bench_qc001_truncation.py, FfWQ 단어 10곳 하드 컷). 무음 10/10, -55dBFS 잡음 4/10, -40/-30 배경 위 0/10, 자연 40분 오탐 0 → 배경 깔린 영상에서 abrupt_end 0건을 잘림 없음으로 보면 안 됨. 레벨 집중도 후보는 오탐 0.61/분이라 미채택 → T0044. research/findings/2026-12-04_T0007_qc001-real-speech.md
- 2026-12-04 사용자 지시로 코딩하는 과일장수 edit/ 원복(소스 8개 백업 복구, 자율 실행이 만든 파일은 lab-work/T0039_moved_from_project 로 이동). 최종본 윙스_*.mp4 는 안 바뀜.
- 2026-12-04 T0016: 돈터치·현장속으로·머니멘터리 각 1편 측정(전 구간) → research/findings/2026-12-04_side-hustle-named-channels.md, index 갱신. 일터뷰는 다운로드 3편 제한으로 다음 실행(in_progress).
- 2026-12-04 T0016 완료: 일터뷰 iHCmjnJRmIg 측정(하드변화 13.7/분, LUFS -10.8·TP+1.2), 지정 4채널 측정 끝, index·findings 갱신
- 2026-12-04 T0017(1차): 휴먼스토리·지식인사이드·월급쟁이부자들 각 1편 측정·compare·자막 유형 분류(대사형/대사형/질문형) → research/findings/2026-12-04_T0017_big-interview-channels.md, research/scripts/t17_caption_type.py. 신사임당·삼프로는 다운로드 3편 제한으로 다음 실행.
- 2026-12-09 기술 DB 정리: 출고 효과 24개 중 22개를 knowledge/techniques 에 신규 등록 + VJ-14·VJ-21 갱신(검수 완료 = 코드+check_flash/test_plan_effects+독립 QC PASS, 구현 완료 5 = 독립 검수 없음), 후보 21개를 '분석 완료'로 등록(구현 없음), knowledge/rules.md 효과 규칙 8개(QC 근거, 8번은 가설). lab.py status 기술 DB: 검수 대기 1·분석 완료 30·테스트 중 3·검수 완료 19·구현 완료 5, 형식 오류 0. 규칙 자동 검사 과제 T0071 등록.
