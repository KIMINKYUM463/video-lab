/*
 * Pick.tsx — 후보 번호 배지(pick, DT-108): 화면 속 후보(썸네일·상품·숙소 사진)마다 빨간 원형 번호를 달아 "몇 번이 눈에 들어오나요?"를 묻는다
 * 근거: VIPG9sRSpBA 115초 칸(숙소 사진 6장 위 빨간 고리 + 빨간 숫자 ①~⑥, 바탕 없음, 지름 ≈104(±12)/1920, 각 사진 왼쪽 아래 / 오른쪽 아래 진행자 얼굴 원). grid 칸 6배 + 100px 눈금(fx6/ref/pick_big23.jpg).
 *       frame_diff: 배지가 있는 화면은 113.58초 한 프레임(면적 0.548, 컷)에 다 같이 나오고, 진행자가 "1번(113.46) 2번(114.00) … 6번(115.44)"을 세는 동안
 *       0.3 문턱 넘는 변화가 없다 = 번호를 셀 때마다 붙는 게 아니라 처음부터 다 붙어 있음(곡선 없음). 다음 화면 115.92초 컷.
 *       정리: D:/video-lab-work/night1229/fx6/new_effects6.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_evs 를 붙인다:
 *  pick {type:'pick', t0, t1 (1~20초), pts: [{x, y, t?}] (배지 가운데, 원본 영상 px — 카메라를 따라감. 2~9개, 번호는 순서대로 1부터)}
 *        t 가 없으면 t0 에 다 같이(레퍼런스), t 가 있으면 그 시각(번호를 말한 시각)에 한 프레임에 나온다. t1 에 한 프레임에 사라짐.
 * 검사(렌더를 멈춤): 1~20초, pts 2~9개·x·y, t 가 t0~t1-0.3 밖, 배지끼리 겹침, 배지가 화면 밖·자막 줄(질문 바 포함)·얼굴 원(body, facecam 반영)에 걸림(t0·가운데·t1 카메라),
 *   같은 시간 화면을 덮는 효과·다른 pick.
 * 출력: React 요소(1920x1080).
 * 쓰는 때: 강의·부업 실습에서 후보 여러 개(썸네일 시안·상품·숙소)를 띄우고 시청자에게 고르게 할 때, "1번, 2번…"으로 가리켜 말할 때 2~6초.
 * 안 쓰는 때: 후보가 1개(→ lens·callout), 누르는 순서(→ click), 순위를 매길 때(→ rank), 후보가 화면에 없을 때.
 * 사용 예: {"type":"pick","t0":113.5,"t1":115.9,"pts":[{"x":300,"y":420},{"x":760,"y":420},{"x":300,"y":800},{"x":760,"y":800}]}
 * 시험: node tests/test_pick.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {faceAt} from './Face';
import {clash} from './Inset';
import {Cam, camAt, Ev} from './Wings';

// ── 순수 함수 (tests/test_pick.mjs 가 이 블록만 잘라 Inset.tsx·Face.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const PICK = {D: 104, NUM: 64, RING: 7, MAX: 9, EDGE: 8, BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>};
export const PICK_BUSY = ['pick', 'quad', 'define', 'canvas', 'blurfill', 'promptcard', 'split', 'titlecard', 'bumper', 'chapter', 'rank', 'toolmap', 'tier', 'punch', 'yearroll', 'slide'];
export const pickCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`pick 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 1 && e.t1 - e.t0 <= 20)) no('1~20초만');
  const pts: any[] = e.pts ?? [];
  if (pts.length < 2 || pts.length > PICK.MAX) no(`pts(후보 자리)는 2~${PICK.MAX}개`);
  pts.forEach((q, i) => {
    if (![q.x, q.y].every((v) => typeof v === 'number' && isFinite(v))) no(`${i + 1}번 x·y(원본 px)가 있어야 합니다`);
    if (q.t !== undefined && !(q.t >= e.t0 && q.t <= e.t1 - 0.3)) no(`${i + 1}번 t 는 t0~t1-0.3 안`);
    pts.slice(0, i).forEach((r, j) => { if (Math.hypot(q.x - r.x, q.y - r.y) < PICK.D) no(`${j + 1}번과 ${i + 1}번 배지가 겹칩니다(${PICK.D}px 넘게 띄우세요)`); });
  });
  clash(e, PICK_BUSY, 'pick');
  return pts;
};
// 카메라 c 에서 배지 화면 자리와 걸리는 곳(err). at = 그 시각(얼굴 원 자리용)
export const pickSpot = (e: any, q: any, c: {s: number; x: number; y: number}, at: number) => {
  const X = (q.x - c.x) * c.s + 960, Y = (q.y - c.y) * c.s + 540, r = PICK.D / 2;
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (PICK.BOTTOM[e._style] ?? PICK.BOTTOM.intro) - lift;
  const f = faceAt(at, e._evs);
  let err = '';
  if (X - r < PICK.EDGE || Y - r < PICK.EDGE || X + r > 1920 - PICK.EDGE) err = `배지(${Math.round(X)},${Math.round(Y)})가 화면 밖입니다(카메라 확대 반영)`;
  else if (Y + r > bottom) err = `배지 아래(${Math.round(Y + r)})가 자막 줄(${bottom})에 걸립니다`;
  else if (e._style === 'body' && Math.hypot(X - f.cx, Y - f.cy) < f.S / 2 + r) err = `배지(${Math.round(X)},${Math.round(Y)})가 얼굴 원에 걸립니다`;
  return {X, Y, err};
};
// t 초에 보이는 배지 번호들(한 프레임에 나오고 사라짐)
export const pickOn = (t: number, e: any) => (t >= e.t0 && t < e.t1 ? e.pts.map((q: any, i: number) => (t >= (q.t ?? e.t0) ? i : -1)).filter((i: number) => i >= 0) : []);
// ── 순수 함수 끝 ──

// 레퍼런스처럼 바탕 없는 빨간 고리 + 숫자. 어떤 화면 위에서도 읽히게 흰 테두리·번짐을 얇게 더함
const RED = '#E8352B';
export const Pick: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const pts = pickCheck(e);
  const t = useCurrentFrame() / useVideoConfig().fps;
  pts.forEach((q, i) => {
    for (const k of [q.t ?? e.t0, (e.t0 + e.t1) / 2, e.t1 - 0.01]) { const s = pickSpot(e, q, camAt(cams, k), k); if (s.err) throw new Error(`pick 효과: ${i + 1}번 ${k.toFixed(2)}초 ${s.err}`); }
  });
  const c = camAt(cams, t), D = PICK.D;
  return (
    <AbsoluteFill style={{fontFamily: 'Pretendard'}}>
      {pickOn(t, e).map((i: number) => {
        const s = pickSpot(e, pts[i], c, t);
        return (
          <div key={i} style={{position: 'absolute', left: s.X - D / 2, top: s.Y - D / 2, width: D, height: D, borderRadius: '50%', boxSizing: 'border-box',
            border: `${PICK.RING}px solid ${RED}`, boxShadow: '0 0 0 2px rgba(255,255,255,.9), inset 0 0 0 2px rgba(255,255,255,.9), 0 4px 14px rgba(0,0,0,.35)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', color: RED, fontWeight: 900, fontSize: PICK.NUM, lineHeight: 1, paddingBottom: 4,
            textShadow: '0 0 3px #fff, 0 0 3px #fff, 0 0 6px #fff'}}>{i + 1}</div>
        );
      })}
    </AbsoluteFill>
  );
};
