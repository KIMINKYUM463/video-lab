/*
 * Tier.tsx — 부업 티어표(tier, DT-58): 화면 전체 1~n티어 표. 항목을 말할 때마다 그 티어 줄에 스티커가 붙고, 표가 어두워지며 가운데 카드(이름 + 'n티어')가 커진다
 * 근거: n-PsDYaTwvs 25초(빈 1~5티어 표)·55초(앱테크 → 5티어)·90초(당근 부업 → 5티어)·110초(PPT·제안서 제작 → 4티어). grid 칸 6배 ±12px: 카드 ≈840x708 가운데(위 3/4 은 항목 그림), 이름 굵게 + 아래 작은 'n티어'. 우리는 그림이 없어 840x440(1차 렌더 600 은 위아래가 비었다).
 *       frame_diff(30fps): 카드 등장 54.87·88.37·109.53초 세 번 모두 7프레임(0.23초) 동안 밝기 226→141(화면 대부분) → 진행률이 직선(linear) 0.20~0.24초에 맞음(RMSE 0.015~0.025, cubic-out 0.044~0.046).
 *       코드 진행률 = 직선 0.23초의 1.1제곱(렌더 밝기를 레퍼런스 밝기 곡선에 맞춘 값),
 *       카드는 2.7~2.9초 머문 뒤 9프레임 직선 0.25초에 퇴장(RMSE 0.022). 받아쓰기: 카드 = 항목 이름 첫 단어 +1.27·+1.37·+1.37초(이름을 다 말한 직후).
 *       정리: D:/video-lab-work/night1229/fx5/new_effects5.md (→ research/findings/2026-12-29_new_effects5.md)
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  tier {type:'tier', t0, t1 (2~15초), n? (티어 수 3~6, 기본 5), title? (표 위 제목, 말한 말),
 *        items: [{name, tier (1~n), t? }]  — t 가 있으면 그 시각에 스티커 + 카드(이름은 t ±3초 안 말한 말), t 가 없으면 앞에서 이미 붙인 스티커(이름은 섹션 받아쓰기 어딘가)}
 * 검사(렌더를 멈춤): 2~15초, n 3~6, tier 1~n, 이름 없음, 말한 말 아님, t 가 t0~t1-0.6 밖·시간 순 아님, 스티커가 한 줄에 안 들어감, 카드 이름이 두 줄 넘침,
 *   같은 시간 다른 효과(질문 바·고지·가림·xfade 말고 전부 — 화면 전체를 덮는다).
 * 출력: React 요소(1920x1080) — 종이색 판 + 표(로고 밑 ~ 자막 줄 위). 말 자막·로고는 위에 그대로.
 * 쓰는 때: 'AI 부업 n가지'를 티어로 매기는 강의·리스트형 롱폼. 빈 표를 한 번, 항목을 매길 때마다 2~4초(앞 항목은 t 없이 다시 넣는다).
 * 안 쓰는 때: 출연자가 티어를 말하지 않은 지어낸 평가, 순위를 하나씩 공개(→ rank), 항목 2개 이하.
 * 사용 예: {"type":"tier","t0":53.5,"t1":58,"title":"AI 부업 티어","items":[{"name":"앱테크","tier":5,"t":54.9}]}
 *          {"type":"tier","t0":87,"t1":91.5,"items":[{"name":"앱테크","tier":5},{"name":"당근 부업","tier":5,"t":88.4}]}
 * 시험: node tests/test_tier.mjs
 */
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clash} from './Inset';
import {fitLines, saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_tier.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const TIER = {TOP: 200, X: 120, W: 1680, LABW: 230, TITLE: [52, 36], STICK: [40, 26], GAP: 16, CARD: {w: 840, h: 440}, NAME: [96, 52],
  IN: 0.23, OUT: 0.25, GAMMA: 1.1, HOLD: 2.8, DIM: 0.45, BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>,
  COLOR: ['#F5B700', '#7BC67E', '#5AA9E6', '#B39DDB', '#B0B4BA', '#8D9196']};
const OK = ['qbar', 'disclaimer', 'redact', 'xfade'];
export const tierLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`tier 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 15)) no('2~15초만');
  const n = e.n ?? 5;
  if (!(Number.isInteger(n) && n >= 3 && n <= 6)) no('n(티어 수)은 3~6');
  const items: any[] = e.items ?? [];
  let last = -1e9;
  items.forEach((it) => {
    if (!String(it.name ?? '').trim()) no('항목마다 name 이 있어야 합니다');
    if (!(Number.isInteger(it.tier) && it.tier >= 1 && it.tier <= n)) no(`"${it.name}" 의 tier 는 1~${n}`);
    if (it.t === undefined) { if (!saidNear(it.name, -1e9, 1e9, e._words)) no(`"${it.name}" 이 이 섹션 받아쓰기에 없습니다(앞에서 매긴 항목도 말한 이름 그대로)`); return; }
    if (!(it.t >= e.t0 && it.t <= e.t1 - 0.6) || it.t <= last) no('items 의 t 는 t0~t1-0.6 안에서 시간 순');
    last = it.t;
    if (!saidNear(it.name, it.t, it.t, e._words)) no(`"${it.name}" 는 ${it.t}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 이름만 씁니다`);
  });
  if (e.title && !saidNear(e.title, e.t0, e.t1, e._words)) no(`title "${e.title}" 은 ${e.t0}~${e.t1}초 ±3초 안에 말한 말이 아닙니다`);
  clash(e, (ty) => !OK.includes(ty), 'tier');
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (TIER.BOTTOM[e._style] ?? TIER.BOTTOM.intro) - lift;
  let title = 0;
  if (e.title) { for (let z = TIER.TITLE[0]; z >= TIER.TITLE[1] && !title; z--) if (textW(e.title, z) <= TIER.W) title = z; if (!title) no(`title "${e.title}" 이 한 줄에 안 들어갑니다`); }
  const top = TIER.TOP + (title ? title * 1.3 + 12 : 0);
  const row = (bottom - top) / n;
  if (row < 64) no(`줄 높이가 ${Math.round(row)}px 로 너무 낮습니다(hook·질문 바와 같이 쓰면 n 을 줄이세요)`);
  // 스티커: 줄 높이에 맞춘 글 크기로 왼쪽부터. 한 줄 폭을 넘으면 멈춤
  const stick = Math.max(TIER.STICK[1], Math.min(TIER.STICK[0], Math.floor(row * 0.4)));
  const space = TIER.W - TIER.LABW - 2 * TIER.GAP;
  const rows = Array.from({length: n}, (_, i) => ({tier: i + 1, y: top + i * row, items: [] as any[]}));
  items.forEach((it) => {
    const r = rows[it.tier - 1], w = textW(it.name, stick) + stick * 1.2;
    const x = r.items.length ? r.items[r.items.length - 1].x + r.items[r.items.length - 1].w + TIER.GAP : TIER.LABW + TIER.GAP;
    if (x + w > TIER.LABW + TIER.GAP + space) no(`${it.tier}티어 줄에 스티커가 안 들어갑니다("${it.name}", ${stick}px). 이름을 줄이세요`);
    r.items.push({...it, x, w});
  });
  const cards = items.filter((it) => it.t !== undefined).map((it) => {
    const fit = fitLines(it.name, TIER.CARD.w - 120, 2, TIER.NAME[0], TIER.NAME[1]);
    if (!fit.fits) no(`카드 이름 "${it.name}" 이 ${TIER.NAME[1]}px 두 줄로도 안 들어갑니다`);
    return {...it, fit};
  });
  return {n, top, bottom, row, stick, title, rows, cards};
};
// t 초에 보이는 카드와 진행률(0~1, 직선): 다음 카드 시각 또는 t+HOLD 까지, 들어올 때 IN 초·나갈 때 OUT 초
export const tierCard = (t: number, cards: any[], t1: number) => {
  for (let i = cards.length - 1; i >= 0; i--) {
    const c = cards[i], end = Math.min(i + 1 < cards.length ? cards[i + 1].t : 1e9, c.t + TIER.HOLD, t1);
    if (t < c.t) continue;
    if (t >= end) return null;
    const lin = (v: number) => Math.max(0, Math.min(1, v));
    // 들어올 때 직선^1.1: 카드가 커지며 덮는 넓이가 진행률보다 빨리 늘어 렌더 밝기가 앞서 감 → 렌더를 레퍼런스(밝기 직선 0.20~0.24초)에 맞춘 값(fx5 compare)
    return {card: c, p: Math.min(lin((t - c.t) / TIER.IN) ** TIER.GAMMA, lin((end - t) / TIER.OUT))};
  }
  return null;
};
// 스티커가 보이는지(앞 항목은 처음부터, 지금 항목은 t 부터 0.1초 팝)
export const stickAt = (t: number, it: any) => (it.t === undefined ? 1 : Math.max(0, Math.min(1, (t - it.t) / 0.1)));
// ── 순수 함수 끝 ──

const F = 'Pretendard', INK = '#1d1f23', PAPER = '#f4f1ea';

export const Tier: React.FC<{e: Ev}> = ({e}) => {
  const L = tierLayout(e);
  const {t, p} = useInOut(e.t0, e.t1, 0.2, 0.2);
  const C = tierCard(t, L.cards, e.t1);
  const k = C ? C.p : 0;
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: p, background: PAPER}}>
      {L.title ? <div style={{position: 'absolute', left: TIER.X, top: TIER.TOP - 10, fontWeight: 900, fontSize: L.title, color: INK, letterSpacing: -1}}>{e.title}</div> : null}
      <div style={{position: 'absolute', left: TIER.X, top: L.top, width: TIER.W, height: L.bottom - L.top, border: `5px solid ${INK}`, borderRadius: 18, overflow: 'hidden', background: '#fff'}}>
        {L.rows.map((r, i) => (
          <div key={i} style={{position: 'absolute', left: 0, top: i * L.row, width: TIER.W, height: L.row, borderTop: i ? `4px solid ${INK}` : undefined}}>
            <div style={{position: 'absolute', left: 0, top: 0, width: TIER.LABW, height: '100%', background: TIER.COLOR[i], borderRight: `4px solid ${INK}`,
              display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 900, fontSize: Math.min(64, L.row * 0.48), color: INK, letterSpacing: -1}}>{r.tier}티어</div>
            {r.items.map((it: any, j: number) => {
              const s = stickAt(t, it);
              return s <= 0 ? null : (
                <div key={j} style={{position: 'absolute', left: it.x, top: (L.row - L.stick * 1.7) / 2, height: L.stick * 1.7, padding: `0 ${L.stick * 0.6}px`, boxSizing: 'border-box',
                  display: 'flex', alignItems: 'center', borderRadius: 14, background: '#fff', border: `3px solid ${INK}`, boxShadow: '3px 4px 0 rgba(0,0,0,.18)',
                  fontWeight: 800, fontSize: L.stick, color: INK, whiteSpace: 'nowrap', transform: `scale(${1.25 - 0.25 * s}) rotate(${(j % 2 ? 1.5 : -1.5)}deg)`, opacity: s}}>{it.name}</div>
              );
            })}
          </div>
        ))}
      </div>
      {C ? <>
        <AbsoluteFill style={{background: `rgba(30,30,30,${TIER.DIM * k})`}} />
        <div style={{position: 'absolute', left: 960 - TIER.CARD.w / 2, top: (L.top + L.bottom) / 2 - TIER.CARD.h / 2, width: TIER.CARD.w, height: TIER.CARD.h, boxSizing: 'border-box',
          background: '#fff', border: `6px solid ${INK}`, borderRadius: 28, boxShadow: '0 24px 60px rgba(0,0,0,.35)', opacity: k, transform: `scale(${0.6 + 0.4 * k})`,
          display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 28}}>
          <div style={{padding: '10px 34px', borderRadius: 40, background: TIER.COLOR[C.card.tier - 1], border: `4px solid ${INK}`, fontWeight: 900, fontSize: 54, color: INK}}>{C.card.tier}티어</div>
          <div style={{fontWeight: 900, fontSize: C.card.fit.size, color: INK, lineHeight: 1.15, textAlign: 'center', letterSpacing: -2}}>
            {C.card.fit.lines.map((s: string, i: number) => <div key={i}>{s}</div>)}
          </div>
        </div>
      </> : null}
    </AbsoluteFill>
  );
};
