/*
 * Myth.tsx — 오해 취소선 → 정답 칩(DT-82) · 캡처 위 요약 칩(DT-81) · 노란 박스 자막 예산 검사(DT-91)
 * 근거: research/daily/2026-12-12.md (_HItvmtIDpY 0~25초·85~100초, ZsvEXf1nvoM 25초), 정리: research/findings/2026-12-23_myth_effects.md
 *
 * 입력(props.events / props.subs 의 항목, 시각은 모두 섹션 타임라인 초):
 *  myth    {type:'myth', t0, t1, label?:'흔한 오해', items:[{text, t}], tx, answer?:{text, t, lead?:'핵심은'}, side?:'right'|'left', top?}
 *          items[i].t = 그 오해 문장을 말한 시각, tx = 부정하는 말("아니에요")을 한 시각, answer.t = 정답을 말한 시각.
 *          글은 실제로 말한 말을 잘라 쓴다(한 줄, 너무 길면 렌더가 멈춘다). t0 <= items.t(오름차순) < tx <= answer.t < t1.
 *  capchip {type:'capchip', t0, t1, who?, span?, amount, t?}  → "who · span → amount" 한 줄 칩을 같은 시각 capture 카드 위에 붙인다.
 *          amount 는 말하거나 화면에 보이는 그대로(환산·반올림 금지). capture 는 고치지 않고 derive 가 _cap 으로 붙여 준다.
 *  글자 검사(wordsCheck, derive 에서): myth 오해·정답 글과 capchip who·span·amount 는 props.words(타임라인 초 {w,s,e}) 또는 자막에서 그 시각 ±3초 안의 연속 조각이어야 한다.
 *          띄어쓰기·문장부호만 무시. capchip 이 화면 글을 옮길 때는 src:'screen' 으로 제외. 라벨·lead 는 편집 글이라 제외.
 *  sub.box = 'yellow' → Subs 가 같은 자리·크기에서 바탕만 노란 박스(검은 글씨)로 그린다. yellowCheck 가 장(chapter·question 경계)마다 2번 넘으면 렌더를 멈춘다.
 * 출력: React 요소(1920x1080 절대 좌표). 설정: 위 필드뿐. 색은 이 파일 상수.
 * 쓰는 때: myth = "다들 ~라고 생각하는데 아니에요" 발언 / capchip = 수강생 성과 캡처를 여러 장 이어 열 때 / 노란 박스 = 결론 한 문장.
 * 안 쓰는 때: 오해를 말하지 않았는데 편집자가 지어낸 문장, 금액이 화면·발화에 없을 때, 결론이 아닌 문장·장마다 3번 이상.
 * 사용 예: 설명 문서의 JSON 예시. 테스트: node tests/test_myth.mjs (아래 "순수 함수" 블록을 잘라 검사), 정지 화면: night1223/fx-1223/run_stills.sh
 */
import React from 'react';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {em} from './fit';
import {Ev, paperBg} from './Wings';

// ── 순수 함수 (tests/test_myth.mjs 가 이 블록만 잘라 실행한다: React·JSX 금지) ──
export const MYTH_W = 760, MYTH_MIN = 40, MYTH_OUT = 0.2;
// myth 이벤트 시각·글 검사. 문제가 있으면 렌더를 멈춘다
export const mythCheck = (e: any) => {
  const items: {text: string; t: number}[] = e.items ?? [];
  const bad = (m: string) => { throw new Error(`myth 효과: ${m}`); };
  if (items.length < 1 || items.length > 3) bad('items 는 1~3개 (오해 문장마다 말한 시각 t)');
  if (!Number.isFinite(e.tx)) bad('tx(부정하는 말을 한 시각)가 있어야 합니다');
  let prev = e.t0;
  for (const it of items) {
    if (!String(it.text ?? '').trim() || !Number.isFinite(it.t) || it.t < prev) bad(`"${it.text}" 의 t 는 t0 이상, 앞 문장 이후여야 합니다`);
    if (MYTH_W / Math.max(0.5, em(it.text)) < MYTH_MIN) bad(`"${it.text}" 가 한 줄에 안 들어갑니다. 말한 말에서 더 짧게 자르세요`);
    prev = it.t;
  }
  if (!(e.tx > prev && e.tx < e.t1)) bad('tx 는 마지막 오해 문장 뒤, t1 앞이어야 합니다');
  const a = e.answer;
  if (a && (!String(a.text ?? '').trim() || !(a.t >= e.tx && a.t < e.t1))) bad('answer.t 는 tx 이상 t1 미만, text 가 있어야 합니다');
};
// t 초에 보이는 상태: 칩마다 등장(0~1)·취소선(0~1), 오해 묶음 퇴장(0~1), 정답 등장(0~1)
const lin = (t: number, a: number, d: number) => Math.max(0, Math.min(1, (t - a) / d));
export const mythState = (e: any, t: number) => {
  const out = e.answer ? lin(t, e.answer.t, MYTH_OUT) : 0;
  return {
    chips: (e.items as {t: number}[]).map((it, i) => ({in: lin(t, it.t, 0.3), x: lin(t, e.tx + 0.12 * i, 0.25)})),
    out,
    // 정답은 오해 칩이 다 사라진 뒤 시작 (2차 실제 렌더: +0.1초 시작이면 2~3프레임 반투명 겹침). out<1 이면 0 → 소수 오차로도 겹치지 않음
    ans: e.answer && out >= 1 ? lin(t, e.answer.t + MYTH_OUT, 0.3) : 0,
  };
};
// capture 카드가 화면에 놓이는 자리 (Evidence.tsx Capture 와 같은 식. 그쪽을 바꾸면 여기도 바꾼다 — tests/test_myth.mjs 가 숫자로 고정)
export const capRect = (c: any) => {
  const cr = c.crop ?? {x: 0, y: 0, w: c.w, h: c.h}, BOTTOM = 850;
  const k = Math.min((c.width ?? 1500) / cr.w, (BOTTOM - 150) / cr.h);
  return {x: 960 - (cr.w * k) / 2, y: BOTTOM - cr.h * k, w: cr.w * k, h: cr.h * k};
};
export const chipText = (e: any) => {
  if (!String(e.amount ?? '').trim()) throw new Error('capchip 효과: amount(말하거나 화면에 보이는 금액 그대로)가 있어야 합니다');
  const head = [e.who, e.span].filter((s) => String(s ?? '').trim()).join(' · ');
  return {head, amount: String(e.amount)};
};
// 노란 박스 자막은 한 줄(결론 한 줄)·장마다 2번까지. 장 경계 = chapter·question 이벤트 t0. 글자 크기는 Wings.tsx Subs 와 같은 값
const SUB_PX: Record<string, number> = {hook: 84, intro: 62, body: 52, outro: 56};
export const yellowCheck = (subs: any[], events: any[], style = 'intro') => {
  const maxW = style === 'outro' ? 1640 : style === 'body' ? 1700 : 1760;
  const cuts = events.filter((e) => e.type === 'chapter' || e.type === 'question').map((e) => e.t0).sort((a, b) => a - b);
  const n: Record<number, number> = {};
  for (const s of subs) {
    if (s.box === undefined) continue;
    if (s.box !== 'yellow') throw new Error(`자막 box 는 'yellow' 만 됩니다: "${s.text}"`);
    if (em(s.text) * (SUB_PX[style] ?? 62) > maxW) throw new Error(`노란 박스 자막은 한 줄만 됩니다(${style}): "${s.text}" 를 결론 부분만 자르세요`);
    const k = cuts.filter((c) => c <= s.t0).length;
    if ((n[k] = (n[k] ?? 0) + 1) > 2) throw new Error(`노란 박스 자막이 한 장에 3번 이상입니다 (결론 한 줄만, 장마다 1~2번): "${s.text}"`);
  }
};
// 글자 정확성: 화면 글이 그 시각 ±3초 안에 실제로 말한 말(props.words, 타임라인 초 {w, s, e}) 또는 자막(props.subs)의 연속 조각인지. 띄어쓰기·문장부호만 무시
export const SAID_WIN = 3;
export const norm = (s: string) => String(s ?? '').replace(/[\s.,!?·~'"“”‘’()\[\]\-…:;]/g, '');
export const said = (text: string, t: number, words: {w: string; s: number; e: number}[]) =>
  norm(words.filter((w) => w.e >= t - SAID_WIN && w.s <= t + SAID_WIN).sort((a, b) => a.s - b.s).map((w) => w.w).join('')).includes(norm(text));
// 받아쓰기 오류(예: "후반"→"후밤", "두 달도"→"두 달치")를 편집자가 자막에서 고친 경우: 그 시각 ±3초 자막(이어 붙임)의 연속 조각이어도 통과
const inSubs = (text: string, t: number, subs: {t0: number; t1: number; text: string}[]) =>
  norm(subs.filter((x) => x.t1 >= t - SAID_WIN && x.t0 <= t + SAID_WIN).sort((a, b) => a.t0 - b.t0).map((x) => x.text).join('')).includes(norm(text));
// myth(오해 칩·정답 글)와 capchip(who·span·amount 각각)을 검사. 라벨('흔한 오해')·lead('핵심은')는 편집 글이라 제외. capchip src:'screen' = 화면 글을 옮김 → 제외
export const wordsCheck = (events: any[], words?: {w: string; s: number; e: number}[], subs: {t0: number; t1: number; text: string}[] = []) => {
  const need: [string, number, string][] = [];
  for (const e of events) {
    if (e.type === 'myth') {
      for (const it of e.items ?? []) need.push([it.text, it.t, 'myth 오해 칩']);
      if (e.answer) need.push([e.answer.text, e.answer.t, 'myth 정답']);
    } else if (e.type === 'capchip' && e.src !== 'screen') {
      for (const k of ['who', 'span', 'amount']) if (String(e[k] ?? '').trim()) need.push([e[k], e.t ?? e.t0, `capchip ${k}`]);
    }
  }
  if (!need.length) return;
  if (!Array.isArray(words) || !words.length) throw new Error('myth·capchip 효과: 글자 검사에 props.words(받아쓰기 단어, 타임라인 초 {w, s, e})가 필요합니다. 화면 글을 옮긴 capchip 은 src:"screen"');
  for (const [text, t, what] of need)
    if (!said(text, t, words) && !inSubs(text, t, subs)) throw new Error(`${what} "${text}" 는 ${t.toFixed(2)}초 ±${SAID_WIN}초 안에 실제로 말한 말이 아닙니다. 받아쓰기·자막에서 그대로 잘라 쓰세요 (띄어쓰기·문장부호만 무시)`);
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', INK = '#1d2433', RED = '#E5202B', GREEN = '#0E5C3A', YEL = '#FFD400';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (x: number) => eo(Math.max(0, Math.min(1, x)));
const useT = () => useCurrentFrame() / useVideoConfig().fps;

// DT-82: 머리 옆(기본 오른쪽 위)에 '흔한 오해' 라벨 + 오해 칩이 말할 때마다 붙고, 부정하는 말에 빨간 줄, 정답을 말하면 같은 자리에 정답 칩
export const Myth: React.FC<{e: Ev}> = ({e}) => {
  const t = useT();
  mythCheck(e);
  if (t < e.t0 || t >= e.t1) return null;
  const s = mythState(e, t), right = e.side !== 'left';
  const fade = 1 - ez((t - (e.t1 - 0.25)) / 0.25);
  const side = {[right ? 'right' : 'left']: 80} as React.CSSProperties;
  const box: React.CSSProperties = {position: 'absolute', ...side, top: e.top ?? 170, display: 'flex', flexDirection: 'column',
    alignItems: right ? 'flex-end' : 'flex-start', gap: 18, fontFamily: F, opacity: fade};
  const a = e.answer;
  return (<>
    {s.out < 1 ? (
      <div style={{...box, opacity: fade * (1 - s.out), transform: `scale(${1 - 0.06 * s.out})`, transformOrigin: right ? 'right top' : 'left top'}}>
        <div style={{opacity: ez(s.chips[0].in), background: 'rgba(8,18,40,.88)', color: '#fff', fontWeight: 800, fontSize: 34, letterSpacing: -0.5,
          padding: '6px 20px 8px', borderRadius: 999, boxShadow: '0 8px 20px rgba(0,0,0,.35)'}}>{e.label ?? '흔한 오해'}</div>
        {e.items.map((it: {text: string}, i: number) => {
          const c = s.chips[i], q = ez(c.in), x = ez(c.x);
          if (c.in <= 0) return null;
          const size = Math.min(60, Math.floor(MYTH_W / Math.max(0.5, em(it.text))));
          return (
            <div key={i} style={{...paperBg, position: 'relative', padding: '14px 30px 18px', borderRadius: 18, boxShadow: '0 16px 40px rgba(0,0,0,.4)',
              opacity: q, transform: `translateX(${(1 - q) * (right ? 40 : -40)}px) scale(${0.92 + 0.08 * q})`, transformOrigin: right ? 'right center' : 'left center'}}>
              <div style={{position: 'relative', fontWeight: 900, fontSize: size, color: INK, letterSpacing: -1.5, whiteSpace: 'nowrap'}}>
                {/* 글만 흐리게: 줄까지 같이 흐리면 빨강이 분홍(235,114,117)으로 보인다 (첫 렌더 측정) */}
                <span style={{opacity: 1 - 0.4 * x}}>{it.text}</span>
                {/* 빨간 취소선: 글 폭만큼 왼→오로 그어진다 */}
                <div style={{position: 'absolute', left: -8, right: -8, top: '54%', height: Math.max(8, size * 0.14), marginTop: -Math.max(4, size * 0.07),
                  background: RED, borderRadius: 6, transform: `scaleX(${x})`, transformOrigin: 'left center', boxShadow: '0 2px 6px rgba(0,0,0,.25)'}} />
              </div>
            </div>
          );
        })}
      </div>
    ) : null}
    {a && s.ans > 0 ? (() => {
      const q = ez(s.ans), lead = a.lead ?? '핵심은', size = Math.min(76, Math.floor((MYTH_W + 40) / Math.max(0.5, em(lead) + 0.5 + em(a.text))));
      return (
        <div style={{...box}}>
          <div style={{background: '#fff', borderRadius: 20, padding: '16px 36px 22px', boxShadow: '0 20px 50px rgba(0,0,0,.45)', border: `5px solid ${RED}`,
            whiteSpace: 'nowrap', fontWeight: 900, fontSize: size, letterSpacing: -1.5, color: INK, opacity: q,
            transform: `scale(${1.12 - 0.12 * q})`, transformOrigin: right ? 'right top' : 'left top'}}>
            {lead ? <span style={{fontWeight: 800, fontSize: size * 0.72, marginRight: size * 0.3}}>{lead}</span> : null}
            <span style={{color: RED}}>{a.text}</span>
          </div>
        </div>
      );
    })() : null}
  </>);
};

// DT-81: 같은 시각에 떠 있는 capture 카드 왼쪽 위 모서리에 걸치는 '누구 · 기간 → 금액' 한 줄 칩 (capture 에 tag 가 있으면 오른쪽 위)
export const CapChip: React.FC<{e: Ev}> = ({e}) => {
  const t = useT();
  const cap = e._cap;
  if (!cap) throw new Error('capchip 효과: 같은 시각(t0)에 떠 있는 capture 이벤트가 없습니다');
  const {head, amount} = chipText(e);
  if (t < e.t0 || t >= e.t1 || t < cap.t0 || t >= cap.t1) return null;
  const r = capRect(cap), maxW = r.w + 24 - 52;
  const ems = (head ? em(head) + 1.3 : 0) + em(amount) * 1.1;
  const size = Math.min(44, Math.floor(maxW / Math.max(0.5, ems)));
  if (size < 24) throw new Error(`capchip 효과: "${head} → ${amount}" 가 카드 폭에 안 들어갑니다. 줄이세요`);
  const lift = (cap.marks ?? []).filter((m: any) => m.k === 'lift').map((m: any) => m.t ?? cap.t0);
  const q = ez((t - (e.t ?? Math.max(e.t0, cap.t0) + 0.25)) / 0.3) * (lift.length ? 1 - ez((t - Math.min(...lift)) / 0.2) : 1); // 줄 띄우기(lift) 중에는 숨김
  if (q <= 0) return null;
  const right = !!cap.tag;
  return (
    <div style={{position: 'absolute', [right ? 'right' : 'left']: right ? 1920 - (r.x + r.w + 12) : r.x - 12, top: r.y - size * 0.9,
      background: GREEN, color: '#fff', fontFamily: F, fontWeight: 900, fontSize: size, letterSpacing: -1, whiteSpace: 'nowrap',
      padding: `${size * 0.22}px ${size * 0.55}px ${size * 0.3}px`, borderRadius: 14, boxShadow: '0 12px 30px rgba(0,0,0,.45)',
      opacity: q, transform: `scale(${1.1 - 0.1 * q})`, transformOrigin: right ? 'right center' : 'left center'} as React.CSSProperties}>
      {head ? <>{head}<span style={{margin: `0 ${size * 0.3}px`, opacity: 0.85}}>→</span></> : null}
      <span style={{color: YEL, fontSize: size * 1.1}}>{amount}</span>
    </div>
  );
};
