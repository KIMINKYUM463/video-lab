/*
 * Pile.tsx — 비용 블록 쌓기(pile, DT-88): 항목을 말할 때마다 그 금액만큼 블록이 떨어져 쌓이고 위 합계가 올라간다. "다 합치면 얼마"를 보여 주는 정보형용
 * 근거: h0YGx5iPwxA 20초(인물 창 오른쪽에 회색 블록 더미 ≈560x160 at (1290,500), 위 제목 '카페 창업' + 빨간 합계 '1,975만 원' ≈48px. grid 칸 6배 ±12px).
 *       frame_diff(30fps): 19.40~20.37초 30프레임·21.57~22.73초 36프레임 동안 면적 0.4~0.8% 변화가 이어짐 = 블록 한 묶음이 ≈1~1.2초에 걸쳐 쌓임(추정: 떨어지는 모양은 칸 사진으로 못 봄).
 *       정리: research/findings/2026-12-29_new_effects4.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  pile {type:'pile', t0, t1 (3~15초), title (무엇의 비용인지, 말한 말), unit? (기본 "만 원"), items: [{amount (unit 단위 숫자, 말한 금액), t (말한 시각), label? (말한 말)}] 1~6개 (시간 순),
 *        side?: 'left'|'right' (기본 right, body 는 left)}
 * 블록 하나 = 1·2·5×10^k 중 블록이 60개 이하가 되는 가장 작은 값(금액이 모두 정수면 1 이상. 합계 오른쪽에 "■ = 50만 원"으로 적음). 항목마다 반올림한 블록 수(최소 1).
 * 검사(렌더를 멈춤): 3~15초, items 1~6·시간 순·t0~t1-0.8 안, amount 가 양수가 아님, 제목·라벨이 말한 말이 아님, 제목·합계·라벨 넘침, 같은 시간 옆 패널·화면 덮는 효과.
 * 출력: React 요소(1920x1080) — 옆 패널(폭 700). 설정: 위 필드뿐.
 * 쓰는 때: 창업·장비·구독 비용처럼 "이것저것 합치면 얼마"를 하나씩 말할 때 한 번 5~12초. 금액 비교만이면 bars, 수익 합계면 sumtype.
 * 안 쓰는 때: 금액을 말하지 않음(블록 수를 지어내지 않는다), 항목 7개 넘음, 단위가 섞임(원·달러).
 * 사용 예: {"type":"pile","t0":19,"t1":28,"title":"카페 창업 비용","items":[{"amount":1200,"t":19.4,"label":"인테리어"},{"amount":500,"t":21.5,"label":"장비"},{"amount":275,"t":23,"label":"보증금"}]}
 * 시험: node tests/test_pile.mjs
 */
import React from 'react';
import {AbsoluteFill, Easing} from 'remotion';
import {clash} from './Inset';
import {saidNear, textW} from './Width';
import {SIDE_BUSY} from './Cycle';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_pile.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx·Cycle.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const PILE = {TOP: 170, W: 700, EDGE: 90, PAD: 36, COLS: 10, GAP: 6, MAXB: 60, TITLE: [40, 28], TOTAL: [60, 40], LABEL: [26, 20], FALL: 0.35, SPAN: 1.0, HEAD: 150, LEG: 44};
// 1,975 처럼 세 자리 쉼표 (소수는 한 자리까지)
export const comma = (v: number) => { const r = Math.round(v * 10) / 10, [a, b] = String(r).split('.'); return a.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (b ? `.${b}` : ''); };
// 금액이 모두 정수면 1 보다 작은 단위는 안 쓴다("■ = 0.2만 원"보다 "■ = 1만 원"이 읽기 쉽다)
export const blockUnit = (total: number, int = false) => {
  for (let k = int ? 0 : -2; k < 12; k++) for (const m of [1, 2, 5]) { const u = m * 10 ** k; if (total / u <= PILE.MAXB) return u; }
  return 10 ** 12;
};
export const pileLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`pile 효과: ${m}`); };
  const say = (s: string, a: number, b: number) => { if (!saidNear(s, a, b, e._words)) no(`"${s}" 는 ${a}~${b}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 항목만 씁니다`); };
  if (!(e.t1 - e.t0 >= 3 && e.t1 - e.t0 <= 15)) no('3~15초만');
  if (!String(e.title ?? '').trim()) no('title(무엇의 비용인지, 말한 말)이 있어야 합니다');
  const items: any[] = e.items ?? [];
  if (items.length < 1 || items.length > 6) no('items 는 1~6개');
  items.forEach((it, i) => {
    if (!(typeof it.amount === 'number' && isFinite(it.amount) && it.amount > 0)) no('amount 는 양수(unit 단위 숫자)');
    if (!(it.t >= e.t0 && it.t <= e.t1 - 0.8) || (i > 0 && it.t <= items[i - 1].t)) no('items 의 t 는 t0~t1-0.8 안에서 시간 순 (블록이 다 쌓일 시간)');
  });
  clash(e, SIDE_BUSY, 'pile');
  const unit = e.unit ?? '만 원';
  const total = items.reduce((s, it) => s + it.amount, 0);
  const u = blockUnit(total, items.every((it) => Number.isInteger(it.amount)));
  const counts = items.map((it) => Math.max(1, Math.round(it.amount / u)));
  const inner = PILE.W - 2 * PILE.PAD;
  let title = 0, tot = 0;
  for (let z = PILE.TITLE[0]; z >= PILE.TITLE[1] && !title; z--) if (textW(e.title, z) <= inner) title = z;
  if (!title) no(`title "${e.title}" 이 한 줄(${inner}px)에 안 들어갑니다`);
  const totText = `${comma(total)}${unit}`;
  for (let z = PILE.TOTAL[0]; z >= PILE.TOTAL[1] && !tot; z--) if (textW(totText, z) <= inner) tot = z;
  if (!tot) no(`합계 "${totText}" 이 한 줄에 안 들어갑니다`);
  // 라벨 줄: 색 칸(18) + 글 + 금액, 칸 사이 20. 두 줄까지
  const labs = items.filter((it) => it.label);
  if (labs.length && labs.length !== items.length) no('label 은 모든 항목에 주거나 모두 빼세요');
  let lab = 0, legRows = 0;
  if (labs.length) {
    for (let z = PILE.LABEL[0]; z >= PILE.LABEL[1] && !lab; z--) {
      let rows = 1, x = 0;
      for (const it of items) { const w = 26 + textW(`${it.label} ${comma(it.amount)}`, z); if (x && x + w > inner) { rows++; x = 0; } x += w + 20; }
      if (rows <= 2) { lab = z; legRows = rows; }
    }
    if (!lab) no('라벨이 두 줄에 안 들어갑니다. 줄이거나 항목을 줄이세요');
    items.forEach((it) => say(it.label, it.t, it.t));
  }
  say(e.title, e.t0, e.t1);
  const side = e.side ?? (e._style === 'body' ? 'left' : 'right');
  if (side !== 'left' && side !== 'right') no('side 는 left·right');
  const bottom = e._style === 'body' && side === 'right' ? 680 : e._style === 'hook' ? 690 : 840;
  const H = bottom - PILE.TOP;
  // 열 수: 블록이 적으면 크게(1차 정지 화면 pile_hook_qbar 에서 10개가 한 줄로 납작하게 깔림) — 대략 가로 2 : 세로 1 더미, 4~10열
  const n = counts.reduce((s, c) => s + c, 0), cols = Math.max(4, Math.min(PILE.COLS, Math.ceil(Math.sqrt(2 * n))));
  const bw = (inner - (cols - 1) * PILE.GAP) / cols, bh = Math.round(bw * 0.62);
  const pileH = H - 2 * PILE.PAD - PILE.HEAD - legRows * PILE.LEG - 20;
  const rows = Math.ceil(n / cols);
  if (rows * (bh + PILE.GAP) > pileH) no(`블록 ${n}개(${rows}줄)가 패널 높이(${Math.round(pileH)}px)에 안 들어갑니다. hook 질문 바와 같이 쓰지 마세요`);
  // 블록 자리: 아래 줄 왼쪽부터 채운다. owner = 항목 번호, k = 그 항목 안 순번
  const blocks: {x: number; y: number; owner: number; k: number}[] = [];
  counts.forEach((c, owner) => { for (let k = 0; k < c; k++) { const j = blocks.length; blocks.push({x: (j % cols) * (bw + PILE.GAP), y: pileH - (Math.floor(j / cols) + 1) * (bh + PILE.GAP), owner, k}); } });
  return {side, H, inner, title, tot, lab, legRows, cols, bw, bh, pileH, blocks, counts, u, unit, total};
};
// t 초 상태: 항목 i 의 블록 k 는 t_i + (k/c)·(SPAN-FALL) 부터 FALL 초 동안 떨어짐(0~1). 합계 = 앞 항목 합 + 이 항목 금액 × 떨어진 블록 비율
export const pileAt = (t: number, e: any, counts: number[]) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  const items: any[] = e.items;
  const drop = (owner: number, k: number) => lin((t - items[owner].t - (counts[owner] > 1 ? (k / (counts[owner] - 1)) * (PILE.SPAN - PILE.FALL) : 0)) / PILE.FALL);
  let sum = 0, cur = -1;
  items.forEach((it, i) => {
    if (t < it.t) return;
    cur = i;
    let landed = 0;
    for (let k = 0; k < counts[i]; k++) landed += drop(i, k) >= 1 ? 1 : 0;
    sum += it.amount * (landed / counts[i]);
  });
  return {drop, sum, cur};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', RED = '#FF5A52';
const SHADES = ['#9aa1ab', '#7d848f', '#b7bcc4', '#6a717c', '#c9cdd3', '#8d949e'];
const eb = Easing.bezier(0.55, 0, 0.9, 0.45); // 떨어질 때 빨라짐(중력 느낌)

export const Pile: React.FC<{e: Ev}> = ({e}) => {
  const L = pileLayout(e);
  const {t, p} = useInOut(e.t0, e.t1, 0.25, 0.25);
  const S = pileAt(t, e, L.counts);
  const color = (o: number) => (o === S.cur ? RED : SHADES[o % SHADES.length]);
  return (
    <AbsoluteFill style={{fontFamily: F}}>
      <div style={{position: 'absolute', [L.side]: PILE.EDGE, top: PILE.TOP, width: PILE.W, height: L.H, boxSizing: 'border-box', padding: PILE.PAD, opacity: p,
        background: 'rgba(250,250,247,.985)', borderRadius: 20, boxShadow: '0 24px 60px rgba(0,0,0,.35)', transform: `translateX(${(1 - p) * (L.side === 'left' ? -40 : 40)}px)`} as React.CSSProperties}>
        <div style={{position: 'relative', height: PILE.HEAD}}>
          <div style={{position: 'absolute', right: 0, bottom: 14, fontWeight: 700, fontSize: 20, color: '#8a8f98', display: 'flex', alignItems: 'center', gap: 6}}>
            <span style={{width: 16, height: 11, borderRadius: 2, background: SHADES[0], display: 'inline-block'}} />= {comma(L.u)}{L.unit}</div>
          <div style={{fontWeight: 800, fontSize: L.title, color: '#2a2d33', whiteSpace: 'nowrap', letterSpacing: -0.5}}>{e.title}</div>
          <div style={{fontWeight: 900, fontSize: L.tot, color: RED, whiteSpace: 'nowrap', letterSpacing: -1, marginTop: 8, fontVariantNumeric: 'tabular-nums'}}>
            {comma(Math.round(S.sum * 10) / 10)}<span style={{fontSize: L.tot * 0.55, marginLeft: 4}}>{L.unit}</span></div>
        </div>
        {/* 떨어지는 블록은 더미 칸 안에서만 보인다(위 합계 글자 위로 지나가지 않게) */}
        <div style={{position: 'relative', width: L.inner, height: L.pileH, borderBottom: '3px solid #c4c8ce', overflow: 'hidden'}}>
          {L.blocks.map((b, j) => {
            const d = S.drop(b.owner, b.k);
            return d > 0 ? <div key={j} style={{position: 'absolute', left: b.x, top: b.y - (1 - eb(d)) * (b.y + L.bh + 40), width: L.bw, height: L.bh, borderRadius: 5,
              background: color(b.owner), boxShadow: 'inset 0 -4px 0 rgba(0,0,0,.12)', opacity: Math.min(1, d * 3)}} /> : null;
          })}
        </div>
        {L.lab ? <div style={{display: 'flex', flexWrap: 'wrap', columnGap: 20, marginTop: 14}}>
          {e.items.map((it: any, i: number) => (
            <div key={i} style={{height: PILE.LEG, display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: L.lab, color: '#4a4e56', whiteSpace: 'nowrap', opacity: t >= it.t ? 1 : 0.25}}>
              <span style={{width: 18, height: 18, borderRadius: 4, background: color(i), display: 'inline-block'}} />{it.label} {comma(it.amount)}
            </div>
          ))}
        </div> : null}
      </div>
    </AbsoluteFill>
  );
};
