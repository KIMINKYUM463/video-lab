/*
 * Bars.tsx — 진입장벽 막대 비교 (bars, DT-154)
 * 근거: research/daily/2026-12-27.md ZnOIxdtojSQ 105~110초 (회색 높은 막대 2개 "유튜브·구글 애드센스" 옆에 초록 낮은 막대 하나, 화면 확인. 솟는 움직임·방사 강조는 Gemini 설명)
 * 정리: research/findings/2026-12-29_new_effects.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style 을 붙인다(등록 방법 참고):
 *  bars {type:'bars', t0, t1, items:[{label, h (0.05~1, 상대 높이), t, hi?, note?}] (2~4개, hi 는 1개까지), title?, side?:'left'|'right', top?:170, w?:680}
 *       label = 말한 이름(부업·플랫폼), note = 막대 위 작은 글(말한 조건·기간만, 예 "승인 6개월~1년"), t = 그 대상을 말한 시각.
 *       h 는 정량값이 아니라 말한 크기 차이("훨씬 낮다")를 보이는 상대 높이다. 숫자 눈금·퍼센트는 그리지 않는다.
 * 출력: React 요소(1920x1080, 카메라 안 따라감). 어두운 패널 안 막대가 t 에 아래에서 솟고, hi 막대는 초록 + 방사 강조선.
 * 검사(렌더를 멈춤): items 수·h 범위·t 범위, hi 2개 이상, 이름·메모가 칸 폭에 최소 글자로도 안 들어감.
 * 쓰는 때: "다른 건 문턱이 높은데 이건 낮다"처럼 진입 조건(시간·자본·기술)의 높낮이를 말로 비교할 때.
 * 안 쓰는 때: 실제 수치를 말했을 때(→ table·scorebar·numswap), 말하지 않은 비교 대상, 같은 시각 다른 옆 패널.
 * 사용 예: {"type":"bars","t0":105,"t1":112,"title":"시작 문턱","items":[{"label":"유튜브","h":0.9,"t":105.2},{"label":"애드센스","h":0.8,"t":106.4,"note":"승인 6개월~1년"},{"label":"애드포스트","h":0.25,"t":109.8,"hi":true}]}
 * 시험: node tests/test_bars.mjs (아래 순수 함수 블록), 정지 화면: D:/video-lab-work/night1229/fx/run_stills.sh
 */
import React from 'react';
import {Easing, interpolate} from 'remotion';
import {em} from './fit';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_bars.mjs 가 이 블록만 잘라 fit.ts 와 합쳐 실행한다: React·JSX 금지) ──
export const BAR = {TOP: 170, W: 680, PAD: 36, TITLE: 44, LABEL: 40, LMIN: 26, NOTE: 28, NMIN: 20, MINH: 220};
// 아래 끝: Count.tsx 의 bottomOf 와 같은 값 (hook 두 줄 자막 위 690, body 오른쪽은 얼굴 원 위 680)
export const barsBottom = (style: string | undefined, side: string) => style === 'body' && side === 'right' ? 680 : style === 'hook' ? 690 : 840;
export const barsLayout = (e: any) => {
  const bad = (m: string) => { throw new Error(`bars 효과: ${m}`); };
  const items: any[] = e.items ?? [];
  if (items.length < 2 || items.length > 4) bad('items 는 2~4개');
  if (items.filter((i) => i.hi).length > 1) bad('hi(강조 막대)는 1개까지');
  for (const i of items) {
    if (!String(i.label ?? '').trim()) bad('막대마다 label(말한 이름)이 있어야 합니다');
    if (!(i.h >= 0.05 && i.h <= 1)) bad(`"${i.label}" 의 h 는 0.05~1 (상대 높이)`);
    if (!(Number.isFinite(i.t) && i.t >= e.t0 - 0.01 && i.t < e.t1)) bad(`"${i.label}" 의 t 는 t0~t1 안`);
  }
  const side = e.side === 'right' ? 'right' : 'left', W = e.w ?? BAR.W, top = e.top ?? BAR.TOP;
  const slot = (W - BAR.PAD * 2) / items.length;
  const label = Math.floor(Math.min(BAR.LABEL, ...items.map((i) => (slot * 0.94) / Math.max(0.5, em(i.label)))));
  const notes = items.filter((i) => i.note);
  const note = notes.length ? Math.floor(Math.min(BAR.NOTE, ...notes.map((i) => (slot * 0.96) / Math.max(0.5, em(i.note))))) : 0;
  const H = barsBottom(e._style, side) - top;
  const barH = H - BAR.PAD * 2 - (e.title ? BAR.TITLE * 1.5 : 0) - label * 1.5 - 14 - (note ? note * 1.5 : 0);
  return {side, W, top, H, slot, barW: Math.min(220, slot * 0.62), label, note, barH,
    fits: label >= BAR.LMIN && (!notes.length || note >= BAR.NMIN) && barH >= BAR.MINH};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', GREEN = '#1FA463', GRAY = '#cfd2d8';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

export const Bars: React.FC<{e: Ev}> = ({e}) => {
  const L = barsLayout(e);
  if (!L.fits) throw new Error(`bars 효과: 이름·메모가 길거나 칸이 낮아 ${L.W}x${L.H} 패널에 안 들어갑니다. 이름을 줄이거나 막대 수를 줄이세요`);
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  return (
    <div style={{position: 'absolute', [L.side]: e.x ?? 90, top: L.top, width: L.W, height: L.H, boxSizing: 'border-box', padding: BAR.PAD, opacity: p,
      background: 'rgba(10,14,24,.84)', borderRadius: 20, boxShadow: '0 24px 60px rgba(0,0,0,.45)', fontFamily: F, display: 'flex', flexDirection: 'column',
      transform: `translateX(${(1 - p) * (L.side === 'left' ? -40 : 40)}px)`} as React.CSSProperties}>
      {e.title ? <div style={{fontWeight: 900, fontSize: BAR.TITLE, lineHeight: 1.5, color: '#fff', letterSpacing: -1, whiteSpace: 'nowrap'}}>{e.title}</div> : null}
      <div style={{flex: '1 1 auto', display: 'flex', alignItems: 'flex-end', borderBottom: '4px solid rgba(255,255,255,.55)', marginBottom: 14}}>
        {(e.items as any[]).map((it, i) => {
          const g = ez(t, it.t, 0.5), h = it.h * L.barH * g, rays = ez(t, it.t + 0.45, 0.35);
          return (
            <div key={i} style={{width: L.slot, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-end', position: 'relative'}}>
              {it.note ? <div style={{fontWeight: 700, fontSize: L.note, lineHeight: 1.5, color: '#c3c8d2', whiteSpace: 'nowrap', opacity: ez(t, it.t + 0.35, 0.25)}}>{it.note}</div> : null}
              <div style={{position: 'relative', width: L.barW, height: h, borderRadius: '10px 10px 0 0', background: it.hi ? GREEN : GRAY,
                boxShadow: it.hi ? `0 0 ${30 * rays}px rgba(31,164,99,.7)` : 'none'}}>
                {/* 강조 막대: 꼭대기에서 퍼지는 짧은 선 8개 (레퍼런스의 방사 강조, Gemini 설명) */}
                {it.hi && rays > 0 ? Array.from({length: 7}, (_, r) => {
                  const a = (-180 + r * 30) * (Math.PI / 180), R = L.barW * 0.62;
                  return <div key={r} style={{position: 'absolute', left: L.barW / 2 + Math.cos(a) * R - 4, top: Math.sin(a) * R * 0.8 - 18, width: 8, height: 30 * rays,
                    borderRadius: 4, background: '#7CF2B0', transform: `rotate(${(a * 180) / Math.PI + 90}deg)`, transformOrigin: '50% 0', opacity: rays}} />;
                }) : null}
              </div>
            </div>
          );
        })}
      </div>
      <div style={{display: 'flex'}}>
        {(e.items as any[]).map((it, i) => (
          <div key={i} style={{width: L.slot, textAlign: 'center', fontWeight: 800, fontSize: L.label, lineHeight: 1.5, color: it.hi ? '#7CF2B0' : '#fff', whiteSpace: 'nowrap',
            letterSpacing: -0.5, opacity: ez(t, it.t, 0.3)}}>{it.label}</div>
        ))}
      </div>
    </div>
  );
};
