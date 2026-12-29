/*
 * Scan.tsx — 심사·검수 과정을 돋보기가 화면을 훑는 것으로 보여 주고, 승인을 말하는 순간 초록 테두리 + 승인 칩(scan, DT-155)
 * 근거: ZnOIxdtojSQ 80·85초(블로그 목업 카드 위를 돋보기가 지나감 + 오른쪽 위 회색 '검수중' 칩 → 초록 테두리·초록 '✓ 승인' 칩. 화면 확인)
 *       frame_diff(60fps, 30fps 원본을 두 번씩): 78.80~83.60초 면적 ≈0.008~0.011 변화가 이어짐 = 돋보기 이동 4.8초(끝 0.15초에 변화량 0.76→0.27 로 느려지며 멈춤),
 *       83.63·83.68초 두 프레임 면적 0.020 = 승인 전환(돋보기 사라짐 + 테두리·칩), 이어 83.70~83.87초 변화량 0.62→0.27 로 잦아듦 = 0.2초 자리 잡기.
 *       받아쓰기: "네이버가"78.68 "검수를"79.14 … "승인이"84.14 → 돋보기는 "네이버가" 0.12초 뒤 시작, 승인 화면은 "승인이" 0.51초 앞.
 *       정리: research/findings/2026-12-29_new_effects3.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_words·_evs·_clips 를 붙인다:
 *  scan {type:'scan', t0, t1 (2~10초), x, y, w, h (훑을 상자, 원본 영상 px — 카메라 확대·이동을 따라감), ta (승인 화면 시각 = label 을 말하기 0~0.5초 앞, 레퍼런스 0.51초 앞),
 *        label ("승인", 말한 말), wait? ("검수 중", ta 전 회색 칩. 말한 말), lens? (돋보기 반지름 px, 기본 80), zoom? (돋보기 배율, 기본 1.8)}
 *        t0+0.25 ~ ta-0.25 동안 돋보기가 상자 안을 가로로 세 번 훑으며(양 끝 느리게) 그 아래 화면을 zoom 배로 보여 준다(인물 영상을 다시 그림).
 *        ta 에 돋보기가 0.15초에 사라지고 초록 테두리가 0.2초에 한 바퀴 그려지며 상자 오른쪽 위 안쪽 칩이 초록 '✓ label' 로 바뀐다.
 * 검사(렌더를 멈춤): x·y·w·h, label 이 ta ±3초 안 말이 아님, wait 가 t0-3~ta+3초 안 말이 아님, 2~10초, ta 가 t0+1.2 ~ t1-0.6 밖,
 *   카메라를 적용한 상자가 화면 밖·200x120 보다 작음, 칩 글이 22px 로도 상자 폭 절반에 안 들어감, 같은 시간 화면을 덮는 효과(quad·define·canvas 등).
 * 출력: React 요소(1920x1080). 설정: 위 필드뿐, 색은 이 파일 상수.
 * 쓰는 때: 강의·인터뷰에서 "심사(검수)를 거쳐서 → 승인이 났다"를 말할 때(애드센스·스마트스토어·블로그 광고·앱 심사). 화면 녹화·캡처 위 한 번, 3~6초.
 * 안 쓰는 때: 승인 결과를 말하지 않은 화면(지어낸 승인), 인물만 나오는 구간(훑을 화면이 없다), 개인정보가 보이는 화면(돋보기가 키운다 → redact 를 먼저. 단 돋보기 안은 가림 아래 영상을 다시 그리므로 가린 곳 위로 지나가지 않게 상자를 잡는다).
 * 사용 예: {"type":"scan","t0":80,"t1":86.5,"x":560,"y":260,"w":800,"h":460,"ta":84.9,"label":"승인","wait":"검수 중"}
 * 시험: node tests/test_scan.mjs (아래 순수 함수 블록 + Width.tsx + Inset.tsx 순수 함수), 정지 화면: D:/video-lab-work/night1229/fx3/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import {clash, MainLayer} from './Inset';
import {saidNear, textW} from './Width';
import {Cam, camAt, Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_scan.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const SCAN = {LENS: 80, ZOOM: 1.8, BORDER: 0.2, LENS_IN: 0.2, LENS_OUT: 0.15, MIN: [200, 120], CHIP: [30, 22], CHIP_PAD: 70, EDGE: 10};
export const SCAN_BUSY = ['scan', 'quad', 'define', 'punch', 'yearroll', 'canvas', 'blurfill', 'promptcard', 'pricetag', 'split', 'titlecard', 'bumper', 'chapter'];
export const chipSize = (text: string, w: number) => {
  for (let z = SCAN.CHIP[0]; z >= SCAN.CHIP[1]; z--) if (textW(text, z) + SCAN.CHIP_PAD <= w / 2) return z;
  return 0;
};
export const scanCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`scan 효과: ${m}`); };
  if (![e.x, e.y, e.w, e.h].every((v) => typeof v === 'number' && isFinite(v)) || !(e.w > 0 && e.h > 0)) no('x·y·w·h(훑을 상자, 원본 px)가 있어야 합니다');
  if (!String(e.label ?? '').trim()) no('label(승인을 말한 말, 예 "승인")이 있어야 합니다');
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 10)) no('2~10초만');
  if (!(e.ta >= e.t0 + 1.2 && e.ta <= e.t1 - 0.6)) no(`ta(승인 시각 ${e.ta})는 t0+1.2 ~ t1-0.6 (돋보기가 훑을 시간 1초, 승인 뒤 보일 시간 0.6초)`);
  if (!saidNear(e.label, e.ta, e.ta, e._words)) no(`"${e.label}" 은 ta(${e.ta}초) ±3초 안에 말한 말이 아닙니다(props.words 필요). 승인을 말한 시각에 맞추세요`);
  if (e.wait && !saidNear(e.wait, e.t0, e.ta, e._words)) no(`wait "${e.wait}" 는 ${e.t0}~${e.ta}초 ±3초 안에 말한 말이 아닙니다. 말하지 않았으면 wait 를 빼세요`);
  clash(e, SCAN_BUSY, 'scan');
};
// 돋보기 진행률: t0+0.25 ~ ta-0.25 를 0~1, 양 끝 느리게(코사인)
export const scanU = (t: number, e: any) => {
  const a = e.t0 + 0.25, b = e.ta - 0.25, u = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return 0.5 - 0.5 * Math.cos(Math.PI * u);
};
// 돋보기 가운데(원본 px): 가로 15%~85% 를 세 번(왼→오→왼→오), 세로는 25%→75% 로 천천히 내려감
export const lensAt = (u: number, e: any) => ({x: e.x + e.w * (0.15 + 0.7 * (0.5 - 0.5 * Math.cos(3 * Math.PI * u))), y: e.y + e.h * (0.25 + 0.5 * u)});
export const scanAt = (t: number, e: any) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  const lens = t < e.ta ? lin((t - e.t0) / SCAN.LENS_IN) : lin(1 - (t - e.ta) / SCAN.LENS_OUT);
  return {lens, border: lin((t - e.ta) / SCAN.BORDER), chip: t < e.ta ? (e.wait ? 'wait' : 'none') : 'ok'};
};
// 화면 상자(카메라 적용). 화면 밖·너무 작으면 err (부르는 쪽이 렌더를 멈춘다)
export const scanRect = (e: any, c: {s: number; x: number; y: number}) => {
  const x = (e.x - c.x) * c.s + 960, y = (e.y - c.y) * c.s + 540, w = e.w * c.s, h = e.h * c.s;
  let err = '';
  if (x < SCAN.EDGE || y < SCAN.EDGE || x + w > 1920 - SCAN.EDGE || y + h > 1080 - SCAN.EDGE) err = `상자(${Math.round(x)},${Math.round(y)} ${Math.round(w)}x${Math.round(h)})가 화면 밖으로 나갑니다(카메라 확대 반영). 상자를 줄이거나 확대를 줄이세요`;
  else if (w < SCAN.MIN[0] || h < SCAN.MIN[1]) err = `상자가 너무 작습니다(화면에서 ${SCAN.MIN[0]}x${SCAN.MIN[1]} 이상)`;
  return {x, y, w, h, err};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', GREEN = '#16C47F', GRAY = '#8b9098';

export const Scan: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  scanCheck(e);
  const {t, pout} = useInOut(e.t0, e.t1, 0.2, 0.2);
  const c = camAt(cams, t);
  for (const k of [e.t0, e.ta, e.t1]) { const r = scanRect(e, camAt(cams, k)); if (r.err) throw new Error(`scan 효과: ${k}초 ${r.err}`); }
  const R = scanRect(e, c);
  const S = scanAt(t, e);
  const chipText = S.chip === 'ok' ? e.label : e.wait;
  const cz = chipSize(String(chipText ?? e.label), R.w);
  if (!cz) throw new Error(`scan 효과: 칩 글 "${chipText}" 이 ${SCAN.CHIP[1]}px 로도 상자 폭 절반에 안 들어갑니다`);
  const r = e.lens ?? SCAN.LENS, m = e.zoom ?? SCAN.ZOOM, bw = Math.round(r * 0.11);
  const P = lensAt(scanU(t, e), e), L = {X: (P.x - c.x) * c.s + 960, Y: (P.y - c.y) * c.s + 540};
  const per = 2 * (R.w + R.h);
  const pop = S.chip === 'ok' ? interpolate(t, [e.ta, e.ta + 0.12, e.ta + 0.25], [0.6, 1.12, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1;
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: pout}}>
      {/* 승인 테두리: 왼쪽 위에서 시계 방향으로 0.2초에 한 바퀴 + 옅은 초록 빛 */}
      {S.border > 0 ? <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>
        <rect x={R.x} y={R.y} width={R.w} height={R.h} rx={14} fill={`rgba(22,196,127,${0.07 * S.border})`} stroke={GREEN} strokeWidth={6}
          strokeDasharray={per} strokeDashoffset={per * (1 - S.border)} style={{filter: `drop-shadow(0 0 ${10 * S.border}px rgba(22,196,127,.8))`}} />
      </svg> : null}
      {S.chip !== 'none' ? (
        <div style={{position: 'absolute', right: 1920 - (R.x + R.w) + 16, top: R.y + 16, transform: `scale(${pop})`, transformOrigin: '100% 0',
          display: 'flex', alignItems: 'center', gap: 8, padding: `6px ${cz * 0.6}px 8px`, borderRadius: 40, fontWeight: 800, fontSize: cz, whiteSpace: 'nowrap',
          background: S.chip === 'ok' ? GREEN : 'rgba(240,241,243,.96)', color: S.chip === 'ok' ? '#fff' : GRAY, boxShadow: '0 6px 18px rgba(0,0,0,.18)'}}>
          {S.chip === 'ok' ? <span style={{fontWeight: 900}}>✓</span> : <span style={{width: cz * 0.45, height: cz * 0.45, borderRadius: '50%', background: GRAY, display: 'inline-block'}} />}
          {chipText}
        </div>
      ) : null}
      {S.lens > 0 ? (
        <div style={{position: 'absolute', left: L.X - r, top: L.Y - r, width: 2 * r, height: 2 * r, opacity: S.lens}}>
          {/* 손잡이: 오른쪽 아래 45° */}
          <div style={{position: 'absolute', left: r + r * 0.72, top: r + r * 0.72, width: r * 0.95, height: r * 0.24, borderRadius: r, background: '#2b2f36',
            transform: 'rotate(45deg)', transformOrigin: '0 50%', boxShadow: '0 4px 10px rgba(0,0,0,.3)'}} />
          <div style={{position: 'absolute', inset: 0, borderRadius: '50%', overflow: 'hidden', background: '#fff', border: `${bw}px solid #2b2f36`,
            boxSizing: 'border-box', boxShadow: '0 8px 22px rgba(0,0,0,.35)'}}>
            {/* 돋보기 안: 화면(카메라 적용된 인물 영상)을 렌즈 가운데 기준 m 배. 안쪽 상자는 테두리(bw)만큼 안에서 시작 */}
            <MainLayer clips={e._clips} tf={`translate(${r - bw - L.X * m}px, ${r - bw - L.Y * m}px) scale(${m}) translate(${960 - c.x * c.s}px, ${540 - c.y * c.s}px) scale(${c.s})`} />
            <div style={{position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle at 32% 28%, rgba(255,255,255,.35) 0%, rgba(255,255,255,0) 45%)'}} />
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
