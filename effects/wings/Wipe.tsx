/*
 * Wipe.tsx — 브랜드 색 곡면 와이프(wipe, DT-70): 질문·꼭지가 바뀌는 컷에서 왼쪽 아래 구석부터 진보라 → 연보라 원이 화면을 쓸어 덮고, 덮인 동안 컷이 지나간 뒤
 *   같은 구석에서 다음 장면이 원으로 열린다. 화면 위에 덮어 그리기만 한다(앞뒤 클립을 건드리지 않음 — 컷은 덮인 3프레임 동안 지나간다)
 * 근거: 9CiLGAzfjOM(한국 AI 인터뷰 채널) 같은 모양이 6번(19.79·22.79·37.54·40.57·84.75·87.79초 시작, 각 ≈16프레임), 40초 칸 바로 뒤가 보라 곡면 Q 카드.
 *       20초 칸 = 화면 전체 진보라(116,30,223) 위 연보라(161,78,244) 원, 중심 왼쪽 아래 구석 (0,1080)·반지름 ≈1400(아래 끝 x 1400, 위 끝 x ≈900 → 원과 맞음),
 *       85초 칸 = 연보라 반지름 ≈1860 + 왼쪽 아래 구석에 다음 장면(어두운 작은 원 ≈90). grid 칸 6배 ±12px (fx8/ref/dt70_pair.jpg).
 *       frame_diff area 를 원 3개 모형으로 맞춤(fx8/fit8_wipe.py, 6번 평균 RMSE): linear 0.056 (A 0.2초, B +0.133초, C +0.3초) < cubic-out 0.059 < sine-io 0.079 < cubic-io 0.103.
 *       정리: research/findings/2026-12-30_new_effects8.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 t0·t1(= t ∓ 0.25)·_cuts·_dur·_evs 를 붙인다:
 *  wipe {type:'wipe', t (컷 시각 — 클립 경계·카메라 즉시 전환·질문 카드 시작/끝, 1프레임 오차), color? (진한 색, 기본 '#741EDF'), light? (연한 색, 기본 '#A14EF4')}
 *       t−0.25 에 진한 원이 구석에서 출발(0.2초에 화면 끝까지, 일정 속도), t−0.117 에 연한 원, t+0.05 에 다음 장면 원이 열려 t+0.25 에 끝.
 * 검사(렌더를 멈춤): t 가 컷이 아님, 구간 처음·끝 0.25초 안(앞뒤 구간으로 넘어감), 색 꼴(#RRGGBB), 0.5초 안 다른 wipe·chapter·bumper·titlecard·flash.
 * 출력: React 요소(1920x1080). Wings 가 맨 위 층(자막·로고 위, 장 카드와 같은 층)에 그린다 — 덮인 동안 자막·로고도 가린다(레퍼런스와 같음).
 * 쓰는 때: 인터뷰에서 질문(꼭지)이 바뀌는 컷, 질문 카드가 나오는 순간. 한 편에 같은 모양·같은 색으로(채널 색을 정해 두고 바꾸지 않는다).
 * 안 쓰는 때: 같은 촬영분 안 컷(말 중간을 끊는다), 문장 중간, 한 꼭지 안에서 여러 번(주기적으로 쓰지 않는다 — 질문이 바뀔 때만).
 * 사용 예: {"type":"wipe","t":37.8}
 * 시험: node tests/test_wipe.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash} from './Inset';
import {Ev} from './Wings';

// ── 순수 함수 (tests/test_wipe.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// 원 3개의 시작(컷 기준 초)·길이. 진한 원 A 가 t−0.05 에 화면을 다 덮고, 다음 장면 C 는 t+0.05 에 열린다 → 컷 앞뒤 3프레임은 완전히 덮임
export const WIPE = {A: -0.25, B: -0.117, C: 0.05, D: 0.2, HALF: 0.25, R: Math.hypot(1920, 1080), COLOR: '#741EDF', LIGHT: '#A14EF4'};
export const WIPE_BUSY = ['wipe', 'chapter', 'bumper', 'titlecard', 'flash'];
export const wipeCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`wipe 효과: ${m}`); };
  if (typeof e.t !== 'number') no('t(컷 시각)가 있어야 합니다');
  for (const c of [e.color, e.light]) if (c !== undefined && !/^#[0-9a-fA-F]{6}$/.test(c)) no(`색 "${c}" 는 #RRGGBB 꼴`);
  if (e.t < WIPE.HALF || (e._dur !== undefined && e.t > e._dur - WIPE.HALF)) no('구간 처음·끝 0.25초 안에서는 못 씁니다(와이프가 앞뒤 구간으로 넘어감)');
  if (!(e._cuts ?? []).some((c: number) => Math.abs(c - e.t) <= 1 / 30 + 1e-6))
    no(`${e.t}초는 컷이 아닙니다. 와이프는 컷(클립 경계·카메라 즉시 전환·질문 카드 시작/끝)을 덮을 때만 씁니다`);
  clash({...e, t0: e.t - WIPE.HALF, t1: e.t + WIPE.HALF}, WIPE_BUSY, 'wipe');
};
// t 초의 세 원 반지름(왼쪽 아래 구석 (0,1080) 에서). 0 = 아직, R = 화면 다 덮음. 일정 속도(linear — 레퍼런스 맞추기 최선)
export const wipeRadii = (t: number, e: any) =>
  [WIPE.A, WIPE.B, WIPE.C].map((s) => WIPE.R * Math.min(1, Math.max(0, (t - e.t - s) / WIPE.D))) as [number, number, number];
// ── 순수 함수 끝 ──

export const Wipe: React.FC<{e: Ev}> = ({e}) => {
  wipeCheck(e);
  const t = useCurrentFrame() / useVideoConfig().fps;
  const [a, b, c] = wipeRadii(t, e);
  if (a <= 0 || c >= WIPE.R) return null;
  const R = (r: number) => r + 2; // 가장자리 반 화소 틈 없게
  // 다음 장면 원(C) 안은 뚫는다: 진한·연한 원을 C 밖에만 그린다(mask)
  const id = `wipe${Math.round(e.t * 1000)}`;
  return (
    <AbsoluteFill>
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <defs>
          <mask id={id}>
            <rect width={1920} height={1080} fill="white" />
            {c > 0 ? <circle cx={0} cy={1080} r={c} fill="black" /> : null}
          </mask>
        </defs>
        <g mask={`url(#${id})`}>
          <circle cx={0} cy={1080} r={R(a)} fill={e.color ?? WIPE.COLOR} />
          {b > 0 ? <circle cx={0} cy={1080} r={R(b)} fill={e.light ?? WIPE.LIGHT} /> : null}
        </g>
      </svg>
    </AbsoluteFill>
  );
};
