/*
 * Inset.tsx — 결과물을 말하는 사람과 같이 보여 주는 창 2종: 오른쪽 위 결과물 재생창(pip, DT-112) · 2x2 결과물 4분할 + 가운데 얼굴 원(quad, DT-142)
 * 근거: -YnlVYfoamI 5~15초(출연자 정면, 오른쪽 위 ≈683x374 창에 B롤 재생. 화면 확인. 창 안 컷마다 프레임 변화 면적 0.10~0.11 = 창 넓이,
 *       평균 밝기가 4.37~5.33초·15.0~16.0초에 31프레임(1.0초) 동안 변함 = 등장(천천히 시작)·퇴장(처음 빠르게) ≈1초 → 4.1절 곡선)
 *       / bqNiyRe1gaY 0~19초(하늘색 바탕 2x2 ≈897x487 칸, 사이 ≈40, 가운데 지름 ≈290 얼굴 원. 화면 확인, 0초부터 컷으로 시작)
 *       · yo73CZEj4LY 30.4~40.3초(현장 4앵글 4분할, 들어가고 나갈 때 한 프레임 컷 — frame_diff 면적 0.78). 정리: research/findings/2026-12-29_new_effects3.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs(같은 섹션 효과 전부)·_clips(인물 영상 클립)를 붙인다:
 *  pip  {type:'pip', t0, t1 (2~20초), src ("result.mp4" 또는 이미지), w, h (원본 크기), srcStart? (영상 시작 초),
 *        label? (창 아래 한 줄, 말한 말 그대로), side?:'right'(기본)|'left', face?: {x, y, r} (인물 얼굴 가운데·반지름, 원본 px. 기본 960,380,200)}
 *        가로 결과물은 672x378, 세로는 높이 560. 오른쪽 위(위 96 = 성과 고지 아래) / 왼쪽은 로고 밑(위 160). 길이의 20%(최대 1초) 동안 나타나고(천천히 시작) 사라진다(처음 빠르게).
 *  quad {type:'quad', t0, t1 (2~20초), items: [{src, w, h, srcStart?, label?} x4], face?: {x, y, r} (가운데 원에 넣을 얼굴, 원본 px. 기본 960,400,260), bg? (바탕색)}
 *        화면 전체를 바탕색으로 덮고 16:9 칸 4개(로고 아래 112 ~ 자막 줄 위, 사이 32), 가운데에 인물 영상을 얼굴만 잘라 원으로. 들어가고 나갈 때 컷.
 * 검사(렌더를 멈춤): 시간 범위, src·w·h, label 이 t0-3~t1+3초 안 말(props.words)이 아님, label 24px 로도 한 줄 안 됨,
 *   pip 창이 얼굴 원(카메라 확대·이동 반영)을 덮음, 같은 시간 같은 자리 효과(pip: 오른쪽 위·옆 패널류 / quad: 질문 바·성과 고지·가림 말고 전부), quad 는 body(화면 녹화 강의) 금지.
 * 출력: React 요소(1920x1080). 설정: 위 필드뿐, 크기·색은 이 파일 상수.
 * 쓰는 때: pip = 출연자가 자기 결과물(쇼츠·광고 영상·사이트)을 말하는 동안 얼굴을 보이며 결과를 같이(한 편 2~4번, 2~10초).
 *          quad = "이렇게 4개를 만들었어요"처럼 결과물 여러 개를 한꺼번에, 또는 현장 4앵글(한 편 1번, 5~15초).
 * 안 쓰는 때: 결과물이 화면을 다 차지해야 읽히는 글·표(→ canvas·capture), 결과물 1~2개를 크게(→ split), 이미지 한 장 증거(→ capture), 화면 녹화 강의(body: 얼굴 원이 이미 있다).
 * 사용 예: {"type":"pip","t0":12.4,"t1":18,"src":"short1.mp4","w":1080,"h":1920,"label":"직접 만든 쇼츠"}
 *          {"type":"quad","t0":40,"t1":52,"items":[{"src":"a.mp4","w":1920,"h":1080},{"src":"b.mp4","w":1920,"h":1080},{"src":"c.png","w":1600,"h":900},{"src":"d.mp4","w":1080,"h":1920}],"face":{"x":935,"y":355,"r":200}}
 * 시험: node tests/test_inset.mjs (아래 순수 함수 블록 + Width.tsx), 정지 화면: D:/video-lab-work/night1229/fx3/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {saidNear, textW} from './Width';
import {Cam, camAt, Clip, Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_inset.mjs 가 이 블록만 잘라 Width.tsx 와 합쳐 실행한다: React·JSX 금지) ──
// 같은 시간(0.05초 넘게 겹침)에 같은 자리를 쓰는 효과가 있으면 멈춘다. types = 막을 효과 목록 또는 판정 함수. 자기 자신(type·t0·t1 같음)은 뺀다
export const clash = (e: any, types: string[] | ((ty: string) => boolean), what: string) => {
  const hit = (ty: string) => (typeof types === 'function' ? types(ty) : types.includes(ty));
  // t0·t1 이 없으면 구간 전체 (가림 redact 는 시각을 빼면 전체 — Wings derive. 다른 효과는 _evs 에 시각 없이 오지 않는다)
  const o = (e._evs ?? []).find((x: any) => !(x.type === e.type && x.t0 === e.t0 && x.t1 === e.t1) && hit(x.type) && Math.min(x.t1 ?? 1e9, e.t1) - Math.max(x.t0 ?? -1e9, e.t0) > 0.05);
  if (o) throw new Error(`${what} 효과: 같은 시간에 ${o.type}(${o.t0 ?? '처음'}~${o.t1 ?? '끝'}) 이 같은 자리에 있습니다. 시간을 나누세요`);
};
// f 프레임에 켜진 가림(redact). Wings Redact 와 같은 프레임 판정(Math.round, 양 끝 포함), 시각이 없으면 구간 전체
export const redactsOn = (evs: any[] | undefined, f: number, fps: number) =>
  (evs ?? []).filter((x: any) => x.type === 'redact' && f >= Math.round((x.t0 ?? -1e9) * fps) && f <= Math.round((x.t1 ?? 1e9) * fps));
// 화면 좌표(카메라 적용). Wings.toScreen 과 같은 식 (이 블록은 Wings 를 못 부른다)
const scr = (c: {s: number; x: number; y: number}, px: number, py: number) => ({X: (px - c.x) * c.s + 960, Y: (py - c.y) * c.s + 540});
const circleHitsRect = (cx: number, cy: number, r: number, x: number, y: number, w: number, h: number) =>
  Math.hypot(Math.max(x - cx, 0, cx - (x + w)), Math.max(y - cy, 0, cy - (y + h))) < r;
const said = (what: string, text: string, t0: number, t1: number, words: any) => {
  if (!saidNear(text, t0, t1, words)) throw new Error(`${what} 효과: "${text}" 는 ${t0}~${t1}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 받아쓰기에서 그대로 잘라 쓰세요`);
};
const media = (what: string, m: any) => {
  if (!String(m?.src ?? '').trim()) throw new Error(`${what} 효과: src(public 안 영상·이미지 파일)가 있어야 합니다`);
  if (!(m.w > 0 && m.h > 0)) throw new Error(`${what} 효과: w·h(원본 크기 px)가 있어야 합니다`);
};

// pip: 레퍼런스 창 ≈683x374(오른쪽 50, 위 48) → 16:9 672x378. 위는 성과 고지(y 34~72) 밑 96, 왼쪽은 로고(≈100)·로고 밑 태그(≈145) 밑 160
export const PIP = {W: 672, H: 378, VH: 560, M: 50, T: 96, TL: 160, LABEL: [34, 24], FADE: 1.0, FACE: {x: 960, y: 380, r: 200}};
export const PIP_BUSY = ['brand', 'step', 'timecall', 'myth', 'badge', 'stack', 'checklist', 'countlist', 'digits', 'bars', 'growth', 'table', 'compare', 'flow', 'chips',
  'panel', 'numswap', 'promptcard', 'pricetag', 'define', 'punch', 'yearroll', 'quad', 'burst', 'pip', 'canvas', 'split', 'blurfill', 'capture', 'proof', 'counter', 'gift', 'cta', 'scan']; // dict(오른쪽 아래 사전 카드)·teaser(아래 띠)는 같이 써도 된다 (정지 화면 combo_pip_dict·combo_teaser_pip)
// 창이 차지하는 상자(테두리 4px·아래 라벨 알약 포함). dict·teaser 가 같은 시간 pip 을 피하는 데 쓴다
export const pipBox = (e: any) => {
  const tall = e.h > e.w, h = tall ? PIP.VH : PIP.H, w = tall ? (PIP.VH * e.w) / e.h : PIP.W, left = e.side === 'left';
  return {x: (left ? PIP.M : 1920 - PIP.M - w) - 4, y: (left ? PIP.TL : PIP.T) - 4, w: w + 8, h: h + (e.label ? 4 + 0.3 * PIP.LABEL[0] + 14 : 8)};
};
// 같은 시간 pip 창과 상자 b 가 margin 안으로 겹치면 그 pip 을 돌려준다
export const pipOver = (e: any, b: {x: number; y: number; w: number; h: number}, margin = 12) =>
  (e._evs ?? []).find((o: any) => o.type === 'pip' && Math.min(o.t1, e.t1) - Math.max(o.t0, e.t0) > 0.05 && (() => {
    const a = pipBox(o);
    return a.x < b.x + b.w + margin && b.x < a.x + a.w + margin && a.y < b.y + b.h + margin && b.y < a.y + a.h + margin;
  })());
export const pipLayout = (e: any, cam: {s: number; x: number; y: number}) => {
  const no = (m: string): never => { throw new Error(`pip 효과: ${m}`); };
  media('pip', e);
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 20)) no('2~20초만');
  if (e.side !== undefined && e.side !== 'left' && e.side !== 'right') no('side 는 left·right');
  clash(e, PIP_BUSY, 'pip');
  const tall = e.h > e.w;
  const h = tall ? PIP.VH : PIP.H, w = tall ? (PIP.VH * e.w) / e.h : PIP.W;
  const left = e.side === 'left';
  const x = left ? PIP.M : 1920 - PIP.M - w, y = left ? PIP.TL : PIP.T;
  const fc = e.face ?? PIP.FACE, F = scr(cam, fc.x, fc.y);
  if (circleHitsRect(F.X, F.Y, fc.r * cam.s, x, y, w, h)) no(`창(${Math.round(x)},${y} ${Math.round(w)}x${h})이 얼굴 원(${Math.round(F.X)},${Math.round(F.Y)} 반지름 ${Math.round(fc.r * cam.s)})을 덮습니다. side 를 바꾸거나 카메라 확대 구간을 피하세요`);
  let label = 0;
  if (e.label) {
    said('pip', e.label, e.t0, e.t1, e._words);
    for (let z = PIP.LABEL[0]; z >= PIP.LABEL[1] && !label; z--) if (textW(e.label, z) <= w - 40) label = z;
    if (!label) no(`label "${e.label}" 이 ${PIP.LABEL[1]}px 로도 창 폭(${Math.round(w - 40)}px)에 안 들어갑니다`);
  }
  return {x, y, w, h, label, fade: Math.min(PIP.FADE, 0.2 * (e.t1 - e.t0))};
};
// 투명도: 레퍼런스 -YnlVYfoamI 평균 밝기로 잰 진행률(31프레임씩)에 맞춘 곡선. 등장 cubic-bezier(0,0,.5,.3) RMSE 0.008(직선 0.071),
// 퇴장 진행률 cubic-bezier(.15,0,0,.25) RMSE 0.012(직선 0.061, 첫 4프레임에 0.15 빠르게 빠진 뒤 거의 직선). 4.1절 · fx3/fit_pip_ref.json·fit_out.json
export const bez = (x1: number, y1: number, x2: number, y2: number) => (x: number) => {
  if (x <= 0 || x >= 1) return x <= 0 ? 0 : 1;
  const c = (a: number, b: number, u: number) => 3 * a * u * (1 - u) ** 2 + 3 * b * u * u * (1 - u) + u ** 3;
  let lo = 0, hi = 1;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (c(x1, x2, m) < x) lo = m; else hi = m; }
  return c(y1, y2, (lo + hi) / 2);
};
export const PIP_IN = bez(0, 0, 0.5, 0.3);
export const PIP_OUT = bez(0.15, 0, 0, 0.25);
export const pipFade = (t: number, t0: number, t1: number, fade: number) => Math.max(0, Math.min(1, PIP_IN((t - t0) / fade), 1 - PIP_OUT((t - (t1 - fade)) / fade)));

// quad: 칸 위 112(로고 아래), 아래 = 자막 줄 위(hook 두 줄 84px 은 745, 그 밖 840), 질문 바가 있으면 54 더 위. 칸 사이 32, 얼굴 원 지름 = 칸 높이 0.6 (레퍼런스 290/487)
export const QUAD = {T: 112, GAP: 32, BOTTOM: {hook: 745, intro: 840, outro: 840} as Record<string, number>, QBAR: 54, CIRCLE: 0.6, FACE: {x: 960, y: 400, r: 260}, BG: '#B6DCF1', LABEL: [30, 22]};
const QUAD_OK = ['qbar', 'disclaimer', 'redact', 'xfade'];
export const quadLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`quad 효과: ${m}`); };
  if (!Array.isArray(e.items) || e.items.length !== 4) no('items 는 4개 (1~2개면 split, 3개는 아직 없음)');
  e.items.forEach((m: any) => media('quad', m));
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 20)) no('2~20초만');
  if (e._style === 'body') no('body(화면 녹화 강의)에서는 쓰지 않습니다: 오른쪽 아래 얼굴 원과 겹칩니다 (→ split)');
  clash(e, (ty) => !QUAD_OK.includes(ty), 'quad');
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? QUAD.QBAR : 0;
  const B = (QUAD.BOTTOM[e._style] ?? QUAD.BOTTOM.intro) - lift;
  const h = (B - QUAD.T - QUAD.GAP) / 2, w = (h * 16) / 9;
  const xs = [960 - QUAD.GAP / 2 - w, 960 + QUAD.GAP / 2], ys = [QUAD.T, QUAD.T + h + QUAD.GAP];
  const panels = [0, 1, 2, 3].map((i) => ({x: xs[i % 2], y: ys[i >> 1], w, h}));
  const labels = e.items.map((m: any) => {
    if (!m.label) return 0;
    said('quad', m.label, e.t0, e.t1, e._words);
    for (let z = QUAD.LABEL[0]; z >= QUAD.LABEL[1]; z--) if (textW(m.label, z) <= w - 60) return z;
    return no(`칸 label "${m.label}" 이 ${QUAD.LABEL[1]}px 로도 칸 폭에 안 들어갑니다`);
  });
  const d = Math.round(h * QUAD.CIRCLE), fc = e.face ?? QUAD.FACE;
  return {panels, labels, circle: {cx: 960, cy: QUAD.T + h + QUAD.GAP / 2, d, k: d / (2 * fc.r), fc}};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', NAVY = 'rgba(8,18,40,.86)';
const isVid = (s: string) => /\.(mp4|mov|webm)$/i.test(s);

// 파일 하나(영상·이미지)를 상자에 맞춰. 영상은 효과 시작(t0)부터 srcStart 에서 재생
const Media: React.FC<{m: any; t0: number; t1: number; w: number; h: number; fit: 'cover' | 'contain'}> = ({m, t0, t1, w, h, fit}) => {
  const {fps} = useVideoConfig();
  const style: React.CSSProperties = {width: w, height: h, objectFit: fit, display: 'block'};
  return isVid(m.src) ? (
    <Sequence from={Math.round(t0 * fps)} durationInFrames={Math.max(1, Math.round((t1 - t0) * fps))} layout="none">
      <OffthreadVideo src={staticFile(m.src)} startFrom={Math.round((m.srcStart ?? 0) * fps)} muted style={style} />
    </Sequence>
  ) : <Img src={staticFile(m.src)} style={style} />;
};

// 인물 영상(클립 전체)을 그대로 다시 그린다. tf = 원본 1920x1080 층에 줄 transform (원 안 얼굴·돋보기용). 카메라는 부르는 쪽이 tf 에 넣는다
// evs = 부르는 효과의 _evs: 가림(redact)은 Wings 가 원본 영상 층에만 그리므로 다시 그린 영상 위에도 같은 자리(원본 px)에 덮는다
// shortcut: 컷 전환(xfade) 확대·디졸브(멈춘 앞 컷의 가림 포함)는 따라 하지 않는다. 확대 장면 안에서 쓰게 되면 Wings 의 zoomOf 를 같이 넘긴다
export const MainLayer: React.FC<{clips: Clip[]; tf: string; evs?: any[]}> = ({clips, tf, evs}) => {
  const {fps} = useVideoConfig();
  const f = useCurrentFrame();
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transform: tf, transformOrigin: '0 0'}}>
      {(clips ?? []).map((k, i) => {
        const from = Math.round(k.start * fps), to = Math.round((k.start + k.dur) * fps);
        return to <= from ? null : (
          <Sequence key={i} from={from} durationInFrames={to - from} layout="none">
            <OffthreadVideo src={staticFile(k.src)} startFrom={from + Math.round((k.srcStart - k.start) * fps)} muted style={{position: 'absolute', width: 1920, height: 1080}} />
          </Sequence>
        );
      })}
      {redactsOn(evs, f, fps).map((r, i) => <div key={`r${i}`} style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h, borderRadius: r.round ? '50%' : 8, background: 'rgb(110,110,110)'}} />)}
    </div>
  );
};

export const Pip: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const {t} = useInOut(e.t0, e.t1);
  const L = pipLayout(e, camAt(cams, e.t0));
  pipLayout(e, camAt(cams, (e.t0 + e.t1) / 2)); // 가운데 시각 카메라로도 얼굴을 덮지 않아야 (확대 키가 효과 중간에 있을 때)
  const o = pipFade(t, e.t0, e.t1, L.fade);
  return (
    <AbsoluteFill style={{opacity: o, fontFamily: F}}>
      <div style={{position: 'absolute', left: L.x, top: L.y, width: L.w, height: L.h, borderRadius: 14, overflow: 'hidden', background: '#111',
        boxShadow: '0 18px 44px rgba(0,0,0,.45)', outline: '4px solid rgba(255,255,255,.92)'}}>
        <Media m={e} t0={e.t0} t1={e.t1} w={L.w} h={L.h} fit="cover" />
      </div>
      {L.label ? <div style={{position: 'absolute', left: L.x, width: L.w, top: L.y + L.h - L.label * 0.7, display: 'flex', justifyContent: 'center'}}>
        <div style={{background: NAVY, color: '#fff', fontWeight: 800, fontSize: L.label, letterSpacing: -0.5, padding: '6px 20px 8px', borderRadius: 40, whiteSpace: 'nowrap',
          border: '2px solid rgba(255,255,255,.18)'}}>{e.label}</div>
      </div> : null}
    </AbsoluteFill>
  );
};

export const Quad: React.FC<{e: Ev}> = ({e}) => {
  const L = quadLayout(e);
  const {d, cx, cy, k, fc} = L.circle;
  return (
    <AbsoluteFill style={{background: e.bg ?? QUAD.BG, fontFamily: F}}>
      {L.panels.map((p, i) => {
        const m = e.items[i];
        return (
          <div key={i} style={{position: 'absolute', left: p.x, top: p.y, width: p.w, height: p.h, borderRadius: 16, overflow: 'hidden', background: '#0c0c0e', boxShadow: '0 10px 30px rgba(20,50,80,.25)'}}>
            <Media m={m} t0={e.t0} t1={e.t1} w={p.w} h={p.h} fit={m.h > m.w ? 'contain' : 'cover'} />
            {L.labels[i] ? <div style={{position: 'absolute', left: 18, bottom: 16, background: NAVY, color: '#fff', fontWeight: 800, fontSize: L.labels[i], padding: '4px 14px 6px',
              borderRadius: 10, whiteSpace: 'nowrap'}}>{m.label}</div> : null}
          </div>
        );
      })}
      <div style={{position: 'absolute', left: cx - d / 2, top: cy - d / 2, width: d, height: d, borderRadius: '50%', overflow: 'hidden', background: '#222',
        border: '6px solid #fff', boxSizing: 'border-box', boxShadow: '0 10px 30px rgba(0,0,0,.3)'}}>
        {/* 원 안: 원본 얼굴 가운데(fc)가 원 가운데, 반지름 r 이 원 반지름이 되게 k 배 */}
        <MainLayer clips={e._clips} evs={e._evs} tf={`translate(${d / 2 - 6 - fc.x * k}px, ${d / 2 - 6 - fc.y * k}px) scale(${k})`} />
      </div>
    </AbsoluteFill>
  );
};
