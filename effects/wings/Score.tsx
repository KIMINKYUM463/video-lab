// 하단 채점 바: 대상(부업·도구) 하나를 기준별로 채점. 말한 순간에 칸이 하나씩 찬다 (연구: research/daily/2026-12-17.md K8Ros5RhJW4)
import React from 'react';
import {Easing, interpolate} from 'remotion';
import {em, fitText} from './fit';
import {Ev, paperBg, qbarLift, useInOut} from './Wings';

const F = 'Pretendard', INK = '#1d2433', NAVY = '#0B1B3F';
const TONE: Record<string, [string, string]> = {good: ['#1FA463', '#fff'], mid: ['#FFD400', INK], bad: ['#D92D20', '#fff']};
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

type Score = {text: string; t: number; tone?: string};
type Item = {name: string; t: number; scores: Score[]};

export const ScoreBar: React.FC<{e: Ev}> = ({e}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.35, 0.25);
  const cols: string[] = e.cols ?? [], items: Item[] = e.items ?? [];
  if (cols.length < 2 || cols.length > 4 || !items.length) throw new Error('scorebar 효과: cols 2~4개와 items 가 있어야 합니다');
  for (const it of items) if (!Number.isFinite(it.t) || it.scores.length > cols.length || it.scores.some((s) => !Number.isFinite(s.t) || !(s.tone === undefined || s.tone in TONE)))
    throw new Error(`scorebar 효과: "${it.name}" 의 t·scores 를 확인하세요 (점수마다 말한 시각 t, 기준 수 이하, tone 은 good·mid·bad)`);
  const k = Math.max(0, items.filter((i) => t >= i.t).length - 1), it = items[k];
  const W = e._body ? 1400 : 1640, H = 148, NW = W * 0.3, CW = (W - NW) / cols.length; // body 는 오른쪽 아래 얼굴 원 왼쪽까지만
  const q = k ? ez(t, it.t, 0.3) : 1; // 대상이 바뀌면 이름만 새로 들어오고 칸이 비워진다
  const label = Math.min(...cols.map((c) => fitText(c, 32, CW - 28)));
  // 이름은 두 줄까지. 한 줄에 크게 들어가면 한 줄
  const one = fitText(it.name, 54, NW - 56), name = one >= 40 ? one : Math.min(44, fitText(it.name, 44, NW - 56, 2));
  return (
    <div style={{position: 'absolute', left: e._body ? 80 : 140, width: W, height: H, bottom: (e.bottom ?? 176) + qbarLift(e._bars ?? [], t), display: 'flex',
      borderRadius: 16, overflow: 'hidden', fontFamily: F, opacity: p, transform: `translateY(${(1 - p) * 40}px)`, boxShadow: '0 18px 44px rgba(0,0,0,.5)'}}>
      <div style={{width: NW, boxSizing: 'border-box', padding: '0 28px', background: NAVY, color: '#fff', display: 'flex', alignItems: 'center'}}>
        <div style={{fontWeight: 900, fontSize: name, lineHeight: 1.15, letterSpacing: -1, wordBreak: 'keep-all', whiteSpace: one >= 40 ? 'nowrap' : 'normal',
          opacity: q, transform: `translateY(${(1 - q) * 24}px)`}}>{it.name}</div>
      </div>
      {cols.map((c, i) => {
        const s = it.scores[i], on = s ? ez(t, s.t, 0.3) : 0, [bg, fg] = TONE[s?.tone ?? 'good'];
        return (
          <div key={i} style={{...paperBg, position: 'relative', width: CW, borderLeft: '2px solid rgba(29,36,51,.16)', boxSizing: 'border-box', textAlign: 'center', color: INK}}>
            <div style={{height: 48, lineHeight: '48px', fontWeight: 700, fontSize: label, letterSpacing: -0.5, whiteSpace: 'nowrap'}}>{c}</div>
            <div style={{position: 'absolute', left: 12, right: 12, top: 48, bottom: 12, borderRadius: 10, background: 'rgba(29,36,51,.1)', overflow: 'hidden'}}>
              <div style={{position: 'absolute', inset: 0, background: bg, clipPath: `inset(0 ${(1 - on) * 100}% 0 0)`}} />
              {on > 0 ? <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: fg, fontWeight: 900,
                fontSize: Math.min(52, (CW - 52) / Math.max(0.5, em(s.text))), letterSpacing: -1, whiteSpace: 'nowrap', opacity: on, transform: `scale(${0.85 + 0.15 * on})`}}>{s.text}</div> : null}
            </div>
          </div>
        );
      })}
    </div>
  );
};
