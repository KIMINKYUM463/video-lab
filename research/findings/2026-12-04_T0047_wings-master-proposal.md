# T0047 — AI윙스 프로그램 마스터링 단계 추가: 사용자 승인용 변경안 (2026-12-04)

대상 프로그램(원본, **수정 안 함**): `~/Downloads/윙스인터뷰_스킬v2/ai-wings-interview-edit/project/tools/mix.py`
시험한 복사본: `lab-work/W1/ai-wings-interview-edit/project/tools/mix.py`
적용 범위: AI윙스랩·AI롱폼연구소 (같은 편집 방식).

## 왜
mix.py 마지막 단계 `loudnorm(linear)` + AAC 256k 는 True Peak 를 보장하지 못한다 (W1 실측 TP -1.3 / +1.6 / -1.4, 목표 ≤ -1.5).
linear loudnorm 은 피크를 못 낮추면 그대로 두고, AAC 인코딩이 피크를 더 올린다. 업로드 후 유튜브 재인코딩에서 찌그러짐 위험.

## 바꾸는 것 (제안 = 아래 2곳만)
1. 16비트 저장 전 섞인 소리의 피크를 0.97 로 낮춤 (기존 `PEAKSAFE=1` 옵션을 항상 켬). 크기는 다음 단계가 다시 맞추므로 손해 없음.
2. `loudnorm` 2패스 + AAC 인코딩 → `lab/engine/loudness.fix` + `presets/audio/deliver-remotion-14.json`
   (이득 + 리미터 limit 0.65, 리미터 지연 5ms 보정, AAC 192k/48k, **인코딩 후 TP 재측정·재시도**, 목표 밖이면 종료).

```diff
-    # 라우드니스 2패스 → -14 LUFS / TP -1.5
-    r = subprocess.run([... "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json" ...])
-    js = json.loads(...)
-    af = (f"loudnorm=...:linear=true")
+    lab = pathlib.Path(os.environ.get("LAB", pathlib.Path.home() / "Desktop/shorts-templates/lab"))
+    sys.path.insert(0, str(lab / "engine"))
+    import loudness
     audio = ROOT / "work/mix_final.m4a"
-    subprocess.run(["ffmpeg", ..., "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "256k", str(audio)], check=True)
+    r = loudness.fix(tmp, audio, json.loads((lab / "presets/audio/deliver-remotion-14.json").read_text(encoding="utf-8")))
+    print("마스터링", json.dumps(r, ensure_ascii=False))
+    if not r["ok"]:
+        sys.exit("마스터링 목표 밖 → 납품 금지")
```
복사본에만 있는 시험용 변경(`SRC 서론 경로`, `FADE_MS`, `RENDER_DIR`)은 **제안에 포함하지 않는다**.
전체 diff: `git diff --no-index <원본 mix.py> <복사본 mix.py>`.

## 결과 (최종 mp4 실측, qc-inspector 독립 측정 — quality-control/2026-12-04_T0047_wings-master_qc.md)
| | A 기존 | A 새 | B2 기존 | B2 새 |
|---|---|---|---|---|
| LUFS | -14.3 | -14.2 | -14.2 | -14.2 |
| True Peak dBTP | -1.3 | **-3.5** | -1.4 | **-1.6** |
| 클리핑(≥0.999) | 0 | 0 | 0 | 0 |
| LRA LU | 4.3 | 3.6 | 4.1 | 3.5 |
| 길이 영상/소리 | 238.000/238.000 | 238.000/238.000 | 235.200/235.200 | 235.200/235.200 |
| 싱크(기존 대비) | — | -0.02ms | — | -0.02ms |

완료 조건(2편 TP ≤ -1.5, 클리핑 0) 충족. 영상 스트림은 copy 라 화질 변화 없음.

## 알려진 문제 (승인 전 판단 필요)
- **리미터 천장이 필요보다 약 2dB 낮음** (limit 0.65 ≈ -3.7 dBFS): 말소리 100ms 블록 16% 가 2~3dB 눌림, LRA 0.6~0.7 LU 감소. 최대 3.07dB, 3dB 초과 0.04~0.22% → 펌핑 가능성 낮음(파형 판단, 청취 안 함). 과일장수 T0040 과 같은 원인 → 천장 조정은 T0040 에서 함께.
- B2 0.311s 에 리미터를 빠져나간 날카로운 피크 하나(-1.65 dBFS) → 여유 0.1dB. 원인 미확인(가설: 리미터 attack 5ms 보다 빠른 효과음 앞부분). 천장을 올리면 이 점이 -1.5 를 넘을 수 있으니 재측정 필수.
- 기존 vs 새 비교에 BGM 곡 차이가 섞였을 수 있음(기존 렌더의 BGMROT 기록 없음). TP·LUFS 판정에는 영향 없음.
- 다른 PC: lab 이 `~/Desktop/shorts-templates/lab` 이 아니면 `LAB` 환경변수 필요.

## 승인 시 할 일
원본 mix.py 에 위 2곳 반영 → 다음 편 1개로 실제 렌더·측정. 승인 전에는 원본을 건드리지 않는다.
