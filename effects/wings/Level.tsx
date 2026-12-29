/*
 * Level.tsx — 학습자 수준 배지(level, DT-117): 강의 첫머리 몇 초 동안 왼쪽 위(로고 밑)에 '초급자용' 같은 대상 수준 배지 + 한 줄 설명
 * 근거: AH1aF43iz0Y 5·10초(정면 인물, 왼쪽 위 어두운 둥근 판 ≈320x80 at (110,100) 안 초록 굵은 글 '초급자용'(글자 높이 ≈50) + 학사모 그림,
 *       그 아래 어두운 알약 ≈220x40 '기본 기능 설명 중심'. 0초 칸에는 없고 15초 칸에는 없다. grid 칸 6배 ±12px).
 *       frame_diff(30fps): 1.74초·3.64초에 면적 2.0% 한 프레임 변화(둘 중 하나가 배지 등장 — 자막 바뀜과 못 가림), 11.41~11.48초 2프레임 2.2~2.7% (사라짐 추정)
 *       → 페이드가 아니라 컷에 가깝다(Gemini 는 "페이드 인"). 정리: research/findings/2026-12-29_new_effects4.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  level {type:'level', t0, t1 (2~10초), text ('입문자용'·'초급자용'·'중급자용'·'고급자용'·'실무자용' 중 하나), sub? (한 줄 설명, 말한 말, 22자 안)}
 * 검사(렌더를 멈춤): 2~10초, text 가 정해진 다섯 말이 아님, sub 가 t0-3~t1+3초 안 말이 아님·넘침, 같은 시간 왼쪽 위·옆 패널·화면 덮는 효과.
 * 출력: React 요소(1920x1080) — 왼쪽 40, 위 160(로고 밑 태그 아래, pip side:left 와 같은 높이). 색: 입문·초급 초록, 중급 파랑, 고급·실무 주황.
 * 쓰는 때: 강의 영상 첫 30초 안, 누구를 위한 강의인지 말할 때 한 번 3~6초.
 * 안 쓰는 때: 인터뷰(대상 수준이 없음), 한 편에 두 번 넘게, 강의 내용과 다른 수준(제목·소개와 맞출 것).
 * 사용 예: {"type":"level","t0":4.8,"t1":10.5,"text":"초급자용","sub":"기본 기능 설명 중심"}
 * 시험: node tests/test_level.mjs
 */
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clash} from './Inset';
import {saidNear, textW} from './Width';
import {SIDE_BUSY} from './Cycle';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_level.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx·Cycle.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const LEVEL = {X: 40, Y: 160, TEXT: 58, SUB: [26, 20], SUBW: 560, IN: 0.067,
  COLOR: {'입문자용': '#2BE38B', '초급자용': '#2BE38B', '중급자용': '#4DA3FF', '고급자용': '#FF8A3D', '실무자용': '#FF8A3D'} as Record<string, string>};
// 왼쪽 위를 쓰는 효과 + 옆 패널·화면 덮는 효과
export const LEVEL_BUSY = [...SIDE_BUSY, 'title', 'brand', 'step', 'timecall', 'badge', 'level'];
export const levelLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`level 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 10)) no('2~10초만');
  const color = LEVEL.COLOR[e.text];
  if (!color) no(`text 는 ${Object.keys(LEVEL.COLOR).join('·')} 중 하나 (수준 말고 다른 말을 지어 넣지 않는다)`);
  let sub = 0;
  if (e.sub) {
    if ([...String(e.sub)].length > 22) no('sub 는 22자 안');
    for (let z = LEVEL.SUB[0]; z >= LEVEL.SUB[1] && !sub; z--) if (textW(e.sub, z) <= LEVEL.SUBW) sub = z;
    if (!sub) no(`sub "${e.sub}" 이 한 줄(${LEVEL.SUBW}px)에 안 들어갑니다`);
    if (!saidNear(e.sub, e.t0, e.t1, e._words)) no(`"${e.sub}" 는 ${e.t0}~${e.t1}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 받아쓰기에서 그대로 잘라 쓰세요`);
  }
  clash(e, (ty) => LEVEL_BUSY.includes(ty) && !(ty === 'pip' && !(e._evs ?? []).some((o: any) => o.type === 'pip' && o.side === 'left')), 'level');
  return {color, sub};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard';

// 학사모: 마름모 판 + 술
const Cap: React.FC<{color: string}> = ({color}) => (
  <svg width={48} height={40} viewBox="0 0 48 40" fill="none" stroke={color} strokeWidth={3.5} strokeLinejoin="round" strokeLinecap="round">
    <path d="M2 14 L24 4 L46 14 L24 24 Z" /><path d="M11 18 V28 C17 34 31 34 37 28 V18" /><path d="M42 16 V27" />
  </svg>
);

export const Level: React.FC<{e: Ev}> = ({e}) => {
  const L = levelLayout(e);
  const {p} = useInOut(e.t0, e.t1, LEVEL.IN, LEVEL.IN);
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: p}}>
      <div style={{position: 'absolute', left: LEVEL.X, top: LEVEL.Y, display: 'flex', alignItems: 'center', gap: 16, padding: '8px 24px 12px', borderRadius: 16,
        background: 'rgba(12,18,20,.86)', boxShadow: '0 8px 22px rgba(0,0,0,.3)', fontWeight: 900, fontSize: LEVEL.TEXT, color: L.color, letterSpacing: -1, whiteSpace: 'nowrap'}}>
        {e.text}<Cap color={L.color} />
      </div>
      {e.sub ? <div style={{position: 'absolute', left: LEVEL.X + 8, top: LEVEL.Y + LEVEL.TEXT * 1.3 + 30, padding: '5px 16px 7px', borderRadius: 20, background: 'rgba(12,18,20,.78)',
        fontWeight: 700, fontSize: L.sub, color: '#e4e8ec', whiteSpace: 'nowrap'}}>{e.sub}</div> : null}
    </AbsoluteFill>
  );
};
