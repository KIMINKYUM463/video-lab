/*
 * Preview.tsx — 티저 '미리보기' 배지 + 본편까지 남은 초(preview, RC-15): 영상 맨 앞 하이라이트(티저) 내내 왼쪽 위(로고 밑)에 '미리보기' 배지를 두고,
 *   count 면 옆 원 안에 본편까지 남은 초를 1초마다 줄여 보이며 원 테두리도 남은 만큼 줄어든다. 본편 첫 컷(t1)에서 한 프레임에 사라진다
 * 근거: RC-15 '[미리보기]' 왼쪽 위 연두 테두리 배지 — 한국 인터뷰 채널 7곳(backlog_mining 36줄, 화면 확인). 남은 초 변형: 0-FUhQKe-eU 왼쪽 아래 'Conversation starts in' + 흰 원 안 숫자,
 *       grid 칸(5초 간격) 숫자 84·79·74·69·64(5~25초)·4(85초) = 5초에 5씩·80초에 80 줄어듦 → 실제 초(45~80초 칸은 흐려 ±1 못 가림). 0 이 되는 때 ≈ 89.2초 = 본편 컷(frame_diff 89.16초, 면적 0.78).
 *       85초 칸 4 = floor(89.16 − 85) → 버림. 원 테두리는 남은 비율만큼(칸마다 호가 짧아짐). 처음부터 있고 컷에서 사라짐(step). (fx8/ref/rc15_ring.jpg)
 *       정리: research/findings/2026-12-30_new_effects8.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_cuts·_evs 를 붙인다:
 *  preview {type:'preview', t0, t1 (3~90초, t1 = 본편이 시작하는 컷), text? (기본 '미리보기', 6자 안), count? (true 면 '본편까지' + 남은 초 원)}
 * 검사(렌더를 멈춤): hook(티저 구간)이 아님, 3~90초, text 6자, t1 이 컷이 아님(1프레임 오차), 같은 시간 왼쪽 위 효과(level·title·badge·pip left·laugh). 큰 글씨·카드처럼 화면을 덮는 효과는 배지 위에 그려진다(막지 않음).
 * 출력: React 요소(1920x1080) — 왼쪽 40, 위 160(로고·logoSub 아래, level 과 같은 자리).
 * 쓰는 때: 인터뷰 맨 앞 30~90초 하이라이트(hook 구간)에 한 번. 남은 초(count)는 티저가 40초 넘게 길 때 — "언제 본편이냐"를 덜어 준다(가설).
 * 안 쓰는 때: 티저 없는 영상, 본편(intro·body·outro), 티저가 아닌 요약 구간.
 * 사용 예: {"type":"preview","t0":0,"t1":42.5,"count":true}
 * 시험: node tests/test_preview.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash} from './Inset';
import {Ev} from './Wings';

// ── 순수 함수 (tests/test_preview.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const PREVIEW = {X: 40, Y: 160, TEXT: 40, LABEL: 30, NUM: 34, RING: 84, LIME: '#B6F23A', SHORT: 6}; // 글 크기는 1차 렌더(32·24·64)가 폰에서 작아 키움
// 티저 내내 떠 있으므로 같은 왼쪽 위 자리를 쓰는 것만 막는다(화면 덮는 효과는 그리는 순서상 배지 위에 그려진다)
export const PREVIEW_BUSY = ['level', 'title', 'badge', 'laugh', 'preview', 'pip'];
export const previewCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`preview 효과: ${m}`); };
  if (e._style !== 'hook') no('hook(맨 앞 티저) 구간에서만 씁니다');
  if (!(e.t1 - e.t0 >= 3 && e.t1 - e.t0 <= 90)) no('3~90초만');
  if (e.text !== undefined && (!String(e.text).trim() || [...String(e.text)].length > PREVIEW.SHORT)) no(`text 는 1~${PREVIEW.SHORT}자`);
  if (!(e._cuts ?? []).some((c: number) => Math.abs(c - e.t1) <= 1 / 30 + 1e-6)) no(`t1 ${e.t1}초는 컷이 아닙니다. 본편이 시작하는 컷(대개 구간 끝)에 맞추세요`);
  clash(e, (ty) => PREVIEW_BUSY.includes(ty) && !(ty === 'pip' && !(e._evs ?? []).some((o: any) => o.type === 'pip' && o.side === 'left')), 'preview');
};
// t 초의 남은 초(버림 — 레퍼런스 85초 칸 4 = floor(4.16))와 원 테두리 비율(남은 시간 / 전체)
export const previewLeft = (t: number, e: any) => ({n: Math.max(0, Math.floor(e.t1 - t + 1e-6)), k: Math.min(1, Math.max(0, (e.t1 - t) / (e.t1 - e.t0)))});
// ── 순수 함수 끝 ──

export const Preview: React.FC<{e: Ev}> = ({e}) => {
  previewCheck(e);
  const t = useCurrentFrame() / useVideoConfig().fps;
  if (t < e.t0 || t >= e.t1) return null; // 처음부터 있고 본편 컷에서 한 프레임에 사라진다
  const {n, k} = previewLeft(t, e), R = PREVIEW.RING / 2 - 4, C = 2 * Math.PI * R;
  return (
    <AbsoluteFill style={{fontFamily: 'Pretendard'}}>
      <div style={{position: 'absolute', left: PREVIEW.X, top: PREVIEW.Y, display: 'flex', alignItems: 'center', gap: 14}}>
        <div style={{padding: '6px 20px 9px', borderRadius: 12, border: `3px solid ${PREVIEW.LIME}`, background: 'rgba(8,18,40,.72)', color: '#fff',
          fontSize: PREVIEW.TEXT, fontWeight: 800, letterSpacing: -0.5, whiteSpace: 'nowrap', boxShadow: '0 6px 18px rgba(0,0,0,.35)'}}>{e.text ?? '미리보기'}</div>
        {e.count ? (
          <div style={{display: 'flex', alignItems: 'center', gap: 10, padding: '4px 6px 4px 16px', borderRadius: 40, background: 'rgba(8,18,40,.72)', boxShadow: '0 6px 18px rgba(0,0,0,.35)'}}>
            <div style={{color: '#fff', fontSize: PREVIEW.LABEL, fontWeight: 700, whiteSpace: 'nowrap'}}>본편까지</div>
            <div style={{position: 'relative', width: PREVIEW.RING, height: PREVIEW.RING}}>
              <svg width={PREVIEW.RING} height={PREVIEW.RING} style={{position: 'absolute', inset: 0, transform: 'rotate(-90deg)'}}>
                <circle cx={PREVIEW.RING / 2} cy={PREVIEW.RING / 2} r={R} fill="none" stroke="rgba(255,255,255,.22)" strokeWidth={6} />
                <circle cx={PREVIEW.RING / 2} cy={PREVIEW.RING / 2} r={R} fill="none" stroke="#fff" strokeWidth={6} strokeLinecap="round" strokeDasharray={`${C * k} ${C}`} />
              </svg>
              <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: PREVIEW.NUM, fontWeight: 800,
                fontVariantNumeric: 'tabular-nums'}}>{n}</div>
            </div>
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
