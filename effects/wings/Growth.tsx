/*
 * Growth.tsx — 말한 숫자를 따라 그려지는 네온 성장 곡선 + 비교선 (growth, DT-151)
 * 근거: research/daily vOBKA8n15vg 10~15초(검은 화면, 연두 네온 곡선이 가파르게 오르고 회색 비교선 2개, 끝점에 연두 알약 "$1B IN 18 MONTHS". 화면 확인.
 *       곡선이 그려지는 움직임은 Gemini 설명). 정리: research/findings/2026-12-29_new_effects2.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_words·_subs 를 붙인다:
 *  growth {type:'growth', t0, t1, items:[{label ("1월"·"3개월"), v (숫자), text? (점 위 글 = 말한 금액 그대로, 기본 v+unit), t (그 숫자를 말한 시각)}] (2~6개, 시간 순),
 *          unit? ("만 원"), title? ("월 수익"), name? (비교선이 있을 때 이 선 이름, 기본 "지금"), cmp? {name ("처음 석 달 평균"), vs:[숫자…] (items 와 같은 수), t (말한 시각)}, side?:'left'|'right', pill? (끝점 알약, 말한 말)}
 *          얼굴 반대쪽 패널(폭 760). 점마다 t 에 그 점까지 선이 0.5초에 이어지고 점·글이 뜬다. 끝점은 연두 알약. 비교선은 cmp.t 에 0.8초에 회색 점선으로.
 * 검사(렌더를 멈춤): items 수·시간 순·t 범위, v 가 숫자 아님·음수, 점 위 글·알약이 t ±3초 안에 말한 말(props.words) 또는 자막이 아님, 글이 칸에 22px 로도 안 들어감, cmp 개수.
 * 출력: React 요소(1920x1080, 카메라 안 따라감).
 * 쓰는 때: 인터뷰에서 수익·구독자 변화를 시점마다 숫자로 말할 때("첫 달 0원, 석 달째 100만 원, 1년 뒤 1,000만 원"). 비교는 말로 비교했을 때만.
 * 안 쓰는 때: 숫자 2개 전후 비교(→ numswap), 숫자 없이 높낮이만(→ bars), 표로 읽을 것(→ table), 말하지 않은 중간값을 이어 그리기(점은 말한 것만). 같은 시간 다른 옆 패널.
 * 사용 예: {"type":"growth","t0":40,"t1":52,"title":"월 수익","unit":"만 원","items":[{"label":"첫 달","v":0,"text":"0원","t":40.5},{"label":"3개월","v":100,"t":44.2},{"label":"1년","v":1000,"t":48.9}],"pill":"1년 만에 월 천만"}
 * 시험: node tests/test_growth.mjs (아래 순수 함수 블록 + Width.tsx), 정지 화면: D:/video-lab-work/night1229/fx2/run_stills.sh
 */
import React from 'react';
import {Easing, interpolate} from 'remotion';
import {norm, saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_growth.mjs 가 이 블록만 잘라 Width.tsx 와 합쳐 실행한다: React·JSX 금지) ──
// 폭 700: 760 이면 가운데 인물 얼굴 왼쪽 끝(x≈850)에 패널이 닿았다(1차 정지 화면 growth)
export const GROW = {TOP: 170, W: 700, PAD: 40, TITLE: [44, 32], VAL: [34, 22], LAB: [28, 20], PILL: [34, 24], AXIS: 46, HEAD: 70, TOPROOM: 70};
export const growBottom = (style: string | undefined, side: string) => style === 'body' && side === 'right' ? 680 : style === 'hook' ? 690 : 840;
const sizeIn = (ss: string[], W: number, [b, m]: number[]) => { for (let z = b; z >= m; z--) if (ss.every((s) => textW(s, z) <= W)) return z; return 0; };
const fmt = (v: number) => v.toLocaleString('ko-KR');
export const growLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`growth 효과: ${m}`); };
  const items: any[] = e.items ?? [];
  if (items.length < 2 || items.length > 6) no('items 는 2~6개');
  let prev = e.t0 - 0.01;
  for (const it of items) {
    if (!String(it.label ?? '').trim()) no('점마다 label(시점: "첫 달"·"3개월")이 있어야 합니다');
    if (!(Number.isFinite(it.v) && it.v >= 0)) no(`"${it.label}" 의 v 는 0 이상 숫자`);
    if (!(Number.isFinite(it.t) && it.t >= prev && it.t < e.t1 - 0.5)) no(`"${it.label}" 의 t 는 앞 점 이후, t1-0.5 앞 (그 숫자를 말한 시각)`);
    prev = it.t;
  }
  const texts = items.map((it) => String(it.text ?? `${fmt(it.v)}${e.unit ?? ''}`));
  // 점 위 글·알약은 그 시각 ±3초에 말한 말(받아쓰기) 또는 자막의 연속 조각 (Myth 규칙과 같다)
  const inSubs = (s: string, t: number) => norm((e._subs ?? []).filter((x: any) => x.t1 >= t - 3 && x.t0 <= t + 3).map((x: any) => x.text).join('')).includes(norm(s));
  items.forEach((it, i) => { if (!saidNear(texts[i], it.t, it.t, e._words) && !inSubs(texts[i], it.t)) no(`"${texts[i]}" 는 ${it.t}초 ±3초 안에 말한 말이 아닙니다(props.words·자막). 말한 금액 그대로 text 에 쓰세요`); });
  if (e.pill && !saidNear(e.pill, items[items.length - 1].t, e.t1, e._words) && !inSubs(e.pill, items[items.length - 1].t)) no(`알약 "${e.pill}" 은 마지막 점 무렵에 말한 말이 아닙니다`);
  if (e.cmp && !(Array.isArray(e.cmp.vs) && e.cmp.vs.length === items.length && e.cmp.vs.every((v: any) => Number.isFinite(v) && v >= 0) && Number.isFinite(e.cmp.t) && e.cmp.t >= e.t0 && e.cmp.t < e.t1 - 0.8))
    no('cmp 는 {name, vs:[items 와 같은 수의 숫자], t (t0 ~ t1-0.8)}');
  const side = e.side === 'right' ? 'right' : 'left', H = growBottom(e._style, side) - GROW.TOP;
  const inner = GROW.W - GROW.PAD * 2, slot = inner / items.length;
  const val = sizeIn(texts, slot * 0.98, GROW.VAL), lab = sizeIn(items.map((i) => String(i.label)), slot * 0.95, GROW.LAB);
  const title = e.title ? sizeIn([String(e.title)], inner - (e.cmp ? 0 : 0), GROW.TITLE) : 0;
  const pill = e.pill ? sizeIn([String(e.pill)], inner * 0.8 - 48, GROW.PILL) : 0;
  if (!val || !lab || (e.title && !title) || (e.pill && !pill)) no(`글이 칸(점마다 ${Math.round(slot)}px)에 ${GROW.VAL[1]}px 로도 안 들어갑니다. 시점·금액을 줄이거나 점 수를 줄이세요`);
  // 알약은 끝점 글 위 한 줄을 더 쓴다(1차 정지 화면에서 위가 모자라 알약이 끝점 글을 덮음)
  const top = GROW.TOPROOM + (pill ? Math.round(pill * 1.9) + 12 : 0);
  const plotH = H - GROW.PAD * 2 - (title ? title * 1.5 : 0) - GROW.AXIS - top - (e.cmp ? 40 : 0);
  if (plotH < 200) no(`그래프 높이가 ${Math.round(plotH)}px 라 너무 낮습니다(200 이상). hook 에서는 점을 줄이거나 다른 효과를 쓰세요`);
  const max = Math.max(...items.map((i) => i.v), ...(e.cmp?.vs ?? [])) || 1;
  // 점 좌표(그래프 영역 안 px): x = 칸 가운데, y = 아래에서 v/max
  const pts = items.map((it, i) => ({x: slot * (i + 0.5), y: plotH * (1 - it.v / max)}));
  const cmp = e.cmp ? e.cmp.vs.map((v: number, i: number) => ({x: slot * (i + 0.5), y: plotH * (1 - v / max)})) : null;
  return {side, H, inner, slot, val, lab, title, pill, plotH, top, pts, cmp, texts};
};
// 점 글 자리: 첫 점은 위 가운데. 앞 점보다 높으면(오름) 왼쪽 위 — 들어오는 선은 아래, 나가는 선은 오른쪽 위라 비어 있다. 낮으면 오른쪽 위
// shortcut: 내렸다 바로 다시 크게 오르는 점은 나가는 선과 글이 닿을 수 있다, 그런 자료가 나오면 양옆 선 기울기로 고른다
export const labelSide = (p: {y: number}[], i: number) => (i === 0 ? 'mid' : p[i].y <= p[i - 1].y ? 'left' : 'right');
// 부드러운 곡선(Catmull-Rom → 베지어), 위로 튀지 않게 조절점 y 를 양 끝 사이로 자른다
export const smoothPath = (p: {x: number; y: number}[]) => p.map((q, i) => {
  if (!i) return `M${q.x.toFixed(1)} ${q.y.toFixed(1)}`;
  const a = p[i - 2] ?? p[i - 1], b = p[i - 1], d = p[i + 1] ?? q, lo = Math.min(b.y, q.y), hi = Math.max(b.y, q.y), cl = (y: number) => Math.min(hi, Math.max(lo, y));
  return `C${(b.x + (q.x - a.x) / 6).toFixed(1)} ${cl(b.y + (q.y - a.y) / 6).toFixed(1)} ${(q.x - (d.x - b.x) / 6).toFixed(1)} ${cl(q.y - (d.y - b.y) / 6).toFixed(1)} ${q.x.toFixed(1)} ${q.y.toFixed(1)}`;
}).join('');
// 곡선이 그려진 비율(0~1, 마디 수 기준): 첫 점은 t 에 바로, 점 i 까지의 마디는 t_i-0.5 ~ t_i 에 이어진다
export const drawnAt = (t: number, ts: number[]) => {
  let k = 0;
  for (let i = 1; i < ts.length; i++) k += Math.max(0, Math.min(1, (t - (ts[i] - 0.5)) / 0.5));
  return k / (ts.length - 1);
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', NEON = '#A8F03A', GRAY = 'rgba(255,255,255,.55)';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

export const Growth: React.FC<{e: Ev}> = ({e}) => {
  const L = growLayout(e);
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const items: any[] = e.items, ts = items.map((i) => i.t), last = items.length - 1;
  const k = drawnAt(t, ts), d = smoothPath(L.pts), cq = e.cmp ? ez(t, e.cmp.t, 0.8) : 0;
  // pathLength=1 로 비율만큼 그린다. 마디 길이가 달라 점에 닿는 순간이 조금 어긋난다 → 점·글은 각자 t 에 뜬다
  return (
    <div style={{position: 'absolute', [L.side]: 90, top: GROW.TOP, width: GROW.W, height: L.H, boxSizing: 'border-box', padding: GROW.PAD, opacity: p, fontFamily: F,
      background: 'rgba(6,8,10,.88)', borderRadius: 20, boxShadow: '0 24px 60px rgba(0,0,0,.5)', transform: `translateX(${(1 - p) * (L.side === 'left' ? -40 : 40)}px)`} as React.CSSProperties}>
      {e.title ? <div style={{fontWeight: 900, fontSize: L.title, lineHeight: 1.5, color: '#fff', letterSpacing: -1, whiteSpace: 'nowrap'}}>{e.title}</div> : null}
      {e.cmp ? <div style={{height: 40, display: 'flex', alignItems: 'center', gap: 22, fontWeight: 700, fontSize: 24, color: '#c9ccd2', whiteSpace: 'nowrap'}}>
        <span style={{display: 'flex', alignItems: 'center', gap: 8}}><span style={{width: 28, height: 5, borderRadius: 3, background: NEON}} />{e.name ?? '지금'}</span>
        <span style={{display: 'flex', alignItems: 'center', gap: 8, opacity: 0.4 + 0.6 * cq}}><span style={{width: 28, height: 0, borderTop: `4px dashed ${GRAY}`}} />{e.cmp.name}</span>
      </div> : null}
      <div style={{position: 'relative', width: L.inner, height: L.plotH + L.top, marginTop: 0}}>
        <svg width={L.inner} height={L.plotH + L.top} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <g transform={`translate(0 ${L.top})`}>
            {[0.25, 0.5, 0.75].map((g) => <line key={g} x1={0} x2={L.inner} y1={L.plotH * g} y2={L.plotH * g} stroke="rgba(255,255,255,.07)" strokeWidth={2} />)}
            <line x1={0} x2={L.inner} y1={L.plotH} y2={L.plotH} stroke="rgba(255,255,255,.4)" strokeWidth={3} />
            {L.cmp ? <path d={smoothPath(L.cmp)} fill="none" stroke={GRAY} strokeWidth={4} strokeDasharray="12 10" opacity={cq} /> : null}
            {k > 0 ? <>
              <path d={d} pathLength={1} strokeDasharray={`${k} 2`} fill="none" stroke={NEON} strokeWidth={16} opacity={0.25} style={{filter: 'blur(8px)'}} />
              <path d={d} pathLength={1} strokeDasharray={`${k} 2`} fill="none" stroke={NEON} strokeWidth={6} strokeLinecap="round" />
            </> : null}
            {L.pts.map((q, i) => { const s = ez(t, ts[i], 0.3); return s > 0 ? <circle key={i} cx={q.x} cy={q.y} r={(i === last ? 13 : 9) * s} fill={i === last ? NEON : '#0b0d10'} stroke={NEON} strokeWidth={4} /> : null; })}
          </g>
        </svg>
        {L.pts.map((q, i) => {
          const s = ez(t, ts[i] + 0.05, 0.3), sd = labelSide(L.pts, i);
          const pos: React.CSSProperties = sd === 'mid' ? {left: q.x - L.slot / 2, width: L.slot, textAlign: 'center'} : sd === 'left' ? {right: L.inner - q.x + 14, textAlign: 'right'} : {left: q.x + 14, textAlign: 'left'};
          return <div key={i} style={{position: 'absolute', ...pos, top: L.top + q.y - L.val * 1.9, opacity: s,
            transform: `translateY(${(1 - s) * 10}px)`, fontWeight: 900, fontSize: L.val, color: i === last ? NEON : '#fff', whiteSpace: 'nowrap', letterSpacing: -0.5}}>{L.texts[i]}</div>;
        })}
        {e.pill ? (() => { const s = ez(t, ts[last] + 0.35, 0.35), q = L.pts[last];
          return <div style={{position: 'absolute', right: Math.max(0, L.inner - q.x - 20), top: Math.max(0, L.top + q.y - L.val * 1.9 - L.pill * 1.9 - 8), opacity: s, transform: `scale(${0.8 + 0.2 * s})`, transformOrigin: 'right bottom',
            background: NEON, color: '#0b0d10', fontWeight: 900, fontSize: L.pill, padding: '8px 24px 10px', borderRadius: 14, whiteSpace: 'nowrap', boxShadow: `0 0 26px rgba(168,240,58,.45)`}}>{e.pill}</div>; })() : null}
      </div>
      <div style={{display: 'flex', height: GROW.AXIS, alignItems: 'center'}}>
        {items.map((it, i) => <div key={i} style={{width: L.slot, textAlign: 'center', fontWeight: 700, fontSize: L.lab, color: i === last ? NEON : '#aeb3bb', whiteSpace: 'nowrap', opacity: 0.35 + 0.65 * ez(t, ts[i], 0.3)}}>{it.label}</div>)}
      </div>
    </div>
  );
};
