/*
 * Lens.tsx — 원형 돋보기(lens, DT-30): 화면 녹화의 작은 버튼·문구 한 곳에 흰 테두리 원이 생기고 원 안만 확대된다. 나머지 화면은 그대로
 * 근거: nEmYQ84JrUc 110초(Claude 화면 녹화, 위쪽 '무료 플랜·업그레이드' 근처에 원 ≈ 지름 325(반지름 ≈160) at (1130,160), 흰 테두리 + 바깥 회색 그림자, 안은 커서까지 크게. grid 칸 6배 ±12px).
 *       frame_diff(30fps): 106.80~107.10초 10프레임 면적 ≤0.040(= 원 넓이 0.039) — 앞 프레임 차 누적을 진행률로 보면 cubic-out 0.34초(RMSE 0.009, 스프링 감쇠30·강성280 0.005),
 *       112.43~112.77초 11프레임 퇴장 = sine-io 0.38초(RMSE 0.007). 코드는 들어올 때 cubic-out 0.36초^0.8·나갈 때 sine-io 0.39초^0.7 — 원이 0.7배에서 커지며
 *       바뀌는 넓이가 진행률과 비례하지 않아, 렌더를 같은 잣대로 재서 레퍼런스에 맞춘 값(렌더 vs 레퍼런스 RMSE 0.043·0.020). 받아쓰기: 등장 = "무료"(107.62) 0.82초 앞, 퇴장 = "설정"(112.54) 즈음(짝은 추정).
 *       정리: D:/video-lab-work/night1229/fx5/new_effects5.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_evs·_clips 를 붙인다:
 *  lens {type:'lens', t0, t1 (1~8초), x, y (확대할 곳 가운데, 원본 영상 px — 카메라 확대·이동을 따라감), r? (화면 반지름 px 80~240, 기본 160), zoom? (배율 1.4~3, 기본 2)}
 * 검사(렌더를 멈춤): x·y, 1~8초, r·zoom 범위, 원(카메라 반영, t0·가운데·t1)이 화면 밖·자막 줄(질문 바 포함)에 걸침, 같은 시간 화면을 덮는 효과·scan·다른 lens.
 * 출력: React 요소(1920x1080). 원 안은 인물(녹화) 영상을 zoom 배로 다시 그린다(그 위 효과·자막은 확대 안 됨).
 * 쓰는 때: 실습 강의에서 "여기 왼쪽 위 버튼 누르세요"처럼 작은 UI 한 곳을 말할 때 1~3초. t0 = 그 곳을 말하기 0.3~0.8초 앞.
 * 안 쓰는 때: 넓은 영역(→ 구역 확대 zone_zoom), 글을 읽혀야 하는 긴 문단(→ capture lift), 개인정보가 있는 곳(가림이 있으면 원 안에도 커진 회색 상자가 보인다 — 다른 곳을 고른다).
 * 사용 예: {"type":"lens","t0":106.8,"t1":112.5,"x":1080,"y":70,"r":160,"zoom":2}
 * 시험: node tests/test_lens.mjs
 */
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clash, MainLayer} from './Inset';
import {SCAN_BUSY} from './Scan';
import {Cam, camAt, Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_lens.mjs 가 이 블록만 잘라 Inset.tsx·Scan.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const LENS = {R: 160, ZOOM: 2, R_RANGE: [80, 240], Z_RANGE: [1.4, 3], IN: 0.36, OUT: 0.39, GAMMA: 0.8, GAMMA_OUT: 0.7, EDGE: 10, RIM: 7,
  BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>};
export const lensCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`lens 효과: ${m}`); };
  if (![e.x, e.y].every((v) => typeof v === 'number' && isFinite(v))) no('x·y(확대할 곳 가운데, 원본 px)가 있어야 합니다');
  if (!(e.t1 - e.t0 >= 1 && e.t1 - e.t0 <= 8)) no('1~8초만');
  const r = e.r ?? LENS.R, z = e.zoom ?? LENS.ZOOM;
  if (!(r >= LENS.R_RANGE[0] && r <= LENS.R_RANGE[1])) no(`r 은 ${LENS.R_RANGE.join('~')}px`);
  if (!(z >= LENS.Z_RANGE[0] && z <= LENS.Z_RANGE[1])) no(`zoom 은 ${LENS.Z_RANGE.join('~')}배`);
  clash(e, [...SCAN_BUSY, 'lens', 'tier', 'rank', 'toolmap'], 'lens');
  return {r, z};
};
// 화면 원(카메라 적용). 화면 밖·자막 줄에 걸리면 err
export const lensCircle = (e: any, c: {s: number; x: number; y: number}, r: number) => {
  const X = (e.x - c.x) * c.s + 960, Y = (e.y - c.y) * c.s + 540;
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (LENS.BOTTOM[e._style] ?? LENS.BOTTOM.intro) - lift;
  let err = '';
  if (X - r < LENS.EDGE || Y - r < LENS.EDGE || X + r > 1920 - LENS.EDGE) err = `원(가운데 ${Math.round(X)},${Math.round(Y)} 반지름 ${r})이 화면 밖으로 나갑니다(카메라 확대 반영). r 을 줄이거나 x·y 를 안쪽으로`;
  else if (Y + r > bottom) err = `원 아래(${Math.round(Y + r)})가 자막 줄(${bottom})에 걸립니다. r 을 줄이세요`;
  return {X, Y, err};
};
const cubicOut = (u: number) => 1 - (1 - u) ** 3;
const sineIO = (u: number) => 0.5 - 0.5 * Math.cos(Math.PI * u);
// 진행률: 들어올 때 cubic-out IN 초(^GAMMA), 나갈 때 sine-io OUT 초 (레퍼런스 맞추기 + 렌더 보정)
export const lensP = (t: number, e: any) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  // 들어올 때 cubic-out^0.8: 원이 작게 시작해(0.7배) 처음 몇 프레임 바뀌는 넓이가 적음 → 렌더를 레퍼런스 누적 변화에 맞춘 값(fx5 compare)
  // 나갈 때 sine-io^0.7: 같은 까닭으로 렌더가 앞서 가던 것(1차 RMSE 0.082)을 맞춘 값
  return Math.min(cubicOut(lin((t - e.t0) / LENS.IN)) ** LENS.GAMMA, sineIO(lin((e.t1 - t) / LENS.OUT)) ** LENS.GAMMA_OUT);
};
// ── 순수 함수 끝 ──

export const Lens: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const {r, z} = lensCheck(e);
  const {t} = useInOut(e.t0, e.t1);
  for (const k of [e.t0, (e.t0 + e.t1) / 2, e.t1]) { const q = lensCircle(e, camAt(cams, k), r); if (q.err) throw new Error(`lens 효과: ${k}초 ${q.err}`); }
  const c = camAt(cams, t), L = lensCircle(e, c, r);
  const p = lensP(t, e);
  if (p <= 0) return null;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: L.X - r, top: L.Y - r, width: 2 * r, height: 2 * r, opacity: Math.min(1, p * 1.5), transform: `scale(${0.7 + 0.3 * p})`}}>
        <div style={{position: 'absolute', inset: 0, borderRadius: '50%', overflow: 'hidden', background: '#fff', boxShadow: '0 0 0 1px rgba(0,0,0,.08), 0 12px 40px rgba(0,0,0,.38)'}}>
          {/* 원 안: 화면(카메라 적용된 영상)을 원 가운데(= 확대할 곳) 기준 z 배 */}
          <MainLayer clips={e._clips} evs={e._evs} tf={`translate(${r - L.X * z}px, ${r - L.Y * z}px) scale(${z}) translate(${960 - c.x * c.s}px, ${540 - c.y * c.s}px) scale(${c.s})`} />
        </div>
        <div style={{position: 'absolute', inset: 0, borderRadius: '50%', boxShadow: `inset 0 0 0 ${LENS.RIM}px #fff, inset 0 0 18px rgba(0,0,0,.25)`}} />
      </div>
    </AbsoluteFill>
  );
};
