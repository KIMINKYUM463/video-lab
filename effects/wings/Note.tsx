/*
 * Note.tsx — 글 카드 4종: 일시정지 복사 프롬프트 카드(promptcard, DT-143) · 팁/주의 카드(tip, DT-141)
 *            · 조건 → 결과 점선 한 줄(ifthen, DT-161) · 빈칸 문장 → 정답 리빌(blank, DT-134)
 * 근거: research/daily/2026-12-25.md bqNiyRe1gaY 100초 / 2026-12-24.md M0sOvOebZHA 50·75초, J7D04PW0xmk 80초
 *       / 2026-12-28.md uK42llzHjmY 75초 / 2026-12-24.md yR8_v58kN2c 60~75초. 정리: research/findings/2026-12-29_new_effects.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style(hook/intro/body/outro)과 _bars(질문 바)를 붙인다(등록 방법 참고):
 *  promptcard {type:'promptcard', t0, t1 (2초 이상, 권장 3~5초), text (프롬프트 전문, 줄바꿈 \n 가능), title?, badge?:'일시정지해서 복사하세요'}
 *             글자 44px→28px 로 줄여 카드에 넣고, 28px 로도 넘치면 렌더를 멈춘다(카드 둘로 나누기). API 키·토큰처럼 보이는 글도 멈춘다.
 *  tip        {type:'tip', t0, t1, text, kind?:'tip'|'warn', title?, pos?:'left'|'right'|'bottom'}
 *             left/right = 메모장 카드(위 190, 폭 600, 다섯 줄 안팎), bottom = 자막 위 한 줄 캡슐. 넘치면 렌더를 멈춘다.
 *  ifthen     {type:'ifthen', t0, t1, a:{text, t}, b:{text, t}, bottom?}  a 글 → 점선이 b.t 까지 늘어남 → b 글. 자막 위 한 줄.
 *  blank      {type:'blank', t0, t1, pre?, answer, post?, tr, title?, bottom?, top?}  기본 자리 = 자막 위(얼굴을 덮지 않게). top 을 주면 위에서부터.
 *             answer 자리를 ○(글자 수만큼)로 비워 두고 tr(정답을 말하는 순간)에 왼쪽부터 드러낸 뒤 빨간 손그림 타원.
 * 출력: React 요소(1920x1080 절대 좌표, 카메라 안 따라감). 설정: 위 필드뿐, 색은 이 파일 상수.
 * 쓰는 때: 시청자가 따라 칠 긴 프롬프트(promptcard) / 본 흐름 밖 보충·환경 차이·자주 틀리는 곳(tip) / "~하면 → ~한다" 자동화 구조(ifthen)
 *          / 강의 결론을 말하기 직전, 정답을 말하는 순간(blank).
 * 안 쓰는 때: 25자 안쪽 입력값(→ typed), 개인정보·실제 키 값, 말하지 않은 정답·조건, 같은 시각 다른 옆 패널(tip 좌우)·누적 타이포·괄호 코멘트(ifthen·tip bottom 은 같은 자리).
 * 사용 예: 설명 문서의 JSON 예시. 시험: node tests/test_note.mjs (아래 순수 함수 블록), 정지 화면: D:/video-lab-work/night1229/fx/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring} from 'remotion';
import {em, fitText} from './fit';
import {Ev, outline, paperBg, qbarLift, useInOut} from './Wings';

// ── 순수 함수 (tests/test_note.mjs 가 이 블록만 잘라 fit.ts 와 합쳐 실행한다: React·JSX 금지) ──
// 놓을 수 있는 아래 끝(y px) = 말 자막 윗선 - 질문 바(54) - 여유 (Count.tsx 와 같은 값). body 오른쪽은 얼굴 원(y 712~) 위
export const noteBottom = (style: string | undefined, side = 'left') => style === 'body' && side === 'right' ? 680 : style === 'hook' ? 690 : 840;
// 자막 위 한 줄 자리(아래에서 px): aside·typed 와 같은 높이
export const lineBottom = (style: string | undefined) => style === 'hook' ? 250 : style === 'body' ? 190 : 176;
// 폭 W(px)에 글자 크기 size 로 줄 나누기. \n 은 그대로 줄바꿈, 어절 단위, 한 어절이 W 보다 길면 글자 단위로 자른다
export const wrapLines = (text: string, size: number, W: number) => {
  const out: string[] = [];
  for (const para of String(text).split('\n')) {
    let cur = '';
    for (const word of para.split(' ').filter((w) => w !== '')) {
      const next = cur ? `${cur} ${word}` : word;
      if (em(next) * size <= W) { cur = next; continue; }
      if (cur) out.push(cur);
      cur = '';
      for (const ch of [...word]) {
        if (em(cur + ch) * size > W && cur) { out.push(cur); cur = ''; }
        cur += ch;
      }
    }
    out.push(cur);
  }
  return out;
};
// 큰 글자부터 줄여 가며 W×H 칸에 들어가는 첫 크기 (줄 높이 lh 배)
export const fitBlock = (text: string, W: number, H: number, base: number, min: number, lh = 1.45) => {
  for (let s = base; s >= min; s--) {
    const lines = wrapLines(text, s, W);
    if (lines.length * s * lh <= H) return {size: s, lines, fits: true};
  }
  return {size: min, lines: wrapLines(text, min, W), fits: false};
};
// 프롬프트 카드 자리: hook·intro 가운데 폭 1400, body 는 얼굴 원(x 1560~) 왼쪽에서 끝나게 왼쪽 90
export const PROMPT = {TOP: 150, W: 1400, PAD: 44, HEAD: 60, BADGE: 64, GAP: 18, BASE: 44, MIN: 28, LH: 1.5};
export const promptLayout = (e: any) => {
  const bottom = noteBottom(e._style);
  const H = bottom - PROMPT.TOP - PROMPT.BADGE - PROMPT.GAP - PROMPT.PAD * 2 - PROMPT.HEAD - 20;
  return {left: e._style === 'body' ? 90 : 960 - PROMPT.W / 2, H, ...fitBlock(e.text, PROMPT.W - PROMPT.PAD * 2, H, PROMPT.BASE, PROMPT.MIN, PROMPT.LH)};
};
// 실제 키·토큰처럼 보이면 멈춘다 (화면에 박히면 되돌릴 수 없다)
const SECRET = /(sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9-]{10,}|[A-Za-z0-9_-]{32,})/;
export const promptCheck = (e: any) => {
  const bad = (m: string) => { throw new Error(`promptcard 효과: ${m}`); };
  if (!String(e.text ?? '').trim()) bad('text(프롬프트 전문)가 있어야 합니다');
  if (SECRET.test(e.text)) bad('API 키·토큰처럼 보이는 글이 있습니다. [키 자리] 처럼 바꾸세요');
  if (!(e.t1 - e.t0 >= 2)) bad('멈추고 옮겨 적을 수 있게 2초 이상(권장 3~5초) 보여야 합니다');
  const L = promptLayout(e);
  if (!L.fits) bad(`글이 길어 ${PROMPT.MIN}px 로도 카드에 안 들어갑니다(${L.lines.length}줄). 프롬프트를 두 카드로 나누세요`);
  return L;
};
// 팁 카드: 메모(left/right, 폭 600) 또는 자막 위 캡슐(bottom, 한 줄 폭 1500)
export const TIP = {TOP: 190, W: 600, PADL: 78, PADR: 40, PADY: 34, TITLE: 46, BASE: 40, MIN: 28, LH: 1.5, CAP_W: 1500, CAP_BASE: 40};
export const tipLayout = (e: any) => {
  const pos = e.pos ?? 'left';
  if (!['left', 'right', 'bottom'].includes(pos)) throw new Error('tip 효과: pos 는 left·right·bottom 중 하나');
  if (!String(e.text ?? '').trim()) throw new Error('tip 효과: text 가 있어야 합니다');
  if (e.kind !== undefined && e.kind !== 'tip' && e.kind !== 'warn') throw new Error('tip 효과: kind 는 tip·warn');
  const title = e.title ?? (e.kind === 'warn' ? '주의' : 'TIP');
  if (pos === 'bottom') {
    const label = em(title) * 30 + 40 + 24; // 앞의 작은 딱지(30px)
    const size = Math.floor(Math.min(TIP.CAP_BASE, (TIP.CAP_W - 80 - label) / Math.max(0.5, em(e.text))));
    return {pos, title, size, lines: [String(e.text)], fits: size >= TIP.MIN, H: 0};
  }
  const H = noteBottom(e._style, pos) - TIP.TOP - TIP.PADY * 2 - TIP.TITLE * 1.4 - 16;
  return {pos, title, H, ...fitBlock(e.text, TIP.W - TIP.PADL - TIP.PADR, H, TIP.BASE, TIP.MIN, TIP.LH)};
};
// 조건 → 결과 한 줄: 두 글 + 점선(최소 160px)이 폭 1640 안에. 36px 밑이면 멈춘다
export const IFT = {W: 1640, GAP: 40, LINE: 160, BASE: 64, MIN: 36};
export const ifthenLayout = (e: any) => {
  const a = e.a ?? {}, b = e.b ?? {};
  const bad = (m: string) => { throw new Error(`ifthen 효과: ${m}`); };
  if (!String(a.text ?? '').trim() || !String(b.text ?? '').trim()) bad('a.text(조건)와 b.text(결과)가 있어야 합니다');
  if (!(Number.isFinite(a.t) && Number.isFinite(b.t) && a.t >= e.t0 && a.t < b.t && b.t < e.t1)) bad('시각은 t0 ≤ a.t < b.t < t1 (각각 그 말을 한 시각)');
  const size = Math.floor(Math.min(IFT.BASE, (IFT.W - IFT.GAP * 2 - IFT.LINE) / (em(a.text) + em(b.text))));
  return {size, fits: size >= IFT.MIN};
};
// 빈칸 문장: 문장 전체가 두 줄 안에 72px→40px. 정답은 비우기 전 0.5초 이상, 드러난 뒤 0.8초 이상 보이게
export const BLANK = {W: 1500, PAD: 56, BASE: 72, MIN: 40};
// 카드 아래 끝(아래에서 px): 말 자막 위. hook 은 두 줄 큰 자막(윗선 y≈700) 위. 1차 정지 화면에서 위(top 170)에 두면 인물 눈을 덮었다
export const blankBottom = (style: string | undefined) => style === 'hook' ? 390 : style === 'body' ? 200 : 190;
export const blankLayout = (e: any) => {
  const bad = (m: string) => { throw new Error(`blank 효과: ${m}`); };
  if (!String(e.answer ?? '').trim()) bad('answer(말한 정답 그대로)가 있어야 합니다');
  if (!String(e.pre ?? '').trim() && !String(e.post ?? '').trim()) bad('pre 또는 post(빈칸 앞뒤 문장)가 있어야 합니다');
  if (!(Number.isFinite(e.tr) && e.tr >= e.t0 + 0.5 && e.tr <= e.t1 - 0.8)) bad('tr(정답을 말한 시각)은 t0+0.5 이상, t1-0.8 이하');
  const full = [e.pre, e.answer, e.post].filter((s) => String(s ?? '').trim()).join(' ');
  const size = fitText(full, BLANK.BASE, BLANK.W - BLANK.PAD * 2, 2);
  return {size, fits: size >= BLANK.MIN};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', YEL = '#FFD400', ORG = '#FF8A00', RED = '#E5322D', INK = '#1d2433';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

// 일시정지 표시(두 막대)
const Pause: React.FC<{s: number; c: string}> = ({s, c}) => (
  <div style={{display: 'flex', gap: s * 0.22, flex: '0 0 auto'}}>
    {[0, 1].map((i) => <div key={i} style={{width: s * 0.26, height: s, borderRadius: 3, background: c}} />)}
  </div>
);

export const PromptCard: React.FC<{e: Ev}> = ({e}) => {
  const L = promptCheck(e);
  const {t, p, pout} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const qb = ez(t, e.t0 + 0.35, 0.3), bg = Math.min(pout, interpolate(t, [e.t0, e.t0 + 0.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.65, 0, 0.35, 1)}));
  return (
    <AbsoluteFill style={{fontFamily: F}}>
      {/* 뒤 인물은 흐리게: 카드 글이 영상과 섞여 안 읽히는 것을 막는다(레퍼런스도 흐린 화자 위 카드) */}
      {/* opacity 를 부모에 두면 부모가 backdrop root 가 되어 p<1 동안 흐림이 안 보이다가 p=1 프레임에 한꺼번에 켜진다 → 흐림 층·카드에 따로 */}
      <AbsoluteFill style={{opacity: bg, backdropFilter: 'blur(10px) brightness(.62)'} as React.CSSProperties} />
      <div style={{position: 'absolute', left: L.left, top: PROMPT.TOP, width: PROMPT.W, opacity: p, transform: `translateY(${(1 - p) * 30}px)`}}>
        <div style={{background: '#17191f', borderRadius: 20, padding: PROMPT.PAD, boxShadow: '0 30px 70px rgba(0,0,0,.55)', border: '2px solid rgba(255,255,255,.08)'}}>
          <div style={{height: PROMPT.HEAD, display: 'flex', alignItems: 'center', gap: 18, marginBottom: 20, borderBottom: '2px solid rgba(255,255,255,.1)', paddingBottom: 14}}>
            <div style={{fontWeight: 900, fontSize: 28, color: '#17191f', background: ORG, borderRadius: 8, padding: '3px 14px 5px', letterSpacing: 1}}>PROMPT</div>
            {e.title ? <div style={{fontWeight: 800, fontSize: 38, color: '#fff', letterSpacing: -0.5, whiteSpace: 'nowrap'}}>{e.title}</div> : null}
          </div>
          {/* 줄은 promptLayout 이 나눈 그대로 그린다: 잰 줄 수 = 그린 줄 수 → 넘침 검사가 화면과 같다 */}
          {L.lines.map((ln, i) => <div key={i} style={{fontWeight: 600, fontSize: L.size, lineHeight: PROMPT.LH, color: '#eef0f4', whiteSpace: 'pre', minHeight: L.size * PROMPT.LH}}>{ln}</div>)}
        </div>
        <div style={{marginTop: PROMPT.GAP, display: 'flex', justifyContent: 'center', opacity: qb, transform: `scale(${0.85 + 0.15 * qb})`}}>
          <div style={{height: PROMPT.BADGE, display: 'flex', alignItems: 'center', gap: 16, padding: '0 34px', borderRadius: 40, background: ORG, color: '#1a1200',
            fontWeight: 800, fontSize: 34, letterSpacing: -0.5, boxShadow: '0 10px 24px rgba(0,0,0,.4)', whiteSpace: 'nowrap'}}>
            <Pause s={28} c="#1a1200" />{e.badge ?? '일시정지해서 복사하세요'}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Tip: React.FC<{e: Ev}> = ({e}) => {
  const L = tipLayout(e);
  if (!L.fits) throw new Error(`tip 효과: 글이 길어 ${TIP.MIN}px 로도 ${L.pos === 'bottom' ? '한 줄' : '카드'}에 안 들어갑니다. 말한 핵심만 남기세요`);
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const warn = e.kind === 'warn', AC = warn ? RED : YEL;
  if (L.pos === 'bottom') {
    return (
      <div style={{position: 'absolute', left: 0, right: 0, bottom: (e.bottom ?? lineBottom(e._style)) + qbarLift(e._bars ?? [], t), textAlign: 'center', opacity: p,
        transform: `translateY(${(1 - p) * 18}px)`, fontFamily: F}}>
        <span style={{display: 'inline-flex', alignItems: 'center', gap: 20, background: 'rgba(255,255,255,.96)', borderRadius: 16, padding: '12px 36px 14px 18px',
          boxShadow: '0 10px 26px rgba(0,0,0,.35)', borderLeft: `8px solid ${AC}`, whiteSpace: 'nowrap'}}>
          <span style={{fontWeight: 900, fontSize: 30, color: warn ? '#fff' : INK, background: AC, borderRadius: 8, padding: '2px 12px 4px'}}>{L.title}</span>
          <span style={{fontWeight: 700, fontSize: L.size, color: INK, letterSpacing: -0.5}}>{e.text}</span>
        </span>
      </div>
    );
  }
  const right = L.pos === 'right';
  const q = spring({frame: Math.max(0, (t - e.t0) * 30), fps: 30, config: {damping: 13, stiffness: 200}});
  const h = TIP.PADY * 2 + TIP.TITLE * 1.4 + 16 + L.lines.length * L.size * TIP.LH;
  return (
    <div style={{position: 'absolute', [right ? 'right' : 'left']: 80, top: TIP.TOP, width: TIP.W, height: h, opacity: p, fontFamily: F,
      transform: `scale(${0.85 + 0.15 * Math.min(1, q)}) rotate(${right ? 1 : -1}deg)`, transformOrigin: `${right ? 'right' : 'left'} top`} as React.CSSProperties}>
      <div style={{position: 'absolute', inset: 0, background: '#fbfbf8', borderRadius: 10, boxShadow: '0 22px 50px rgba(0,0,0,.45)'}} />
      {/* 메모장 스프링: 왼쪽 가장자리 고리 */}
      {Array.from({length: Math.floor((h - 30) / 38)}, (_, i) => (
        <div key={i} style={{position: 'absolute', left: 14, top: 22 + i * 38, width: 34, height: 12, borderRadius: 6, background: '#2a2d33', boxShadow: 'inset 0 -3px 0 #55585f'}} />
      ))}
      <div style={{position: 'absolute', left: TIP.PADL, right: TIP.PADR, top: TIP.PADY}}>
        <div style={{display: 'inline-block', fontWeight: 900, fontSize: TIP.TITLE, lineHeight: 1.4, color: warn ? RED : INK, letterSpacing: -1, whiteSpace: 'nowrap',
          backgroundImage: `linear-gradient(${AC}, ${AC})`, backgroundRepeat: 'no-repeat', backgroundSize: `${ez(t, e.t0 + 0.25, 0.4) * 100}% 12px`, backgroundPosition: '0 92%'}}>{L.title}</div>
        <div style={{height: 2, background: 'rgba(0,0,0,.1)', margin: '6px 0 8px'}} />
        {L.lines.map((ln, i) => <div key={i} style={{fontWeight: 600, fontSize: L.size, lineHeight: TIP.LH, color: '#2b2f38', whiteSpace: 'pre', letterSpacing: -0.5}}>{ln}</div>)}
      </div>
    </div>
  );
};

export const IfThen: React.FC<{e: Ev}> = ({e}) => {
  const L = ifthenLayout(e);
  if (!L.fits) throw new Error(`ifthen 효과: 조건·결과 글이 길어 ${IFT.MIN}px 로도 한 줄에 안 들어갑니다. 말한 핵심만 남기세요`);
  const {t, p} = useInOut(e.t0, e.t1, 0.2, 0.25);
  const qa = ez(t, e.a.t, 0.3), qb = ez(t, e.b.t, 0.3);
  // 점선은 a 가 뜬 뒤부터 b 를 말할 때까지 늘어난다 (최소 0.3초)
  const la = e.a.t + 0.2, lk = interpolate(t, [la, Math.max(la + 0.3, e.b.t)], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.33, 0, 0.67, 1)});
  const sh = outline(Math.max(3, Math.round(L.size / 16))) + ',0 6px 18px rgba(0,0,0,.55)';
  const txt = (s: string, q: number, dx: number, c: string): React.ReactNode => (
    <div style={{flex: '0 0 auto', fontWeight: 900, fontSize: L.size, color: c, letterSpacing: -1, whiteSpace: 'nowrap', textShadow: sh, opacity: q, transform: `translateX(${(1 - q) * dx}px)`}}>{s}</div>
  );
  return (
    <div style={{position: 'absolute', left: (1920 - IFT.W) / 2, width: IFT.W, bottom: (e.bottom ?? lineBottom(e._style)) + qbarLift(e._bars ?? [], t), opacity: p, fontFamily: F,
      display: 'flex', alignItems: 'center', gap: IFT.GAP}}>
      {txt(e.a.text, qa, -30, '#fff')}
      <div style={{flex: '1 1 auto', minWidth: IFT.LINE, height: 14, position: 'relative'}}>
        <div style={{position: 'absolute', left: 0, top: 3, height: 8, width: `${lk * 100}%`,
          backgroundImage: 'radial-gradient(circle, #fff 3.2px, transparent 3.8px)', backgroundSize: '20px 8px', filter: 'drop-shadow(0 0 3px rgba(0,0,0,.8))'}} />
        <div style={{position: 'absolute', right: -6, top: -3, width: 20, height: 20, borderRadius: 10, background: YEL, opacity: qb, transform: `scale(${qb})`}} />
      </div>
      {txt(e.b.text, qb, 30, YEL)}
    </div>
  );
};

export const Blank: React.FC<{e: Ev}> = ({e}) => {
  const L = blankLayout(e);
  if (!L.fits) throw new Error(`blank 효과: 문장이 길어 ${BLANK.MIN}px 로도 두 줄에 안 들어갑니다. 빈칸 앞뒤를 줄이세요`);
  const {t, p} = useInOut(e.t0, e.t1, 0.3, 0.25);
  const k = ez(t, e.tr, 0.35), ring = ez(t, e.tr + 0.3, 0.4);
  const holes = [...String(e.answer)].map((c) => (c === ' ' ? ' ' : '○')).join('');
  return (
    <div style={{position: 'absolute', left: (1920 - BLANK.W) / 2, width: BLANK.W, ...(e.top !== undefined ? {top: e.top} : {bottom: (e.bottom ?? blankBottom(e._style)) + qbarLift(e._bars ?? [], t)}),
      display: 'flex', justifyContent: 'center', opacity: p, transform: `translateY(${(1 - p) * 20}px)`, fontFamily: F}}>
      <div style={{...paperBg, padding: `30px ${BLANK.PAD}px 36px`, borderRadius: 14, boxShadow: '0 24px 60px rgba(0,0,0,.45)', textAlign: 'center', maxWidth: BLANK.W - BLANK.PAD * 2}}>
        {e.title ? <div style={{fontWeight: 800, fontSize: 34, color: '#7a6f5e', marginBottom: 8, letterSpacing: 1}}>{e.title}</div> : null}
        <div style={{fontWeight: 900, fontSize: L.size, lineHeight: 1.3, color: INK, letterSpacing: -1.5, wordBreak: 'keep-all'}}>
          {e.pre ? <>{e.pre} </> : null}
          {/* 빈칸 폭 = 정답 글 폭(같은 글을 투명하게 둔다) → 드러날 때 문장이 밀리지 않는다 */}
          <span style={{position: 'relative', display: 'inline-block', whiteSpace: 'nowrap', margin: '0 0.18em'}}>
            <span style={{color: 'transparent'}}>{e.answer}</span>
            {/* ○ 는 한글보다 넓어 같은 크기면 칸을 넘는다(1차 정지 화면: 넷째 ○ 잘림) → 0.72배 */}
            <span style={{position: 'absolute', inset: 0, color: '#a99f8e', opacity: 1 - k, textAlign: 'center', overflow: 'hidden', letterSpacing: 0, fontSize: '0.72em', lineHeight: `${1.3 / 0.72}`,
              borderBottom: `5px dashed rgba(29,36,51,${0.35 * (1 - k)})`}}>{holes}</span>
            <span style={{position: 'absolute', left: 0, top: 0, color: RED, clipPath: `inset(-10% ${(1 - k) * 100}% -10% -2%)`}}>{e.answer}</span>
            {/* 손그림 타원: 정답 글 둘레를 400° 돌며 반지름이 조금씩 커진다(Evidence ring 과 같은 식). 픽셀 좌표 SVG 로 그린다 —
                늘린 SVG(preserveAspectRatio none)+non-scaling-stroke 에서는 대시 길이가 틀려 2차 정지 화면에서 오른쪽 반이 안 그려졌다 */}
            {ring > 0 ? (() => {
              const w = em(e.answer) * L.size * 0.92, h = L.size * 1.3, W = w * 1.3 + 40, H = h * 1.6;
              const d = Array.from({length: 81}, (_, i) => {
                const a = ((-160 + i * 5) * Math.PI) / 180, r = 1 + 0.08 * (i / 80);
                return `${i ? 'L' : 'M'}${(W / 2 + Math.cos(a) * r * (w * 0.5 + 18)).toFixed(1)} ${(H / 2 + Math.sin(a) * r * h * 0.62).toFixed(1)}`;
              }).join('');
              return (
                <svg width={W} height={H} style={{position: 'absolute', left: '50%', top: '50%', marginLeft: -W / 2, marginTop: -H / 2, overflow: 'visible'}}>
                  <path d={d} pathLength={1} strokeDasharray={ring < 1 ? `${ring} 2` : undefined} fill="none" stroke={RED} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              );
            })() : null}
          </span>
          {e.post ? <> {e.post}</> : null}
        </div>
      </div>
    </div>
  );
};
