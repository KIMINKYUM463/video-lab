/*
 * Slide.tsx — 주제 슬라이드 + 말하는 사람 작은 창(slide, RC-11) · 사례 끝 '적용' 정리 카드(theme:'navy', DT-56)
 * 근거: _a_s53i1q9k 5·10·15초 칸(흰 슬라이드: 왼쪽 위 '인터뷰' 작은 알약 + 굵은 질문 제목 + ■ 글머리 줄이 하나씩 늘어남, 오른쪽 아래 ≈570x330 창에 말하는 사람 전체 화면).
 *       frame_diff(60fps): 줄은 한 프레임에 나온다(5.91초 면적 0.069, 7.34초 0.041 — 앞뒤 0). "알려준 척하면서"(4.44) +1.5초, "잘못된 정보"(6.30) +1.0초(짝은 추정 — 자막 바뀜과 못 가림).
 *       ibKYbTFYx8Y 85.43초 컷(면적 0.741)에 남색 모눈 화면 + 하늘색 '한국 적용' 제목, 86.90초 한 프레임에 첫 줄("월 구독에" 86.82 +0.08초), 93.83초 컷으로 끝.
 *       두 레퍼런스 모두 곡선 없음(컷·한 프레임). 정리: D:/video-lab-work/night1229/fx6/new_effects6.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs·_clips 를 붙인다:
 *  slide {type:'slide', t0, t1 (2~30초), title (한 줄, 64→44px), label? (제목 위 작은 알약, 10자 안), theme?:'light'(기본)|'navy',
 *         face? (기본 true = 오른쪽 아래 560x315 창에 인물 영상 — 카메라 그대로), items: [{text, t}] (0~5줄, text 는 t ±3초 안 말한 말, t 에 한 프레임에 나옴)}
 *        들어가고 나갈 때 컷(한 프레임). 흰 슬라이드 동안 말 자막은 검은 글씨(Wings Subs onPaper).
 * 검사(렌더를 멈춤): body(→ facecam big), 2~30초, title 없음·한 줄 안 됨, label 10자 넘음, items 5줄 넘음·말한 말 아님·t 범위·순서, 줄이 두 줄 넘침, 줄이 자막 줄까지 넘침,
 *   같은 시간 다른 효과(질문 바·고지·가림·xfade 말고 전부 — 화면 전체).
 * 출력: React 요소(1920x1080).
 * 쓰는 때: 강의·인터뷰에서 질문/주제를 바꾸며 핵심 근거 2~4줄을 쌓을 때 5~15초(light). 해외·남의 사례 뒤 "그럼 우리는?" 적용점을 말할 때(navy, face:false).
 * 안 쓰는 때: 줄을 말하지 않고 편집자가 지어낸 요약, 표·숫자 비교(→ table·compare), 할 일 체크(→ checklist), 화면 녹화 강의(body).
 * 사용 예: {"type":"slide","t0":3.9,"t1":12.3,"label":"인터뷰","title":"왜 공짜로 알려주나","items":[{"text":"알려준 척하면서","t":5.9},{"text":"잘못된 정보 같은 것들을 그냥 돈 받고","t":7.3}]}
 *          {"type":"slide","t0":85.4,"t1":93.8,"theme":"navy","face":false,"title":"한국 적용","items":[{"text":"월 구독에 추가 크레딧","t":86.9},{"text":"가이드를 얹어 객단가를 높이는","t":89.6}]}
 * 시험: node tests/test_slide.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash, MainLayer} from './Inset';
import {fitLines, saidNear, textW} from './Width';
import {Cam, camAt, Ev} from './Wings';

// ── 순수 함수 (tests/test_slide.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const SLIDE = {X: 120, TOP: 170, W: 1680, WF: 1130, TITLE: [64, 44], LABEL: 30, ITEM: [46, 34], GAP: 26, MAX: 5, WIN: {w: 560, h: 315, r: 60},
  BOTTOM: {hook: 345, intro: 250, outro: 250} as Record<string, number>};
const OK = ['qbar', 'disclaimer', 'redact', 'xfade'];
export const slideLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`slide 효과: ${m}`); };
  if (e._style === 'body') no('body(화면 녹화)에서는 쓰지 않습니다 — 얼굴 원을 키우려면 facecam big');
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 30)) no('2~30초만');
  if (e.theme !== undefined && e.theme !== 'light' && e.theme !== 'navy') no("theme 은 'light' 또는 'navy'");
  if (!String(e.title ?? '').trim()) no('title(한 줄 제목)이 있어야 합니다');
  if (e.label !== undefined && [...String(e.label)].length > 10) no('label 은 10자 안');
  let title = 0;
  for (let z = SLIDE.TITLE[0]; z >= SLIDE.TITLE[1] && !title; z--) if (textW(e.title, z) <= SLIDE.W) title = z;
  if (!title) no(`title "${e.title}" 이 ${SLIDE.TITLE[1]}px 로도 한 줄에 안 들어갑니다`);
  const items: any[] = e.items ?? [];
  if (items.length > SLIDE.MAX) no(`items 는 ${SLIDE.MAX}줄까지`);
  const face = e.face !== false;
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (SLIDE.BOTTOM[e._style] ?? SLIDE.BOTTOM.intro) - lift;
  const win = face ? {x: 1920 - SLIDE.WIN.r - SLIDE.WIN.w, y: bottom - SLIDE.WIN.h, w: SLIDE.WIN.w, h: SLIDE.WIN.h} : null;
  const W = face ? SLIDE.WF : SLIDE.W;
  let y = SLIDE.TOP + (e.label ? SLIDE.LABEL * 1.5 + 18 : 0) + title * 1.25 + 40, last = -1e9;
  const rows = items.map((it, i) => {
    if (!String(it.text ?? '').trim()) no(`${i + 1}번째 줄 text 가 비었습니다`);
    if (!(it.t >= e.t0 && it.t <= e.t1 - 0.3) || it.t <= last) no('items 의 t 는 t0~t1-0.3 안에서 시간 순');
    last = it.t;
    if (!saidNear(it.text, it.t, it.t, e._words)) no(`"${it.text}" 는 ${it.t}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 받아쓰기에서 그대로 잘라 씁니다`);
    const f = fitLines(it.text, W - 56, 2, SLIDE.ITEM[0], SLIDE.ITEM[1]);
    if (!f.fits) no(`"${it.text}" 가 ${SLIDE.ITEM[1]}px 로도 두 줄을 넘습니다`);
    const r = {y, size: f.size, lines: f.lines, t: it.t};
    y += f.lines.length * f.size * 1.3 + SLIDE.GAP;
    return r;
  });
  if (y - SLIDE.GAP > bottom - 10) no(`줄이 자막 줄(${bottom})까지 내려옵니다(${Math.round(y)}). 줄을 줄이거나 나누세요`);
  clash(e, (ty) => !OK.includes(ty), 'slide');
  return {title, rows, win, W, bottom};
};
// t 초에 보이는 줄 수 (한 프레임에 나옴)
export const slideShown = (t: number, e: any) => (e.items ?? []).filter((it: any) => t >= it.t).length;
// ── 순수 함수 끝 ──

const INK = '#1d2433';
export const Slide: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const L = slideLayout(e);
  const t = useCurrentFrame() / useVideoConfig().fps;
  if (t < e.t0 || t >= e.t1) return null;
  const navy = e.theme === 'navy', n = slideShown(t, e), c = camAt(cams, t);
  const bg: React.CSSProperties = navy
    ? {background: '#12224a', backgroundImage: 'linear-gradient(rgba(255,255,255,.06) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.06) 1px, transparent 1px)', backgroundSize: '48px 48px'}
    : {background: '#F5F6F2'};
  const k = L.win ? L.win.w / 1920 : 0;
  return (
    <AbsoluteFill style={{...bg, fontFamily: 'Pretendard'}}>
      <div style={{position: 'absolute', left: SLIDE.X, top: SLIDE.TOP}}>
        {e.label ? <div style={{display: 'inline-block', fontWeight: 800, fontSize: SLIDE.LABEL, color: navy ? '#cfe2ff' : '#fff', background: navy ? 'rgba(255,255,255,.12)' : INK,
          padding: '4px 16px 6px', borderRadius: 8, marginBottom: 18}}>{e.label}</div> : null}
        <div style={{fontWeight: 900, fontSize: L.title, color: navy ? '#7CC4FF' : INK, letterSpacing: -1.5, lineHeight: 1.25, whiteSpace: 'nowrap'}}>{e.title}</div>
      </div>
      {L.rows.slice(0, n).map((r, i) => (
        <div key={i} style={{position: 'absolute', left: SLIDE.X, top: r.y, width: L.W, display: 'flex', gap: 22, alignItems: 'flex-start'}}>
          <div style={{flex: '0 0 auto', width: r.size * 0.42, height: r.size * 0.42, marginTop: r.size * 0.45, background: navy ? '#7CC4FF' : INK}} />
          <div style={{fontWeight: 700, fontSize: r.size, lineHeight: 1.3, color: navy ? '#fff' : INK, letterSpacing: -0.8}}>
            {r.lines.map((s, j) => <div key={j} style={{whiteSpace: 'nowrap'}}>{s}</div>)}
          </div>
        </div>
      ))}
      {L.win ? (
        <div style={{position: 'absolute', left: L.win.x, top: L.win.y, width: L.win.w, height: L.win.h, overflow: 'hidden', borderRadius: 12, background: '#000',
          boxShadow: '0 14px 36px rgba(0,0,0,.28)', outline: '4px solid #fff'}}>
          {/* 창 안 = 카메라가 적용된 인물 화면 전체를 k 배로 */}
          <MainLayer clips={e._clips} evs={e._evs} tf={`scale(${k}) translate(${960 - c.x * c.s}px, ${540 - c.y * c.s}px) scale(${c.s})`} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
