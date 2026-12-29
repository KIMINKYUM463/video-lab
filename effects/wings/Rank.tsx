/*
 * Rank.tsx — 순위 카운트다운(rank, DT-77): 왼쪽 주황 면에 'N위' 큰 숫자, 오른쪽 순위표에서 그 줄만 주황으로 채운다. 순위를 하나씩 공개하는 리스트형 롱폼용
 * 근거: dAKfhO7tQvo 40초(주황 전면 + 작은 머리말 + '2026 AI 부업 순위' 두 줄 + 오른쪽 빈 순위표 1~5위)·80초(왼쪽 주황 면 x 0~815, '7위' 글자 높이 ≈225,
 *       오른쪽 흰 모눈 바탕, 순위표 줄 간격 ≈96(y 190~765), 7위 줄만 주황 채움 높이 ≈80). grid 칸 6배 ±12px.
 *       frame_diff(30fps): 제목 장면 38.93~39.20초 면적 0.11→0.89→0.77→0.52(화면 거의 전체가 한꺼번에 바뀜 = 쓸기가 아니라 디졸브), 밝기 진행률이 cubic-out 0.23초에 맞음(RMSE 0.011),
 *       39.46초부터 밝기 진행률이 cubic-out 0.28초에 맞음(RMSE 0.016) = 주황이 왼쪽으로 줄며 표 카드 등장(디졸브 시작 0.5초 뒤),
 *       '7위' 장면 78.73초 한 프레임 컷(면적 0.54) 뒤 4프레임(0.13초) 작은 변화. 정리: research/findings/2026-12-29_new_effects4.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  rank {type:'rank', t0, t1 (1.5~10초), n (순위 수 3~10), at? (지금 공개하는 순위 1~n), name? (그 순위 항목 이름, 말한 말),
 *        title? (at 이 없을 때 = 순위 소개 장면. 두 줄까지, 말한 말), sub? (title 위 작은 머리말, 말한 말),
 *        prev?: [{at, name}] (앞에서 이미 공개한 순위 — 그 줄에 이름을 회색으로. 이름은 이 섹션 받아쓰기 어딘가에 있어야 함)}
 * 검사(렌더를 멈춤): 1.5~10초, n 3~10, at 1~n, at 도 title 도 없음, 글이 말한 말이 아님, 이름·제목 넘침, prev 의 at 이 겹침, 같은 시간 다른 효과(질문 바·고지·가림 말고 전부).
 * 출력: React 요소(1920x1080) — 화면 전체를 덮는다(말 자막은 위에 그대로). 설정: 위 필드뿐.
 * 쓰는 때: "7위부터 볼게요"처럼 순위를 하나씩 공개할 때마다 2~4초. 소개 장면은 한 번. 한 편 안 순위 수(n)는 같게.
 * 안 쓰는 때: 순위가 아닌 목록(countlist), 순위 근거를 말하지 않은 지어낸 순위, 3개 미만.
 * 사용 예: {"type":"rank","t0":78.7,"t1":81.5,"n":7,"at":7,"name":"전자책 판매"} / {"type":"rank","t0":38.9,"t1":44,"n":7,"sub":"직접 해 본 것만 정리한","title":"2026 AI 부업 순위"}
 * 시험: node tests/test_rank.mjs
 */
import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import {clash} from './Inset';
import {fitLines, saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_rank.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const RANK = {LW: 820, CARD: {x: 975, w: 795, top: 150}, ROW: 96, NUM: [240, 160], NAME: [64, 40], TITLE: [88, 56], SUB: [32, 24], ROWTXT: [34, 24],
  BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>, FADE: 0.23, CARD_AT: 0.5, CARD_IN: 0.28, SETTLE: 0.13};
const OK = ['qbar', 'disclaimer', 'redact', 'xfade'];
export const rankLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`rank 효과: ${m}`); };
  const say = (s: string, a: number, b: number) => { if (!saidNear(s, a, b, e._words)) no(`"${s}" 는 ${a}~${b}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 순위·이름만 씁니다`); };
  if (!(e.t1 - e.t0 >= 1.5 && e.t1 - e.t0 <= 10)) no('1.5~10초만');
  if (!(Number.isInteger(e.n) && e.n >= 3 && e.n <= 10)) no('n(순위 수)은 3~10');
  if (e.at !== undefined && !(Number.isInteger(e.at) && e.at >= 1 && e.at <= e.n)) no(`at 은 1~${e.n}`);
  if (e.at === undefined && !String(e.title ?? '').trim()) no('at(공개할 순위)이나 title(소개 제목) 중 하나는 있어야 합니다');
  const prev: any[] = e.prev ?? [];
  const seen = new Set<number>(e.at !== undefined ? [e.at] : []);
  prev.forEach((q) => {
    if (!(Number.isInteger(q.at) && q.at >= 1 && q.at <= e.n) || seen.has(q.at)) no('prev 의 at 은 1~n 이고 서로·at 과 겹치지 않게');
    seen.add(q.at);
    if (!saidNear(q.name, -1e9, 1e9, e._words)) no(`prev 이름 "${q.name}" 이 이 섹션 받아쓰기에 없습니다`);
  });
  clash(e, (ty) => !OK.includes(ty), 'rank');
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (RANK.BOTTOM[e._style] ?? RANK.BOTTOM.intro) - lift;
  const row = Math.min(RANK.ROW, (bottom - RANK.CARD.top - 40) / e.n);
  const rowTxt = Math.max(RANK.ROWTXT[1], Math.min(RANK.ROWTXT[0], Math.floor(row * 0.38)));
  const nameW = RANK.CARD.w - 150;
  [...prev, ...(e.at !== undefined && e.name ? [{at: e.at, name: e.name}] : [])].forEach((q) => {
    if (textW(q.name, rowTxt) > nameW) no(`이름 "${q.name}" 이 순위표 한 줄(${nameW}px, ${rowTxt}px)에 안 들어갑니다. 줄이세요`);
  });
  const W = RANK.LW - 140;
  let num = 0, name: any = null, title: any = null, sub = 0;
  if (e.at !== undefined) {
    for (let z = RANK.NUM[0]; z >= RANK.NUM[1] && !num; z -= 4) if (textW(`${e.at}위`, z) <= W) num = z;
    if (e.name) {
      name = fitLines(e.name, W, 2, RANK.NAME[0], RANK.NAME[1]);
      if (!name.fits) no(`이름 "${e.name}" 이 ${RANK.NAME[1]}px 두 줄로도 안 들어갑니다`);
      say(e.name, e.t0, e.t1);
    }
  } else {
    title = fitLines(e.title, W, 2, RANK.TITLE[0], RANK.TITLE[1]);
    if (!title.fits) no(`title "${e.title}" 이 ${RANK.TITLE[1]}px 두 줄로도 안 들어갑니다`);
    say(e.title, e.t0, e.t1);
    if (e.sub) {
      for (let z = RANK.SUB[0]; z >= RANK.SUB[1] && !sub; z--) if (textW(e.sub, z) <= W) sub = z;
      if (!sub) no(`sub "${e.sub}" 이 한 줄에 안 들어갑니다`);
      say(e.sub, e.t0, e.t1);
    }
  }
  const rows = Array.from({length: e.n}, (_, i) => ({at: i + 1, y: RANK.CARD.top + 20 + i * row, name: i + 1 === e.at ? e.name : prev.find((q) => q.at === i + 1)?.name}));
  return {row, rowTxt, num, name, title, sub, rows, cardH: 40 + e.n * row};
};
// t 초 상태(0~1, cubic-out 적용 전): 소개 장면은 주황이 0.23초에 화면 전체로 번지고(디졸브), 0.5초 뒤 주황이 왼쪽으로 줄며 표 카드가 0.28초에 올라옴
// (레퍼런스 밝기 진행률에 cubic-out 을 맞춘 값, RMSE 0.011·0.016 — fx4/fit_out.json). 순위 장면은 컷(바로 보임) + 0.13초 숫자·줄 채움
export const rankAt = (t: number, e: any) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  const u = t - e.t0;
  return e.at === undefined ? {wipe: lin(u / RANK.FADE), card: lin((u - RANK.CARD_AT) / RANK.CARD_IN), fill: 0, pop: 1}
    : {wipe: 1, card: 1, fill: lin(u / RANK.SETTLE), pop: lin(u / RANK.SETTLE)};
};
export const cubicOut = (x: number) => 1 - (1 - x) ** 3;
// ── 순수 함수 끝 ──

const F = 'Pretendard', ORANGE = '#EE4410';
const eo = cubicOut;

export const Rank: React.FC<{e: Ev}> = ({e}) => {
  const L = rankLayout(e);
  const {t, pout} = useInOut(e.t0, e.t1, 0.001, 0.1);
  const S = rankAt(t, e);
  const intro = e.at === undefined;
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: pout}}>
      {/* 오른쪽: 흰 모눈 바탕 */}
      <AbsoluteFill style={{background: '#f7f8fa', backgroundImage: 'linear-gradient(#e5e8ee 2px, transparent 2px), linear-gradient(90deg, #e5e8ee 2px, transparent 2px)',
        backgroundSize: '48px 48px', opacity: intro ? eo(S.card) : 1}} />
      {/* 왼쪽 주황 면(소개 장면은 화면 전체를 덮었다가 카드가 올라오며 왼쪽으로) */}
      <div style={{position: 'absolute', left: 0, top: 0, height: 1080, width: intro ? interpolate(eo(S.card), [0, 1], [1920, RANK.LW]) : RANK.LW, opacity: intro ? eo(S.wipe) : 1, background: ORANGE}} />
      <div style={{position: 'absolute', left: 90, top: 0, width: RANK.LW - 140, height: 1080 - (RANK.BOTTOM[e._style] ?? RANK.BOTTOM.intro), display: 'flex', flexDirection: 'column', justifyContent: 'center',
        color: '#fff', opacity: intro ? eo(S.wipe) : 1}}>
        {intro ? <>
          {e.sub ? <div style={{fontWeight: 700, fontSize: L.sub, color: '#ffd9c7', marginBottom: 14, whiteSpace: 'nowrap'}}>{e.sub}</div> : null}
          {L.title.lines.map((s: string, i: number) => <div key={i} style={{fontWeight: 900, fontSize: L.title.size, lineHeight: 1.18, letterSpacing: -2, whiteSpace: 'nowrap'}}>{s}</div>)}
        </> : <>
          <div style={{fontWeight: 900, fontSize: L.num, lineHeight: 1, letterSpacing: -6, whiteSpace: 'nowrap', transform: `scale(${1.08 - 0.08 * eo(S.pop)})`, transformOrigin: '0 50%'}}>{e.at}위</div>
          {L.name ? L.name.lines.map((s: string, i: number) => <div key={i} style={{fontWeight: 800, fontSize: L.name.size, lineHeight: 1.25, marginTop: i ? 0 : 26, whiteSpace: 'nowrap', letterSpacing: -1}}>{s}</div>) : null}
        </>}
      </div>
      {/* 순위표 카드 */}
      <div style={{position: 'absolute', left: RANK.CARD.x, top: RANK.CARD.top, width: RANK.CARD.w, height: L.cardH, borderRadius: 22, background: 'rgba(255,255,255,.92)',
        boxShadow: '0 18px 50px rgba(30,40,60,.16)', opacity: eo(S.card), transform: `translateY(${(1 - eo(S.card)) * 60}px)`}}>
        {L.rows.map((r) => {
          const hi = r.at === e.at, on = hi && S.fill > 0.3;
          return (
            <div key={r.at} style={{position: 'absolute', left: 20, top: r.y - RANK.CARD.top, width: RANK.CARD.w - 40, height: L.row - 12, borderRadius: 14, display: 'flex', alignItems: 'center'}}>
              {hi ? <div style={{position: 'absolute', left: 0, top: 0, height: '100%', width: `${100 * eo(S.fill)}%`, borderRadius: 14, background: ORANGE}} /> : null}
              <div style={{position: 'relative', width: 110, paddingLeft: 22, fontWeight: 900, fontSize: L.rowTxt, color: on ? '#fff' : '#2a2d33'}}>{r.at}위</div>
              {r.name ? <div style={{position: 'relative', fontWeight: 700, fontSize: L.rowTxt, color: on ? '#fff' : '#8a8f98', whiteSpace: 'nowrap'}}>{r.name}</div> : null}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
