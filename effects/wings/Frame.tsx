/*
 * Frame.tsx — 장면 틀 씌우기(frame): 지금 컷의 인물 화면을 통째로 틀 안에 넣어 "이건 다른 때·다른 자료"라고 보인다. look 셋:
 *   'tv'    옛날 브라운관 TV 틀(DT-22, "예전 방식은…"),  'photo' 흰 여백 속 작은 액자(DT-24, 지난 영상·과거 모습),  'torn' 색 바탕 + 찢긴 흰 종이 테두리(DT-21, 따로 찍은 재연·강의 장면 삽입)
 * 근거(grid 칸 6배 + 100px 눈금 ±12px, fx7/ref/):
 *   tv    DZ1BDHw0_sU 30초 칸: 어두운 TV 몸체, 둥근 화면 ≈ x 140~1460·y 95~965, 오른쪽 x 1520~1900 조절판, 화면 속은 흐리고 바랜 색. 시작은 26.53~26.90초 깜빡임(밝기 10↔70 세 번) 뒤
 *         26.95~27.65초 밝아짐 — 어떤 곡선으로도 안 맞음(spring 0.266 · linear 0.368, 원자료 curves/ref_frame_tv_on.csv). 끝 33.08초 cubic-io 0.18초(0.065).
 *   photo TcFgMnoT96Q 95초 칸: 흰 바탕 가운데 ≈650x505 영상 액자(가는 테두리 + 그림자), 아래쪽 회색 번짐. 시작 90.30초·끝 98.80초 모두 한 프레임(step 0.062·0.003).
 *   torn  LyisEZn49SU 60·65초 칸: 파란 바탕(#3341D6 근처) 위 흰 찢긴 종이 가장자리, 영상 ≈ x 40~1880·y 40~1050. 시작 58.23초·끝 67.40초 한 프레임(step 0.026·0.010),
 *         65.10초 속 컷(면적 0.63)에도 틀은 그대로.
 *   정리: research/findings/2026-12-29_new_effects7.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_evs·_clips·_cuts 를 붙인다:
 *  frame {type:'frame', t0, t1 (1~20초), look: 'tv'|'photo'|'torn', color? (torn 바탕색, 기본 '#3341D6'), label? (틀 안 왼쪽 아래 작은 출처 표시 20자 안 — '출처 : 픽사'처럼, DT-22 레퍼런스)}
 *        t0·t1 은 컷이어야 한다(클립 경계·카메라 즉시 전환·xfade·구간 처음/끝, 1프레임 오차) — 레퍼런스 셋 다 컷에서 들어가고 나온다. 틀 안은 카메라가 적용된 인물 화면 그대로.
 *        깜빡임(tv 켜짐)은 따라 하지 않는다: 밝기가 1프레임마다 크게 뒤집혀 번쩍임 검사(check_flash)에 걸리고, 곡선으로도 안 맞았다.
 * 검사(렌더를 멈춤): body(얼굴 원 화면 녹화 — 틀이 얼굴 원을 덮음), look, label 20자 넘음, 1~20초, t0·t1 이 컷이 아님, 같은 시간 화면 전체 효과·원본 좌표 효과(틀 안으로 안 따라감)·가림(redact — 틀 안 화면은 가림 없이 다시 그린다).
 * 출력: React 요소(1920x1080). photo 동안 말 자막은 검은 글씨(Wings Subs onPaper).
 * 쓰는 때: 인터뷰에서 "예전엔 이렇게 했어요"(tv), 출연자의 지난 영상·옛 모습(photo), 따로 찍은 재연·강의 장면을 끼울 때(torn) 그 컷 동안 2~10초.
 * 안 쓰는 때: 지금 말하는 출연자 본 장면(틀이 '다른 때'로 읽힌다), 화면 녹화 강의(body), 가림이 필요한 장면, 한 편에 같은 look 을 서너 번 넘게(틀이 뜻을 잃는다).
 * 사용 예: {"type":"frame","t0":58.2,"t1":67.4,"look":"torn"} / {"type":"frame","t0":26.5,"t1":33.1,"look":"tv"}
 * 시험: node tests/test_frame.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash, MainLayer} from './Inset';
import {rnd} from './Width';
import {Cam, camAt, Ev} from './Wings';

// ── 순수 함수 (tests/test_frame.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// 틀 안 영상 자리(16:9 유지). tv 화면 1360x765, photo 768x432(가운데 위쪽 — 아래 자막 줄 830 보다 위), torn 1808x1017(둘레 색 바탕 ≈20 + 찢긴 종이 ≈20)
export const FRAME = {
  tv: {x: 100, y: 80, w: 1360, h: 765},
  photo: {x: 576, y: 230, w: 768, h: 432},
  torn: {x: 56, y: 40, w: 1808, h: 1017},
} as Record<string, {x: number; y: number; w: number; h: number}>;
export const FRAME_BUSY = ['frame', 'split', 'blurfill', 'quad', 'canvas', 'slide', 'tier', 'rank', 'toolmap', 'notify', 'define', 'punch', 'yearroll', 'promptcard', 'teaser',
  'callout', 'ring', 'krw', 'lens', 'click', 'pick', 'marker', 'box', 'scan', 'capture', 'capchip', 'keys', 'redact', 'burst', 'factcheck'];
export const frameCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`frame 효과: ${m}`); };
  if (e._style === 'body') no('body(화면 녹화)에서는 쓰지 않습니다 — 틀이 얼굴 원을 덮습니다');
  if (!FRAME[e.look]) no("look 은 'tv'·'photo'·'torn'");
  if (e.label !== undefined && [...String(e.label)].length > 20) no('label 은 20자 안');
  if (!(e.t1 - e.t0 >= 1 && e.t1 - e.t0 <= 20)) no('1~20초만');
  const onCut = (v: number) => (e._cuts ?? []).some((c: number) => Math.abs(c - v) <= 1 / 30 + 1e-6);
  for (const v of [e.t0, e.t1]) if (!onCut(v)) no(`${v}초는 컷이 아닙니다. 틀은 컷(클립 경계·카메라 즉시 전환·xfade·구간 처음/끝)에서만 씌우고 벗깁니다`);
  clash(e, FRAME_BUSY, 'frame');
  // 가림은 t0·t1 을 빼면 구간 전체(Wings derive) — clash 는 시각이 없는 것을 못 잡으므로 따로 본다. 틀 안 화면은 가림 없이 다시 그려 가린 곳이 드러난다
  const rd = (e._evs ?? []).find((x: any) => x.type === 'redact' && Math.min(x.t1 ?? 1e9, e.t1) - Math.max(x.t0 ?? -1e9, e.t0) > 0.05);
  if (rd) no('같은 시간에 가림(redact)이 있습니다 — 틀 안 화면은 가림 없이 다시 그려 가린 곳이 보입니다. 시간을 나누세요');
  return FRAME[e.look];
};
// 찢긴 종이 가장자리: 사각형 둘레를 step px 마다 안쪽·바깥으로 0~amp 흔든 점들(같은 seed 면 같은 모양). clip-path polygon 용 '%' 없는 px 목록
export const tornEdge = (w: number, h: number, step = 26, amp = 14, seed = 3) => {
  const pts: [number, number][] = [];
  const j = (i: number) => (rnd(seed + i) - 0.5) * amp;
  let i = 0;
  for (let x = 0; x < w; x += step) pts.push([x, amp / 2 + j(i++)]);
  for (let y = 0; y < h; y += step) pts.push([w - amp / 2 + j(i++), y]);
  for (let x = w; x > 0; x -= step) pts.push([x, h - amp / 2 + j(i++)]);
  for (let y = h; y > 0; y -= step) pts.push([amp / 2 + j(i++), y]);
  return pts;
};
// ── 순수 함수 끝 ──

export const Frame: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const R = frameCheck(e);
  const t = useCurrentFrame() / useVideoConfig().fps;
  if (t < e.t0 || t >= e.t1) return null; // 컷에서 한 프레임에 씌우고 벗긴다
  const c = camAt(cams, t), k = R.w / 1920;
  const inner = <MainLayer clips={e._clips} tf={`scale(${k}) translate(${960 - c.x * c.s}px, ${540 - c.y * c.s}px) scale(${c.s})`} />;
  // 출처 표시: 틀 안 왼쪽 아래(로고·성과 고지·자막 줄과 안 겹치는 자리)
  const label = e.label ? (
    <div style={{position: 'absolute', left: 40, bottom: 30, padding: '3px 12px 5px', borderRadius: 6, background: 'rgba(0,0,0,.55)', color: '#fff', fontSize: 24, fontWeight: 600, whiteSpace: 'nowrap', fontFamily: 'Pretendard'}}>{e.label}</div>
  ) : null;
  const box = (extra: React.CSSProperties, kids: React.ReactNode = inner) => (
    <div style={{position: 'absolute', left: R.x, top: R.y, width: R.w, height: R.h, overflow: 'hidden', background: '#000', ...extra}}>{kids}{label}</div>
  );
  if (e.look === 'tv') return (
    <AbsoluteFill style={{background: 'linear-gradient(160deg, #3b352e, #1d1a17 60%, #141210)'}}>
      {box({borderRadius: 70, boxShadow: '0 0 0 18px #0d0c0b, 0 0 0 26px #4a4239'}, (
        <>
          <div style={{position: 'absolute', inset: 0, filter: 'sepia(.35) saturate(.6) contrast(1.08) brightness(.92) blur(.6px)'}}>{inner}</div>
          {/* 주사선 + 둥근 화면 가장자리 어둡게 */}
          <div style={{position: 'absolute', inset: 0, backgroundImage: 'repeating-linear-gradient(0deg, rgba(0,0,0,.18) 0 2px, rgba(0,0,0,0) 2px 5px)'}} />
          <div style={{position: 'absolute', inset: 0, borderRadius: 70, boxShadow: 'inset 0 0 120px 30px rgba(0,0,0,.75)'}} />
        </>
      ))}
      {/* 오른쪽 조절판: 손잡이 둘 + 스피커 줄 */}
      <div style={{position: 'absolute', left: 1530, top: 110, width: 330, height: 760, borderRadius: 20, background: 'linear-gradient(180deg, #2a2621, #1b1815)', boxShadow: 'inset 0 0 0 3px #4a4239'}}>
        {[160, 330].map((y) => <div key={y} style={{position: 'absolute', left: 105, top: y - 60, width: 120, height: 120, borderRadius: '50%', background: 'radial-gradient(circle at 40% 35%, #6d645a, #2b2621 70%)', boxShadow: '0 4px 10px rgba(0,0,0,.6)'}} />)}
        <div style={{position: 'absolute', left: 50, right: 50, top: 470, height: 240, backgroundImage: 'repeating-linear-gradient(0deg, #0f0e0c 0 8px, #3a342d 8px 16px)', borderRadius: 10}} />
      </div>
    </AbsoluteFill>
  );
  if (e.look === 'photo') return (
    <AbsoluteFill style={{background: 'linear-gradient(180deg, #FBFAF6 0%, #FBFAF6 72%, #d9d8d4 100%)'}}>
      {box({outline: '10px solid #fff', boxShadow: '0 0 0 11px rgba(0,0,0,.18), 0 22px 50px rgba(0,0,0,.28)'})}
    </AbsoluteFill>
  );
  // torn: 색 바탕 + 영상보다 조금 큰 흰 종이(찢긴 가장자리) + 영상
  const P = 22, pts = tornEdge(R.w + 2 * P, R.h + 2 * P, 26, 18).map(([x, y]) => `${x.toFixed(1)}px ${y.toFixed(1)}px`).join(',');
  return (
    <AbsoluteFill style={{background: e.color ?? '#3341D6'}}>
      <div style={{position: 'absolute', left: R.x - P, top: R.y - P, width: R.w + 2 * P, height: R.h + 2 * P, background: '#fdfdfb', clipPath: `polygon(${pts})`}} />
      {box({})}
    </AbsoluteFill>
  );
};
