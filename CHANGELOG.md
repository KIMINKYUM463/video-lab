# CHANGELOG

## 0.4.0 — 2026-12-08
- 화면 효과 5개 추가(docs/EFFECTS.md): 체크리스트(VJ-08), 카드 쌓기(VJ-05), 종이 이름 카드, 단계 바(VJ-21), 진행자 자막 색(subs 의 `"who":"host"`).
- scripts/install_effects.py: v0.3.0 효과가 깔린 프로그램도 같은 명령으로 올라감(Wings.tsx.bak 로 되돌린 뒤 새 패치). 실패하면 실행 전 상태로 복구.
- 확인: 새 v2 사본·v0.3.0 사본에 설치 → 연구 PC 렌더본과 같은 파일, v1 은 안전하게 거부. 7편 서론에 5개 효과 렌더(../lab-work/W1/workD) + 독립 검수. 시청 효과는 미검증.

## 0.3.0 — 2026-12-05
- 화면 효과 4개(거대 글씨·로고 범퍼·종이 질문 카드·수익 표)와 설치 명령: docs/EFFECTS.md. 실제 렌더 확인, 시청 효과는 미검증.
- v2 프로그램에서 질문 카드가 안 나오던 문제 수정 포함.

## 0.2.1 — 2026-12-04
- 수정: scripts/update.ps1 등 .ps1 이 Windows PowerShell 5.1 에서 한글 때문에 실행 안 되던 문제(UTF-8 BOM 추가). 새 PC 설치를 처음부터 다시 시험해서 발견.

## 0.2.0 — 2026-12-04 (첫 안정 버전)
범위를 좁힌 안정 버전: **완성 영상 검수 + 음량·피크 보정**만 안정으로 본다. 나머지 연구 코드는 들어 있지만 연구용.
- scripts/check_video.py: 완성 영상 한 편 → <이름>_검수.md (말끝 잘림 후보, 소리 급시작, 긴 무음, 8초 넘는 정지 화면, 클리핑, 피크, 검은 화면, 시각·근거·고치는 법) + 필요 시 <이름>_mastered.mp4. 원본 불변.
- 근거: engine/loudness.py 독립 검수 4회(T0030·T0037·T0039, quality-control/), tests/test_loudness.py · test_vlab.py(합성 + 실제 영상 벤치 recall 0.968) · test_subs.py · test_runner.py 통과.
- 실제 영상 확인: wingsfarm-e20 → 정지 13.3s/11.3s 2곳·급시작 2곳 검출, -16.2 → -14.1 LUFS, TP -3.3 dBTP, 클리핑 0.
- 다른 PC 사용법: docs/OTHER_PC.md (편집 Claude 용 지시문 포함).
- 한계: 배경음 위 말끝 잘림은 잘 못 잡음(T0007). 다른 PC 설치는 아직 실제로 시험하지 않음.

## 0.1.0-dev — 2026-12-04 (연구 브랜치, 안정 버전 아님)
- 연구소 기반: CLAUDE.md, 마스터 지침, 전문 에이전트 14개, 과제 DB, 기술 DB(+검증기), 자율 루프, 업데이트 스크립트.
- analyze/vlab.py: probe·frames·audio·words·cutqc. 합성 테스트 + wingsfarm-e20 장면 경계 벤치마크(30/31).
- 안정 태그 없음: 기술 DB에 "검수 완료" 기술이 아직 없다 (AN-001 검수 대기, QC-001 테스트 중).
