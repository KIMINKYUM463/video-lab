// 338편 분석에서 고른 효과 (DT-05·06·07·08). 근거: lab/research/findings/2026-12-16_effects_dt.md
// DT-14(챕터 제목)·DT-04(안내 띠)는 Wings.tsx 의 title·badge 옵션이다
import React from 'react';
import {Easing, interpolate} from 'remotion';
import {fitText, krwText, em} from './fit';
import {Cam, camAt, Ev, outline, paperBg, toScreen, useInOut} from './Wings';

const F = 'Pretendard', INK = '#1d2433', GREEN = '#1FA463', RED = '#FF3B30', YEL = '#FFD400';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

// DT-07: 예전 숫자에 빨간 줄(ts, 0.3초) → 화살표 → 바뀐 숫자(tn). 자리는 처음부터 정해져 있어 앞 카드가 밀리지 않는다
export const NumSwap: React.FC<{e: Ev}> = ({e}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const ts = e.ts ?? e.t0 + 0.8, tn = e.tn ?? ts + 0.45;
  const s = ez(t, ts, 0.3), a = ez(t, tn - 0.15, 0.25), n = ez(t, tn, 0.35);
  const W = 560, size = Math.min(fitText(e.from, 112, W - 100), fitText(e.to, 124, W - 100));
  return (
    <div style={{position: 'absolute', [e.side === 'left' ? 'left' : 'right']: 70, top: e.top ?? 170, width: W, opacity: p, fontFamily: F, textAlign: 'center',
      transform: `translateY(${(1 - p) * 24}px)`} as React.CSSProperties}>
      <div style={{...paperBg, display: 'inline-block', borderRadius: 12, padding: '18px 36px 24px', boxShadow: '0 22px 50px rgba(0,0,0,.45)'}}>
        {e.label ? <div style={{fontWeight: 700, fontSize: fitText(e.label, 34, W - 80), color: '#7a6f5e', whiteSpace: 'nowrap', marginBottom: 4}}>{e.label}</div> : null}
        <div style={{position: 'relative', display: 'inline-block', fontWeight: 900, fontSize: size, lineHeight: 1.15, letterSpacing: -2, whiteSpace: 'nowrap',
          color: INK}}>
          <span style={{opacity: 1 - 0.5 * s}}>{e.from}</span>
          {/* 기울기는 글자 가운데 기준, 굵기는 글자 크기에 비례: 긴 금액에서 줄이 글자 위로 뜨거나 글자를 다 덮지 않게 */}
          <div style={{position: 'absolute', left: -14, right: -14, top: '53%', height: size * 0.1, marginTop: size * -0.05, transform: `rotate(${-4 * size / 112}deg)`}}>
            <div style={{width: `${s * 100}%`, height: '100%', borderRadius: 6, background: RED}} />
          </div>
        </div>
      </div>
      <svg width={70} height={64} viewBox="0 0 70 64" style={{display: 'block', margin: '12px auto', opacity: a, transform: `translateY(${(1 - a) * -18}px)`}}>
        <path d="M25 4h20v28h19L35 60 6 32h19z" fill={YEL} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
      </svg>
      <div style={{display: 'inline-block', background: GREEN, color: '#fff', borderRadius: 14, padding: '12px 40px 18px', fontWeight: 900, fontSize: size * 1.1,
        lineHeight: 1.15, letterSpacing: -2, whiteSpace: 'nowrap', boxShadow: '0 22px 50px rgba(0,0,0,.45)', opacity: n, transform: `scale(${0.8 + 0.2 * n})`}}>{e.to}</div>
    </div>
  );
};

// DT-08: 화면 속 외화 금액(x,y,w,h = 원본 px, 카메라를 따라감) 옆에 원화 환산 상자
const KH = 138, BOTTOM = 820; // BOTTOM: 자막(후킹 자막 위 끝 약 y 860)과 안 겹치는 줄
export const Krw: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const k = krwText(e);
  const W = Math.max(em(k.main) * 60, em(k.sub) * 30) + 60;
  const at = (s: number) => { const c = camAt(cams, s), a = toScreen(c, e.x, e.y), b = toScreen(c, e.x + e.w, e.y + e.h); return {a, b}; };
  // 놓을 쪽은 효과 내내 하나로 고정(확대 도중 자리가 바뀌면 튄다): 오른쪽 → 아래 → 위 순으로 늘 들어가는 곳. 옆 숫자를 덮으면 side 로 지정
  const all = [e.t0, e.t1, ...cams.filter((c) => c.t > e.t0 && c.t < e.t1).flatMap((c) => [c.t, Math.min(e.t1, c.t + c.d)])].map(at);
  const side = e.side ?? (all.every(({b}) => b.X + 24 + W <= 1880) ? 'right' : all.every(({b}) => b.Y + 20 + KH <= BOTTOM) ? 'below' : 'above');
  const {a, b} = at(t);
  const X = side === 'right' ? b.X + 24 : (a.X + b.X - W) / 2;
  const Y = side === 'right' ? (a.Y + b.Y - KH) / 2 : side === 'below' ? b.Y + 20 : a.Y - 20 - KH;
  return (
    <div style={{position: 'absolute', left: Math.min(1880 - W, Math.max(40, X)), top: Math.min(BOTTOM - KH, Math.max(110, Y)), width: W, height: KH, boxSizing: 'border-box',
      display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', background: '#fff', borderRadius: 16, border: `5px solid ${GREEN}`,
      boxShadow: '0 16px 40px rgba(0,0,0,.4)', fontFamily: F, whiteSpace: 'nowrap', opacity: p, transform: `scale(${0.85 + 0.15 * p})`,
      transformOrigin: side === 'right' ? 'left center' : side === 'below' ? 'center top' : 'center bottom'}}>
      <div style={{fontWeight: 900, fontSize: 60, color: INK, letterSpacing: -1.5, lineHeight: 1.15}}>{k.main}</div>
      <div style={{fontWeight: 600, fontSize: 30, color: '#5d5446'}}>{k.sub}</div>
    </div>
  );
};

// DT-05: chapter 카드에 번호(n)가 있을 때의 안쪽. 배경 쓸기·퇴장은 Wings 의 Chapter 가 한다
export const ChapterNo: React.FC<{e: Ev}> = ({e}) => {
  const no = String(e.n).padStart(2, '0');
  const stroke = (px: number, color: string, size: number): React.CSSProperties => ({position: 'absolute', right: 130, fontWeight: 900, fontSize: size, lineHeight: 1,
    color: 'transparent', WebkitTextStroke: `${px}px ${color}`, whiteSpace: 'nowrap'});
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {e.en ? <div style={{...stroke(3, 'rgba(255,255,255,.22)', fitText(e.en, 190, 1600)), top: 90}}>{e.en}</div> : null}
      <div style={{...stroke(8, YEL, 480), top: 330, letterSpacing: -6}}>{no}</div>
      <div style={{position: 'absolute', left: 150, width: 960, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        {e.part ? <div style={{fontWeight: 800, fontSize: fitText(e.part, 44, 960), color: YEL, marginBottom: 14, whiteSpace: 'nowrap'}}>{e.part}</div> : null}
        <div style={{fontWeight: 900, fontSize: fitText(e.title, 112, 960, 2), color: '#fff', letterSpacing: -3, lineHeight: 1.2, wordBreak: 'keep-all', textWrap: 'balance'} as React.CSSProperties}>{e.title}</div>
      </div>
    </div>
  );
};

// DT-06: 후킹 끝 두 줄 소개. 말 자막 위 구석에 첫 줄 → 0.25초 뒤 둘째 줄(크게)
export const HookLine: React.FC<{e: Ev}> = ({e}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.35, 0.25);
  const left = e.side === 'left', W = 1180;
  return (
    <div style={{position: 'absolute', [left ? 'left' : 'right']: 90, bottom: e.bottom ?? 260, width: W, textAlign: left ? 'left' : 'right', fontFamily: F, fontWeight: 900,
      color: '#fff', whiteSpace: 'nowrap', letterSpacing: -2, lineHeight: 1.25, opacity: p} as React.CSSProperties}>
      {(e.lines as string[]).map((s, i) => {
        const q = ez(t, e.t0 + i * 0.25, 0.4), k = e.key ? s.indexOf(e.key) : -1;
        return (
          <div key={i} style={{fontSize: fitText(s, i ? 96 : 64, W), opacity: q, transform: `translateY(${(1 - q) * 28}px)`, textShadow: outline(i ? 6 : 5) + ',0 10px 28px rgba(0,0,0,.6)'}}>
            {k < 0 ? s : <>{s.slice(0, k)}<span style={{color: YEL}}>{e.key}</span>{s.slice(k + e.key.length)}</>}
          </div>
        );
      })}
    </div>
  );
};
