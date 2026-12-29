/*
 * FactCheck.tsx — 흑백 반론 구간(factcheck, DT-59): 성과를 말한 뒤 숨은 비용·위험을 짚는 구간만 화면(영상)을 흑백으로 + 오른쪽 위 'FACT CHECK' 배지,
 *                 선택으로 양옆 아래에 '처음 / 지금' 숫자 한 쌍
 * 근거: ibKYbTFYx8Y 65~90초. grid 칸 채도(|R−B| 평균): 65초 40.7 → 70·75·80·85초 0.3~0.6(완전 흑백) → 90초 43.3(컬러). 자막은 흑백 구간에도 그대로.
 *       오른쪽 위 어두운 알약 ≈455x50 at (1395,90) '짚고 갈 것 · FACT CHECK'(글자 ≈26). 75초: 왼쪽 아래 'initial budget' 검은 띠 + '$200', 오른쪽 아래 'current ad spend' + '$30,000'(숫자 높이 ≈150).
 *       frame_diff(30fps): 흑백 시작 68.23초 = 컷(면적 0.78, 2프레임) = "짚고"(67.98) +0.25초, 컬러 복귀 85.43초 = 컷(0.74) = "한국이라면"(85.20) +0.23초,
 *       숫자 한 쌍은 74.00초 한 프레임에 같이(면적 0.174) = "메타"(74.10) −0.10초. 흑백 전환·숫자 모두 페이드 없이 한 프레임.
 *       정리: D:/video-lab-work/night1229/fx5/new_effects5.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  factcheck {type:'factcheck', t0 (흑백 시작 — 컷이나 반론 첫 단어), t1 (컬러 복귀), label? (배지 앞 말, 말한 말. 없으면 'FACT CHECK' 만),
 *             pair?: {t, a: {label, value}, b: {label, value}} (처음/지금 숫자. label·value 모두 t ±3초 안 말한 말)}
 * 검사(렌더를 멈춤): 2~40초, label·pair 글이 말한 말이 아님, pair.t 범위, 숫자 글이 64px 로도 칸(820px)에 안 들어감,
 *   같은 시간 화면 전체를 덮는 효과(흑백이 안 보임)·오른쪽 위(pip·brand·step·timecall)·아래 줄(pair 가 있을 때 sumtype·typed·ifthen·scorebar·teaser).
 * 출력: React 요소(1920x1080). 흑백은 이 층 아래(영상·가림·얼굴 원·ORDER 에서 앞에 그린 효과)에만 걸리고 자막·로고·뒤 효과는 컬러 그대로.
 * 쓰는 때: 정보형·인터뷰에서 "그런데 짚고 갈 게 있습니다"처럼 성과 뒤 광고비·구독료·들인 시간·위험을 짚는 구간 한 번 5~20초. t0·t1 은 컷에 맞추면 전환이 자연스럽다(레퍼런스).
 * 안 쓰는 때: 반론이 아닌 일반 정보, 한 편에 여러 번(흑백의 뜻이 약해짐), 화면 녹화로 색을 봐야 하는 실습(색 정보가 사라짐).
 * 사용 예: {"type":"factcheck","t0":68.2,"t1":85.4,"label":"짚고 갈 게","pair":{"t":74.0,"a":{"label":"처음","value":"200달러"},"b":{"label":"지금 광고비","value":"4,200만 원"}}}
 * 시험: node tests/test_factcheck.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash} from './Inset';
import {saidNear, textW} from './Width';
import {Ev, outline} from './Wings';

// ── 순수 함수 (tests/test_factcheck.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const FACT = {BADGE: {right: 50, top: 96, h: 50, size: 26}, M: 60, COLW: 820, VAL: [120, 64], LAB: 34, BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>};
export const FACT_COVER = ['quad', 'define', 'canvas', 'blurfill', 'split', 'titlecard', 'bumper', 'chapter', 'rank', 'toolmap', 'tier', 'factcheck', 'pip', 'brand', 'step', 'timecall'];
export const FACT_LOW = ['sumtype', 'typed', 'ifthen', 'scorebar', 'teaser', 'income', 'bigtype', 'hookline'];
export const factLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`factcheck 효과: ${m}`); };
  const say = (s: string, a: number, b: number) => { if (!saidNear(s, a, b, e._words)) no(`"${s}" 는 ${a}~${b}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 말 그대로 씁니다`); };
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 40)) no('2~40초만');
  if (e.label) say(e.label, e.t0, e.t0);
  const badge = e.label ? `${e.label} · FACT CHECK` : 'FACT CHECK';
  if (textW(badge, FACT.BADGE.size) > 600) no(`label "${e.label}" 이 깁니다(배지 600px)`);
  let pair: any = null;
  if (e.pair) {
    const q = e.pair;
    if (!(q.t >= e.t0 && q.t <= e.t1 - 1)) no('pair.t 는 t0 ~ t1-1');
    const sides = [q.a, q.b].map((s: any, i: number) => {
      if (!String(s?.value ?? '').trim() || !String(s?.label ?? '').trim()) no('pair 의 a·b 마다 label·value');
      say(s.label, q.t, q.t); say(s.value, q.t, q.t);
      let size = 0;
      for (let z = FACT.VAL[0]; z >= FACT.VAL[1] && !size; z -= 2) if (textW(s.value, z) <= FACT.COLW) size = z;
      if (!size || textW(s.label, FACT.LAB) > FACT.COLW) no(`"${s.label} ${s.value}" 이 칸(${FACT.COLW}px)에 안 들어갑니다`);
      return {...s, size, left: i === 0};
    });
    const size = Math.min(sides[0].size, sides[1].size); // 두 숫자는 같은 크기로(크기 차이가 금액 차이처럼 보이지 않게)
    const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
    const bottom = 1080 - (FACT.BOTTOM[e._style] ?? FACT.BOTTOM.intro) - lift;
    pair = {sides, size, top: bottom - size * 1.05 - FACT.LAB * 1.5 - 10};
  }
  clash(e, (ty) => FACT_COVER.includes(ty) || (!!pair && FACT_LOW.includes(ty)), 'factcheck');
  return {badge, pair};
};
// 흑백·배지·숫자는 한 프레임에 켜고 끈다(레퍼런스: 컷에서 한 프레임). 반환 = 켜짐 여부
export const factOn = (t: number, e: any) => t >= e.t0 && t < e.t1;
// ── 순수 함수 끝 ──

const F = 'Pretendard';

export const FactCheck: React.FC<{e: Ev}> = ({e}) => {
  const L = factLayout(e);
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  if (!factOn(t, e)) return null;
  const showPair = L.pair && t >= e.pair.t;
  return (
    <AbsoluteFill style={{fontFamily: F}}>
      {/* 이 층 아래(영상·앞 효과)만 흑백 */}
      <AbsoluteFill style={{backdropFilter: 'grayscale(1)', WebkitBackdropFilter: 'grayscale(1)'}} />
      <div style={{position: 'absolute', right: FACT.BADGE.right, top: FACT.BADGE.top, height: FACT.BADGE.h, padding: '0 26px', borderRadius: FACT.BADGE.h / 2, boxSizing: 'border-box',
        display: 'flex', alignItems: 'center', gap: 10, background: 'rgba(18,18,18,.9)', boxShadow: '0 0 0 2px rgba(255,255,255,.18)', fontWeight: 800, fontSize: FACT.BADGE.size, color: '#fff', whiteSpace: 'nowrap'}}>
        <span style={{width: 12, height: 12, borderRadius: 6, background: '#ff4d4d'}} />{L.badge}
      </div>
      {showPair ? L.pair.sides.map((s: any, i: number) => (
        <div key={i} style={{position: 'absolute', top: L.pair.top, ...(s.left ? {left: FACT.M} : {right: FACT.M}), display: 'flex', flexDirection: 'column', alignItems: s.left ? 'flex-start' : 'flex-end'}}>
          <div style={{padding: '4px 18px 6px', background: '#111', color: '#fff', fontWeight: 700, fontSize: FACT.LAB, whiteSpace: 'nowrap'}}>{s.label}</div>
          <div style={{fontWeight: 900, fontSize: L.pair.size, lineHeight: 1.05, color: '#fff', whiteSpace: 'nowrap', letterSpacing: -2, textShadow: `${outline(5, '#111')}, 0 8px 24px rgba(0,0,0,.5)`}}>{s.value}</div>
        </div>
      )) : null}
    </AbsoluteFill>
  );
};
