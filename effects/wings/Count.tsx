// 세는 말에 맞춰 쌓이는 번호 목록 (research/daily/2026-12-22.md im7qOpYMa6M) · 모자란 자릿수 빈 원 숫자 카드 (2026-12-20.md 6cZXfueIlN8)
// 규칙·근거: lab/research/findings/2026-12-23_count_list.md
import React from 'react';
import {Easing, interpolate} from 'remotion';
import {em} from './fit';
import {Ev, outline, useInOut} from './Wings';

const F = 'Pretendard', YEL = '#FFD400', ORG = '#FF8A00';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

// 놓을 수 있는 아래 끝(y px): 말 자막 윗선 - 질문 바(54) - 여유. hook 자막(84px)은 두 줄이면 y 700 까지 올라온다. body 의 오른쪽은 얼굴 원(y 712~) 위까지
const bottomOf = (style: string | undefined, side: string) => style === 'body' && side === 'right' ? 680 : style === 'hook' ? 690 : 840;

// 글자 크기 하나로 전체를 맞춘다: 항목마다 두 줄까지, 넘치면 작게. 34px 밑이면 글을 줄이라고 멈춘다
export const countLayout = (items: {text: string}[], title: string | undefined, W: number, H: number, base = 60) => {
  const noW = 1.15; // "5." 칸 (em)
  const longest = Math.max(...items.flatMap((i) => i.text.split(' ').map(em)));
  let s = Math.floor(Math.min(base, W / (longest + noW))); // 가장 긴 어절은 번호 옆 한 줄에 들어간다
  const height = (s: number) => {
    const lines = items.reduce((n, i) => n + (em(i.text) * s > W - noW * s ? 2 : 1), 0);
    return (title ? s * 0.75 * 1.6 : 0) + lines * s * 1.22 + (items.length - 1) * s * 0.42;
  };
  while (s > 34 && (height(s) > H || items.some((i) => em(i.text) * s > 2 * (W - noW * s) * 0.92))) s--;
  return {size: s, noW, fits: s >= 34 && height(s) <= H && !items.some((i) => em(i.text) * s > 2 * (W - noW * s) * 0.92)};
};

type Item = {text: string; t: number};

// 번호 목록: 출연자가 "첫째·둘째"처럼 셀 때 그 항목을 말한 순간(t)에 한 줄씩. 장식 없는 흰 글자 + 노란 번호, 얼굴 반대편(side)
export const CountList: React.FC<{e: Ev}> = ({e}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const items: Item[] = e.items ?? [], side = e.side === 'right' ? 'right' : 'left';
  if (items.length < 2 || items.length > 5 || items.some((i) => !String(i.text ?? '').trim() || !Number.isFinite(i.t) || i.t < e.t0 - 0.01 || i.t >= e.t1))
    throw new Error('countlist 효과: items 2~5개, 항목마다 말한 글(text)과 t0~t1 안의 말한 시각(t)이 있어야 합니다');
  const top = e.top ?? 170, W = e.w ?? 600, H = bottomOf(e._style, side) - top;
  const {size, noW, fits} = countLayout(items, e.title, W, H);
  if (!fits) throw new Error(`countlist 효과: 글이 길어 ${W}x${H} 칸에 안 들어갑니다. 항목을 말한 핵심어로 줄이세요 (한 줄 12자 안팎)`);
  const sh = outline(Math.max(3, Math.round(size / 15))) + ',0 6px 18px rgba(0,0,0,.55)';
  return (
    <div style={{position: 'absolute', [side]: e.x ?? 90, top, width: W, opacity: p, fontFamily: F, color: '#fff', letterSpacing: -1} as React.CSSProperties}>
      {e.title ? <div style={{fontWeight: 800, fontSize: size * 0.75, lineHeight: 1.6, color: YEL, textShadow: sh, whiteSpace: 'nowrap'}}>{e.title}</div> : null}
      {items.map((it, i) => {
        if (t < it.t) return null;
        const q = ez(t, it.t, 0.3);
        return (
          <div key={i} style={{display: 'flex', alignItems: 'baseline', marginTop: i ? size * 0.42 : 0, opacity: q,
            transform: `translateX(${(1 - q) * (side === 'left' ? -30 : 30)}px)`}}>
            <div style={{flex: '0 0 auto', width: noW * size, fontWeight: 900, fontSize: size, lineHeight: 1.22, color: YEL, textShadow: sh}}>{i + 1}.</div>
            <div style={{fontWeight: 800, fontSize: size, lineHeight: 1.22, textShadow: sh, wordBreak: 'keep-all'}}>{it.text}</div>
          </div>
        );
      })}
    </div>
  );
};

// 빈 자릿수 숫자 카드: 말한 숫자(num) 뒤에 채운 원(fill)·점선 빈 원(miss). 빈 원은 tm(모자라다고 말한 시각)부터 하나씩
export const Digits: React.FC<{e: Ev}> = ({e}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const fill = e.fill ?? 0, miss = e.miss;
  if (!String(e.num ?? '').trim() || !Number.isInteger(fill) || !Number.isInteger(miss) || fill < 0 || miss < 1 || fill + miss > 8)
    throw new Error('digits 효과: num(말한 숫자 그대로)과 miss(빈 원 1개 이상), fill(채운 원, 합 8개 이하)이 있어야 합니다');
  const side = e.side === 'right' ? 'right' : 'left', W = e.w ?? 640, PAD = 44, n = fill + miss;
  const size = Math.floor(Math.min(140, (W - PAD * 2) / (em(e.num) + n * 0.8))), d = size * 0.7, tm = e.tm ?? e.t0 + 0.5;
  const lab = e.label ? Math.min(40, Math.floor((W - PAD * 2) / em(e.label))) : 0;
  return (
    <div style={{position: 'absolute', [side]: e.x ?? 90, top: e.top ?? 170, maxWidth: W, opacity: p, fontFamily: F,
      transform: `scale(${0.92 + 0.08 * p})`, transformOrigin: `${side} top`} as React.CSSProperties}>
      <div style={{display: 'inline-block', background: 'rgba(14,14,18,.92)', borderRadius: 18, padding: `22px ${PAD}px 28px`, boxShadow: '0 22px 50px rgba(0,0,0,.5)'}}>
        {e.label ? <div style={{fontWeight: 700, fontSize: lab, color: '#d8d8de', letterSpacing: -0.5, whiteSpace: 'nowrap', marginBottom: 6}}>{e.label}</div> : null}
        <div style={{display: 'flex', alignItems: 'center', gap: size * 0.1, whiteSpace: 'nowrap'}}>
          <div style={{fontWeight: 900, fontSize: size, lineHeight: 1.1, color: '#fff', letterSpacing: -size * 0.03, marginRight: size * 0.06}}>{e.num}</div>
          {Array.from({length: n}, (_, i) => {
            const empty = i >= fill, q = empty ? ez(t, tm + (i - fill) * 0.12, 0.25) : 1;
            return <div key={i} style={{flex: '0 0 auto', width: d, height: d, boxSizing: 'border-box', borderRadius: '50%', opacity: q, transform: `scale(${0.6 + 0.4 * q})`,
              ...(empty ? {border: `${Math.max(4, Math.round(d * 0.07))}px dashed ${ORG}`} : {background: ORG})}} />;
          })}
        </div>
      </div>
    </div>
  );
};
