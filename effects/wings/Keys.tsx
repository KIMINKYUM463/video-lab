/*
 * Keys.tsx — 단축키 키캡 + 방향 화살표 + 동작명 라벨 (keys, DT-144)
 * 근거: research/daily/2026-12-25.md vCqthPhu3Uc 75~115초 (엑셀 자동채우기: 회색 입체 "Ctrl" 키캡 · 아래 주황 화살표 · 자주색 "자동채우기" 라벨)
 * 정리: research/findings/2026-12-29_new_effects.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초):
 *  keys {type:'keys', t0, t1, keys:["Ctrl","V"] (1~4개, 키마다 8자 이하), dir?:'up'|'down'|'left'|'right', label?:"붙여넣기" (12자 안팎),
 *        tp?: 키를 누르는 시각(기본 t0+0.35), x?, y? (원본 녹화 px: 묶음 왼쪽 위. 카메라 확대를 따라감), side?:'right'|'left' (x 없을 때 위쪽 모서리)}
 * 출력: React 요소(1920x1080). 키캡 → (화살표) → (라벨) 가로 한 줄. 키는 0.08초 간격으로 튀어나오고 tp 에 한 번 눌린다.
 * 검사(렌더를 멈춤): keys 개수·글자 수, dir 값, 묶음이 화면 안에 0.6배로도 안 들어감(keysLayout.fits=false), t1-t0 < 1초.
 * 쓰는 때: 화면 녹화 실습에서 강사가 누르는 키 조합·끄는 방향을 말할 때. 같은 조작이 다시 나오면 같은 틀로 다시.
 * 안 쓰는 때: 인물만 나오는 구간(키를 누르는 화면이 없음), 같은 자리 callout·typed 와 같은 시간, 한 화면 2개 이상.
 * 사용 예: {"type":"keys","t0":75.2,"t1":79,"keys":["Ctrl"],"dir":"down","label":"자동채우기","x":1180,"y":420}
 * 시험: node tests/test_keys.mjs (아래 순수 함수 블록), 정지 화면: D:/video-lab-work/night1229/fx/run_stills.sh
 */
import React from 'react';
import {Easing, interpolate, spring} from 'remotion';
import {em} from './fit';
import {Cam, camAt, Ev, outline, toScreen, useInOut} from './Wings';

// ── 순수 함수 (tests/test_keys.mjs 가 이 블록만 잘라 fit.ts 와 합쳐 실행한다: React·JSX 금지) ──
// 크기(px, 배율 1): 레퍼런스 1280 녹화를 1920 으로 환산 — 키캡 높이 ≈120·글자 ≈80, 라벨 상자 높이 ≈125·글자 ≈60, 화살표 ≈290 (±12px, 썸네일 측정)
export const KEY = {H: 112, FS: 64, MINW: 112, PADX: 34, PLUS: 54, GAP: 26, ARROW: 150, LH: 104, LFS: 54, LPADX: 40, MIN_SCALE: 0.6};
export const KEY_DIRS = ['up', 'down', 'left', 'right'];
export const keysCheck = (e: any) => {
  const bad = (m: string) => { throw new Error(`keys 효과: ${m}`); };
  const keys: string[] = e.keys ?? [];
  if (keys.length < 1 || keys.length > 4) bad('keys 는 1~4개 (예: ["Ctrl","V"])');
  for (const k of keys) if (!String(k ?? '').trim() || [...String(k)].length > 8) bad(`키 "${k}" 는 1~8자여야 합니다 (예: "Ctrl", "Enter", "⌘")`);
  if (e.dir !== undefined && !KEY_DIRS.includes(e.dir)) bad('dir 은 up·down·left·right 중 하나');
  if (e.label !== undefined && !String(e.label).trim()) bad('label 이 비었습니다 (안 쓰면 빼세요)');
  if (!(e.t1 - e.t0 >= 1)) bad('1초 이상 보여야 합니다 (t1 - t0 ≥ 1)');
  if (e.tp !== undefined && !(e.tp >= e.t0 && e.tp < e.t1)) bad('tp(누르는 시각)는 t0~t1 안');
};
// 묶음 폭(배율 1)과 화면 폭 maxW 에 맞춘 배율. 0.6배 밑이면 fits=false → 렌더를 멈춘다
export const keysLayout = (e: any, maxW: number) => {
  const keyW = (e.keys as string[]).map((k) => Math.max(KEY.MINW, em(k) * KEY.FS * 0.86 + KEY.PADX * 2));
  const keysW = keyW.reduce((a, b) => a + b, 0) + (keyW.length - 1) * KEY.PLUS;
  const horiz = e.dir === 'left' || e.dir === 'right';
  const arrowW = e.dir ? (horiz ? KEY.ARROW : 46) : 0;
  const labelW = e.label ? em(e.label) * KEY.LFS + KEY.LPADX * 2 : 0;
  const W = keysW + (e.dir ? KEY.GAP + arrowW : 0) + (e.label ? KEY.GAP + labelW : 0);
  const H = Math.max(KEY.H, e.dir && !horiz ? KEY.ARROW + 20 : 0, e.label ? KEY.LH : 0);
  const scale = Math.min(1, maxW / W);
  return {keyW, arrowW, labelW, W, H, scale, fits: scale >= KEY.MIN_SCALE};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', ORG = '#E8731A', PLUM = '#8E1F5C';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

// 화살표: 몸통이 dir 쪽으로 그려진 뒤 머리가 붙는다
const Arrow: React.FC<{dir: string; k: number; w: number; h: number}> = ({dir, k, w, h}) => {
  const rot = {right: 0, down: 90, left: 180, up: -90}[dir] ?? 0, L = dir === 'left' || dir === 'right' ? w : h;
  return (
    <div style={{width: w, height: h, position: 'relative', flex: '0 0 auto'}}>
      <svg width={L} height={46} viewBox={`0 0 ${L} 46`} style={{position: 'absolute', left: (w - L) / 2, top: (h - 46) / 2, overflow: 'visible', transform: `rotate(${rot}deg)`}}>
        {/* k=0 이면 그리지 않는다: 둥근 끝 때문에 시작 전 프레임에 점 하나가 보였다(1차 정지 화면 keys f8) */}
        {k > 0.01 ? <line x1={4} y1={23} x2={4 + (L - 30) * k} y2={23} stroke={ORG} strokeWidth={12} strokeLinecap="round" /> : null}
        <path d={`M ${L - 40} 4 L ${L - 4} 23 L ${L - 40} 42 Z`} fill={ORG} opacity={k >= 0.98 ? 1 : 0} />
      </svg>
    </div>
  );
};

export const Keys: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  keysCheck(e);
  const {t, p} = useInOut(e.t0, e.t1, 0.2, 0.25);
  const right = e.side !== 'left', anchored = Number.isFinite(e.x) && Number.isFinite(e.y);
  const pos = anchored ? toScreen(camAt(cams, t), e.x, e.y) : {X: right ? 1920 - 90 : 90, Y: e.top ?? 170};
  // 앵커가 있으면 그 자리에서 오른쪽 화면 끝(40px 여유)까지, 없으면 로고·성과 고지를 피한 위쪽 1100px
  const maxW = anchored ? 1880 - pos.X : 1100;
  const L = keysLayout(e, Math.max(1, maxW));
  if (!L.fits) throw new Error(`keys 효과: 키·라벨이 길어 ${Math.round(maxW)}px 안에 안 들어갑니다. 라벨을 줄이거나 x 를 왼쪽으로 옮기세요`);
  const tp = e.tp ?? e.t0 + 0.35;
  const press = t >= tp && t < tp + 0.16 ? Math.sin(((t - tp) / 0.16) * Math.PI) : 0; // 0→1→0, 한 번 눌림
  const tArrow = e.t0 + 0.08 * e.keys.length + 0.15, tLabel = tArrow + (e.dir ? 0.25 : 0);
  const horiz = e.dir === 'left' || e.dir === 'right';
  return (
    <div style={{position: 'absolute', left: anchored || !right ? pos.X : pos.X - L.W * L.scale, top: pos.Y, opacity: p, fontFamily: F,
      transform: `scale(${L.scale})`, transformOrigin: 'left top', display: 'flex', alignItems: 'center', gap: KEY.GAP, height: L.H}}>
      <div style={{display: 'flex', alignItems: 'center'}}>
        {(e.keys as string[]).map((k, i) => {
          const q = spring({frame: Math.max(0, (t - e.t0 - 0.08 * i) * 30), fps: 30, config: {damping: 12, stiffness: 260}});
          return (
            <React.Fragment key={i}>
              {/* + 는 흰 녹화 화면에서도 보이게 검은 테두리 (1차: 그림자만이라 흰 배경에서 안 보임) */}
              {i ? <div style={{width: KEY.PLUS, textAlign: 'center', fontWeight: 900, fontSize: 56, color: '#fff', textShadow: outline(4, '#1b1c20'), opacity: Math.min(1, q)}}>+</div> : null}
              {/* 입체 키캡: 윗면 그라데이션 + 아래 두께(그림자 8px). 눌리면 6px 내려가고 두께가 2px 로 */}
              <div style={{width: L.keyW[i], height: KEY.H, boxSizing: 'border-box', borderRadius: 16, display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: 'linear-gradient(#f4f4f6, #c9cacf)', border: '2px solid #8d8f96', color: '#1b1c20', fontWeight: 800, fontSize: KEY.FS, letterSpacing: -1,
                boxShadow: `0 ${8 - 6 * press}px 0 #6d6f76, 0 ${14 - 6 * press}px 26px rgba(0,0,0,.45)`, whiteSpace: 'nowrap',
                transform: `translateY(${6 * press}px) scale(${0.5 + 0.5 * Math.min(1, q)})`, opacity: Math.min(1, q * 1.4)}}>{k}</div>
            </React.Fragment>
          );
        })}
      </div>
      {e.dir ? <Arrow dir={e.dir} k={ez(t, tArrow, 0.3)} w={horiz ? L.arrowW : 46} h={horiz ? 46 : KEY.ARROW} /> : null}
      {e.label ? (
        <div style={{height: KEY.LH, padding: `0 ${KEY.LPADX}px`, display: 'flex', alignItems: 'center', background: PLUM, borderRadius: 8, color: '#fff',
          fontWeight: 800, fontSize: KEY.LFS, letterSpacing: -1, whiteSpace: 'nowrap', boxShadow: '0 14px 30px rgba(0,0,0,.4)',
          opacity: ez(t, tLabel, 0.25), transform: `translateX(${(1 - ez(t, tLabel, 0.3)) * -24}px)`}}>{e.label}</div>
      ) : null}
    </div>
  );
};
