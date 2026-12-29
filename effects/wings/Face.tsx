/*
 * Face.tsx — 몸통(body, 화면 녹화 강의) 얼굴 원 자리 바꾸기(facecam): 왼쪽 아래로 옮기기(left, DT-76) · 화면을 어둡게 깔고 가운데 크게(big, DT-121)
 * 근거: _viuw1xaVN0 25·30초 칸(얼굴 원 오른쪽 아래, 지름 ≈420/1920) → 35·38초(왼쪽 아래). 24.19초 컷 시트: 원은 컷 첫 프레임부터 제자리(자라거나 미끄러지지 않음).
 *       Rq4ot7EOL08 45~65초 칸(어두운 앱 화면 위 가운데 큰 인물) → 70초부터 오른쪽 아래 작은 인물. 바뀌는 순간 65.38초 한 프레임(60fps 파일, frame_diff 면적 0.266, 앞뒤 0.03 밑).
 *       두 레퍼런스 모두 움직임 곡선이 없다 = 컷에서 한 프레임에 바뀜 → 여기서도 한 프레임에 바꾸고, t0·t1 은 컷(클립 경계·카메라 즉시 전환·xfade·구간 처음/끝)에만 둔다.
 *       정리: D:/video-lab-work/night1229/fx6/new_effects6.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_evs·_cuts(컷 시각들) 를 붙인다:
 *  facecam {type:'facecam', t0, t1 (1초 이상), mode:'left'|'big'}
 *        left = 얼굴 원(356)을 왼쪽 아래(가운데 182,890)로. 질문 바는 그동안 얼굴 원 오른쪽에서 시작한다(Wings QBar).
 *        big  = 화면 녹화를 50% 어둡게 + 얼굴 원 지름 620 을 가운데 위(960,470)에. 실습 전 설명 구간용.
 * 검사(렌더를 멈춤): body 가 아님, mode, 1초 미만, t0·t1 이 컷이 아님(1프레임 오차), 다른 facecam 과 겹침,
 *   big: 같은 시간 화면 녹화를 가리키는 효과(callout·lens·click·pick·marker·box·ring·scan·capture·keys·pip) / left: 같은 시간 왼쪽에 둔 효과(side:'left')·income.
 * 출력: 없음(검사만). 그리기는 Wings.tsx FaceLayer 가 faceAt 으로 한다.
 * 쓰는 때: left = 녹화 속 읽어야 할 글·버튼이 오른쪽 아래에 있는 구간. big = 실습 전 "왜 이걸 하나" 설명(화면을 볼 필요 없음), 실습이 시작되는 컷에서 끝.
 * 안 쓰는 때: 컷이 아닌 곳(얼굴이 뛰어 보인다), 인터뷰(intro·hook — 얼굴 원이 없음), 화면을 읽어야 하는 구간에 big.
 * 사용 예: {"type":"facecam","t0":30.2,"t1":41.0,"mode":"left"}  {"type":"facecam","t0":0,"t1":18.4,"mode":"big"}
 * 시험: node tests/test_face.mjs
 */
import React from 'react';
import {clash} from './Inset';
import {Ev} from './Wings';

// ── 순수 함수 (tests/test_face.mjs 가 이 블록만 잘라 Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// right = Wings FaceLayer 원래 자리(S 356, 가운데 1738,890). left 는 좌우 대칭
export const FACE = {right: {S: 356, cx: 1738, cy: 890, dim: 0}, left: {S: 356, cx: 182, cy: 890, dim: 0}, big: {S: 620, cx: 960, cy: 470, dim: 0.5}} as Record<string, {S: number; cx: number; cy: number; dim: number}>;
export const FACE_BIG_BUSY = ['callout', 'lens', 'click', 'pick', 'marker', 'box', 'ring', 'scan', 'capture', 'capchip', 'keys', 'pip'];
export const faceCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`facecam 효과: ${m}`); };
  if (e._style !== 'body') no('얼굴 원이 있는 body(화면 녹화) 구간에서만 씁니다');
  if (e.mode !== 'left' && e.mode !== 'big') no("mode 는 'left' 또는 'big'");
  if (!(e.t1 - e.t0 >= 1)) no('1초 이상');
  const onCut = (v: number) => (e._cuts ?? []).some((c: number) => Math.abs(c - v) <= 1 / 30 + 1e-6);
  for (const v of [e.t0, e.t1]) if (!onCut(v)) no(`${v}초는 컷이 아닙니다. 얼굴 원은 컷(클립 경계·카메라 즉시 전환·xfade·구간 처음/끝)에서만 자리를 바꿉니다`);
  clash(e, ['facecam'], 'facecam');
  if (e.mode === 'big') clash(e, FACE_BIG_BUSY, 'facecam big');
  const o = (e._evs ?? []).find((x: any) => (x.side === 'left' || x.type === 'income') && x.type !== 'facecam' && Math.min(x.t1, e.t1) - Math.max(x.t0, e.t0) > 0.05);
  if (e.mode === 'left' && o) no(`같은 시간 ${o.type}(${o.t0}~${o.t1}) 이 왼쪽에 있습니다. 시간을 나누세요`);
};
// t 초의 얼굴 원 자리 (facecam 효과 목록에서). 한 프레임에 바뀐다
export const faceAt = (t: number, evs: any[]) => {
  const e = (evs ?? []).find((x: any) => x.type === 'facecam' && t >= x.t0 && t < x.t1);
  return {mode: e ? e.mode : 'right', ...FACE[e ? e.mode : 'right']};
};
// ── 순수 함수 끝 ──

// 그리기는 Wings FaceLayer. 여기서는 렌더 때 검사만 한다
export const FaceCam: React.FC<{e: Ev}> = ({e}) => {
  faceCheck(e);
  return null;
};
