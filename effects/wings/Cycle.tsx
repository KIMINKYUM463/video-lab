/*
 * Cycle.tsx — 반복 작업 순환 고리(loop, DT-12): "찾고 → 만들고 → 확인하고, 다시 처음으로" 를 말할 때 원 위 단계가 하나씩 켜지며 고리를 돈다
 * 근거: -WpY0sbZHhA 65~70초 (어두운 화면, 원형 트랙 반지름 ≈250 가운데 '목표' 알약, 단계 원 지름 ≈140 이 위(12시)부터 시계 방향으로 켜지고
 *       노란 호(굵기 ≈10)가 켜진 단계끼리 잇는다. grid 칸 6배 ±12px). frame_diff(60fps): 69.70·70.32·71.05·72.24~72.72초에 면적 0.3% 변화가
 *       각 5프레임(≈0.08초) — 단계가 거의 한 번에 뜬다. 정리: research/findings/2026-12-29_new_effects4.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  loop {type:'loop', t0, t1 (3~15초), nodes: [{text (단계 이름, 말한 말, 4~5글자), t (말한 시각)}] 2~5개 (시간 순),
 *        center? (가운데 알약 글, 말한 말), back? {t} (고리를 닫는 시각. 없으면 마지막 단계 0.6초 뒤), side?: 'left'|'right' (기본 right, body 는 left)}
 * 검사(렌더를 멈춤): 3~15초, 단계 2~5개·시간 순·t0~t1-0.3 안, 글이 t ±3초 안 말이 아님, 단계 글 22px 로도 원 안에 안 들어감, 가운데 글 넘침,
 *   같은 시간 옆 패널·화면 덮는 효과.
 * 출력: React 요소(1920x1080) — 옆 패널(폭 700) 안 원형 트랙. 설정: 위 필드뿐.
 * 쓰는 때: 강의에서 "AI 가 알아서 고치고 다시 돌린다"처럼 되풀이되는 흐름을 설명할 때 한 번 5~10초. 한 방향 순서는 flow, 단계 수 세기는 countlist.
 * 안 쓰는 때: 되풀이가 아닌 한 번 가는 순서, 단계가 6개 넘음, 말하지 않은 단계 이름.
 * 사용 예: {"type":"loop","t0":65,"t1":73,"center":"목표","nodes":[{"text":"찾기","t":66.3},{"text":"만들기","t":67.1},{"text":"확인","t":68.0}],"back":{"t":69.2}}
 * 시험: node tests/test_cycle.mjs
 */
import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import {clash} from './Inset';
import {saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_cycle.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// 패널: growth 와 같은 자리(위 170, 폭 700, 가장자리 90). 아래 끝은 자막 줄 위(hook 690·그 밖 840, body 오른쪽은 얼굴 원 위 680)
export const LOOP = {TOP: 170, W: 700, EDGE: 90, PAD: 40, ND: 132, NODE: [34, 22], CENTER: [36, 24], POP: 0.1, ARC: 0.15, BACK: 0.6};
// 옆 패널·화면을 덮는 효과: 같은 시간이면 멈춘다
export const SIDE_BUSY = ['checklist', 'stack', 'countlist', 'digits', 'bars', 'growth', 'table', 'compare', 'flow', 'chips', 'panel', 'numswap', 'promptcard', 'define',
  'pricetag', 'punch', 'yearroll', 'burst', 'quad', 'dict', 'canvas', 'split', 'blurfill', 'capture', 'bigtype', 'pip', 'loop', 'rank', 'pile', 'toolmap', 'myth'];
export const loopLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`loop 효과: ${m}`); };
  const say = (s: string, a: number, b: number) => { if (!saidNear(s, a, b, e._words)) no(`"${s}" 는 ${a}~${b}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 단계만 씁니다`); };
  if (!(e.t1 - e.t0 >= 3 && e.t1 - e.t0 <= 15)) no('3~15초만');
  const nodes: any[] = e.nodes ?? [];
  if (nodes.length < 2 || nodes.length > 5) no('nodes(단계)는 2~5개');
  nodes.forEach((n, i) => {
    if (!String(n.text ?? '').trim()) no('단계마다 text 가 있어야 합니다');
    if (!(n.t >= e.t0 && n.t <= e.t1 - 0.3) || (i > 0 && n.t <= nodes[i - 1].t)) no('nodes 의 t 는 t0~t1-0.3 안에서 시간 순');
  });
  const last = nodes[nodes.length - 1].t;
  const back = e.back?.t ?? last + LOOP.BACK;
  if (!(back > last && back <= e.t1 - 0.2)) no(`back.t(고리 닫힘 ${back}초)는 마지막 단계 뒤 ~ t1-0.2. 구간을 늘리거나 back 을 당기세요`);
  const inner = LOOP.ND - 24;
  const sizes = nodes.map((n) => { for (let z = LOOP.NODE[0]; z >= LOOP.NODE[1]; z--) if (textW(n.text, z) <= inner) return z; return 0; });
  const bad = nodes.findIndex((_, i) => !sizes[i]);
  if (bad >= 0) no(`단계 "${nodes[bad].text}" 가 ${LOOP.NODE[1]}px 로도 원(${inner}px) 안에 안 들어갑니다. 4~5글자로 줄이세요`);
  nodes.forEach((n) => say(n.text, n.t, n.t));
  clash(e, SIDE_BUSY, 'loop');
  const side = e.side ?? (e._style === 'body' ? 'left' : 'right');
  if (side !== 'left' && side !== 'right') no('side 는 left·right');
  const bottom = e._style === 'body' && side === 'right' ? 680 : e._style === 'hook' ? 690 : 840;
  const H = bottom - LOOP.TOP, box = Math.min(LOOP.W, H) - 2 * LOOP.PAD;
  const R = (box - LOOP.ND) / 2;
  if (R < 130) no(`패널 높이 ${H}px 에 원이 작아집니다(반지름 ${Math.round(R)}). hook 질문 바와 같이 쓰지 마세요`);
  const cx = LOOP.W / 2, cy = H / 2;
  const pts = nodes.map((_, i) => { const a = -Math.PI / 2 + (2 * Math.PI * i) / nodes.length; return {x: cx + R * Math.cos(a), y: cy + R * Math.sin(a), a}; });
  let center = 0;
  if (e.center) {
    for (let z = LOOP.CENTER[0]; z >= LOOP.CENTER[1] && !center; z--) if (textW(e.center, z) + 2 * z <= 2 * R - LOOP.ND) center = z;
    if (!center) no(`가운데 글 "${e.center}" 이 원 안(${Math.round(2 * R - LOOP.ND)}px)에 안 들어갑니다`);
    say(e.center, e.t0, e.t1);
  }
  return {side, H, R, cx, cy, pts, sizes, center, back};
};
// t 초 상태: 단계마다 켜짐(0~1, t 부터 0.1초), 호마다 그려짐(0~1, 호 i = 단계 i-1 → i 가 단계 i 의 t 부터 0.15초. 마지막 호 = 마지막 → 첫 단계, back 부터)
// 레퍼런스는 단계·호가 60fps 5프레임(0.08초) 안에 나타남. 호는 방향이 보이게 조금 길게(0.15초)
export const loopAt = (t: number, e: any, back: number) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  const ts = (e.nodes as any[]).map((n) => n.t);
  return {on: ts.map((x) => lin((t - x) / LOOP.POP)), arcs: ts.map((x, i) => lin((t - (i === 0 ? back : x)) / LOOP.ARC))};
};
// 원 위 각 a0 → a1(시계 방향) 호의 SVG 경로. 단계 원 가장자리에서 시작·끝(원 반지름 ND/2 만큼 각을 줄임)
export const arcPath = (cx: number, cy: number, R: number, a0: number, a1: number, cut: number) => {
  const s = a0 + cut, e = (a1 <= a0 ? a1 + 2 * Math.PI : a1) - cut;
  const p = (a: number) => `${(cx + R * Math.cos(a)).toFixed(1)} ${(cy + R * Math.sin(a)).toFixed(1)}`;
  return `M${p(s)} A${R.toFixed(1)} ${R.toFixed(1)} 0 ${e - s > Math.PI ? 1 : 0} 1 ${p(e)}`;
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', YEL = '#FFE03A', DIM = 'rgba(255,255,255,.16)';
const eo = Easing.bezier(0.16, 1, 0.3, 1);

export const Loop: React.FC<{e: Ev}> = ({e}) => {
  const L = loopLayout(e);
  const {t, p} = useInOut(e.t0, e.t1, 0.25, 0.25);
  const S = loopAt(t, e, L.back);
  const n = L.pts.length, cut = (LOOP.ND / 2 + 6) / L.R;
  return (
    <AbsoluteFill style={{fontFamily: F}}>
      <div style={{position: 'absolute', [L.side]: LOOP.EDGE, top: LOOP.TOP, width: LOOP.W, height: L.H, opacity: p, background: 'rgba(8,12,20,.96)', borderRadius: 20,
        boxShadow: '0 24px 60px rgba(0,0,0,.5)', transform: `translateX(${(1 - p) * (L.side === 'left' ? -40 : 40)}px)`} as React.CSSProperties}>
        <svg width={LOOP.W} height={L.H} style={{position: 'absolute', left: 0, top: 0}}>
          <circle cx={L.cx} cy={L.cy} r={L.R} fill="none" stroke={DIM} strokeWidth={8} />
          {L.pts.map((q, i) => {
            const k = eo(S.arcs[i]), from = L.pts[(i - 1 + n) % n];
            return k > 0 ? <path key={i} d={arcPath(L.cx, L.cy, L.R, from.a, q.a, cut)} pathLength={1} strokeDasharray={`${k} 2`} fill="none" stroke={YEL} strokeWidth={10} strokeLinecap="round" /> : null;
          })}
        </svg>
        {e.center ? <div style={{position: 'absolute', left: L.cx, top: L.cy, transform: 'translate(-50%,-50%)', background: YEL, color: '#151515', fontWeight: 900, fontSize: L.center,
          padding: `${L.center * 0.2}px ${L.center * 0.7}px ${L.center * 0.28}px`, borderRadius: 40, whiteSpace: 'nowrap'}}>{e.center}</div> : null}
        {L.pts.map((q, i) => {
          const k = S.on[i];
          return k > 0 ? <div key={i} style={{position: 'absolute', left: q.x - LOOP.ND / 2, top: q.y - LOOP.ND / 2, width: LOOP.ND, height: LOOP.ND, borderRadius: '50%', boxSizing: 'border-box',
            background: '#16203a', border: `6px solid ${YEL}`, boxShadow: '0 0 24px rgba(255,224,58,.35)', display: 'flex', alignItems: 'center', justifyContent: 'center',
            transform: `scale(${0.6 + 0.4 * eo(k)})`, opacity: Math.min(1, k * 2), color: YEL, fontWeight: 900, fontSize: L.sizes[i], whiteSpace: 'nowrap', letterSpacing: -0.5}}>{e.nodes[i].text}</div> : null;
        })}
      </div>
    </AbsoluteFill>
  );
};
