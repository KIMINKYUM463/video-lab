> 이 문서는: 매일 분석에서 긴 영상이 analyze/vlab.py 측정 중 메모리 부족으로 건너뛰어지던 원인과, 결과를 바꾸지 않고 메모리를 줄인 수정의 실측 기록이다 (eng-1223, 2026-12-23 야간).

## 문제 (logs/daily.jsonl, 확인한 것)
| 시각 | 영상 | 길이 | 오류 | 원인 코드 |
|---|---|---|---|---|
| 12-18 22:20 | 4PvOQJsgFCg | 115분 | `Unable to allocate 2.06 GiB (1, 691218, 400) float64` (fft) | words → faster-whisper FeatureExtractor 가 영상 전체 STFT 를 한 번에 만듦 (400 = n_fft, 691218 프레임 × 160 = 115분) |
| 12-19 05:24 | E_nxEL6Mod4 | 51분 | `934 MiB (1, 304580, 201) complex128` | 같은 곳 (201 = 400/2+1 주파수 칸) |
| 12-19 05:57 | La7sir6uVjw | 81분 | `1.45 GiB (1, 486448, 400) float64` | 같은 곳 |
| 12-19 06:05 | 2vnr5g4DFqU | 18분 | `lf.model.generate ... MemoryError: bad allocation` | ctranslate2 디코딩 중 할당 실패. 18분이면 vlab 자체 사용량은 크지 않다 → 같은 시각 다른 프로세스(subs.py 동시 실행 등)와 합친 시스템 메모리 부족으로 **추정**. 재현 못 함 |
| 12-19 15:13 | C6xlOsQFyOQ | 44분 | `subprocess _readerthread buffer.append(fh.read()) MemoryError` (PC 재시작) | clipped_samples 가 48kHz 스테레오 float32 전체(약 1.0GB)를 capture_output 으로 받아 합치면서 2배. 같은 시각 PC 가상 메모리 고갈 재시작 → vlab 이 마지막 한 방이었을 수는 있으나 유일 원인인지는 **미확인** |

51분짜리가 934MB 할당에서 죽은 것은 vlab 혼자의 한계가 아니라 그 순간 시스템 전체 여유가 없었다는 뜻이다(추정). 그래서 "한 프로세스가 영상 길이에 비례해 GB 단위를 잡는 곳"을 모두 없애는 것을 목표로 했다.
실패 영상 5편의 원본은 D:/video-lab-work/refs 에 남아 있지 않다(daily 가 측정 뒤 mp4 를 지움, info.json 만 남음). 그래서 남아 있는 가장 긴 원본 If_U_zmXWYo(70.7분)와, 그것을 두 번 이어 붙인 141.3분 파일(스트림 복사, 재인코딩 없음)로 쟀다. 141분 > 실패한 최장 115분.

## 고친 것 (analyze/vlab.py)
1. `iter_audio`: ffmpeg 출력 f32 를 16MB 씩 읽는 생성기. `read_audio` 는 그대로 둠(pause_trim·bench 가 씀).
2. `Windows`: 조각으로 들어오는 표본을 원래 `sliding_window_view(x, size)[::step]` 과 같은 창으로 자름 (경계 창은 다음 조각에서).
3. `audio()`: rms(10ms) 와 spectral flux 를 조각마다 계산 → 전체 파형을 메모리에 두지 않음. `clipped_samples()` 도 조각마다 셈.
4. `ChunkedMel`: faster-whisper FeatureExtractor 를 감싸 2만 프레임(200초)씩 STFT·mel 을 계산하고, 마지막에 전체 최대값 기준 하한(max-8)을 적용. 패딩(끝 0 160개 + 양쪽 reflect 200)은 인덱스로 만들어 전체 복사본을 만들지 않음. 200초 이하는 원본 그대로 호출.
   words() 에서 `m.feature_extractor = ChunkedMel(m.feature_extractor)` 한 줄로 끼움 (faster-whisper 1.2.1 transcribe 가 `self.feature_extractor(audio, chunk_length=...)` 로 부름).

## 결과가 같은지 (확인한 것)
| 비교 | 표본 | 결과 |
|---|---|---|
| audio.json 전체 (silences·abrupt·onsets·LUFS·clipped) 원래 vs 수정 | raw_e1204m 11.8분, If_U_zmXWYo 70.7분 | **완전히 같음** (JSON == 비교. 70분: onset 691, 무음 730, 급변 431, 클리핑 12) |
| log-mel 원래 FeatureExtractor vs ChunkedMel | vDZ0ryuiYfg 32분, If_U_zmXWYo 70.7분 | **다른 값 0개** / 1,541만·3,392만 칸 |
| 받아쓰기 temperature=0 (무작위 없음), large-v3 GPU, 원래 → 수정 → 원래 | vDZ0ryuiYfg 600~1200초 | 1196 단어, 시작·끝 시각·글자 **세 번 모두 같음** |
| 기본 설정 words 전체 (원래 vs 수정) | vDZ0ryuiYfg 32분 | 3814 vs 3847 단어. 앞 340 구간 같고 747초부터 갈라짐. 입력 mel 은 0칸 다름이 확인됐으므로 faster-whisper 의 온도 폴백(temperature>0 샘플링, 시드 없음) 때문으로 **추정**. 수정과 무관 |
| 합성 신호 단위 테스트 | tests/test_vlab_memory.py | Windows 6가지 조각 크기, audio() 조각 3가지 → JSON 동일, ChunkedMel 블록 3가지 + 패딩 0/160 + 홀수 길이 |

합성 신호에서는 mel 이 1e-7(float32 1ulp) 다른 칸이 있었다: mel 행렬곱(BLAS sgemm)이 행렬 폭에 따라 더하는 순서가 달라서다. 실제 영상 2편에서는 0칸. 테스트는 1e-6 이하를 허용한다.

## 메모리 실측 (psutil peak_pagefile = 커밋, 단위 MB. tracemalloc = numpy 할당 최대)
| 단계 | 영상 | 원래 커밋 / tracemalloc | 수정 커밋 / tracemalloc |
|---|---|---|---|
| audio | 11.8분 | 1113 / 737 | 646 / 271 |
| audio | 70.7분 | **4667 / 4283** | **648 / 273** |
| audio | 141.3분 | (안 돌림: 약 9GB 예상, 6GB 규칙) | **651 / 277** |
| log-mel | 32분 | 2413 / 2012 | 856 / 426 |
| log-mel | 70.7분 | **4823 / 4417** | **1071 / 641** |
| log-mel | 141.3분 | (안 돌림: 약 9.6GB 예상) | **1502 / 1070** |
| frames | 141.3분 | (코드 안 바꿈) | 421 |
| words 전체(GPU, 모델 포함) | 32분 | 7143 (작업집합 3258) | 7113 (작업집합 3257) |
| words 전체 | 141.3분 | (안 돌림: mel 만 약 9.6GB 예상) | **6750** (작업집합 3657), 19406 단어, 마지막 구간 끝 8478.7초 = 끝까지 받아씀 |
| subs.py (참고, 안 고침) | 141.3분 | 740 (작업집합 368), 길이 비례 문제 없음 | — |

- audio·frames 는 이제 영상 길이와 상관없이 0.4~0.7GB 로 평평하다.
- log-mel 141분의 1.5GB 중 약 1GB 는 16kHz 파형(542MB)을 capture_output 으로 받을 때의 일시적 2배다. 3시간 넘는 영상이 오면 이 부분을 iter_audio 로 바꾸면 된다.
- words 커밋 약 7.1GB(32분)·6.75GB(141분) 는 브리프의 6GB 기준을 넘지만 원래 코드도 32분에서 같다 → 대부분 CUDA DLL·large-v3 모델 적재분이고 영상 길이에 비례하지 않는다(작업집합은 3.3GB). 원래 코드는 여기에 mel 이 길이에 비례해 더해져(115분 ≈ 7.9GB) 죽었다.

## 한계
- 실패한 영상 자체로는 못 돌렸다(원본 삭제됨). 141분 합성 이어붙이기는 같은 내용 두 번이라 음성 내용 다양성은 대표하지 않는다. 메모리는 길이에 비례하는 부분을 보는 것이라 충분하다고 본다.
- 2vnr5g4DFqU(18분) ctranslate2 bad_alloc 은 재현·원인 확인 못 함. words 커밋 7GB 가 vlab 과 동시 실행되는 subs.py, 다른 작업과 겹치면 32GB PC 의 커밋 한도에 닿을 수 있다(추정).
- 측정 시 다른 직원 작업이 동시에 돌아 시간(sec)은 비교에 쓰지 않는다.

## 다음
- daily.py 가 vlab 과 subs.py 를 동시에 돌린다. 커밋 합계가 문제면 순차 실행 또는 words 를 따로(automation 은 메인 세션 담당).
- words 의 받아쓰기가 실행마다 달라지는 것(온도 폴백)은 측정 재현성 문제다. 필요하면 `ctranslate2.set_random_seed` 고정을 검토.

재현: D:/video-lab-work/night1223/eng-1223/ 의 mem_run.py(단계별 최대 메모리), asr_same.py(받아쓰기 동일성), logs/*.jsonl.

## 반영
- 2026-12-23 02:47 analyze/vlab.py 교체(05:00 매일 분석 전), tests/test_vlab_memory.py 추가. 교체 직전 lab 원본이 복사본 원본과 같은지 diff 로 확인.
- 교체 뒤 lab 에서 통과: tests/test_vlab.py (합성 + wingsfarm-e20 recall 0.968, scene P 1.000 R 0.935), tests/test_vlab_memory.py, tests/test_vlab_sheets.py, tests/test_pause_trim.py. CLI `vlab.py audio raw_e1204m.mp4` 결과가 교체 전과 같음(onset 407, 무음 40, clipped 81).
- 기술 DB(knowledge/techniques)는 이 과제의 파일이 아니라 고치지 않았다. 넣을 내용: AN 계열 vlab 항목 implementation = "analyze/vlab.py:iter_audio, Windows, ChunkedMel (조각 계산)", tests = "tests/test_vlab_memory.py".
