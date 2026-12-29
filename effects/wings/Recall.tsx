/*
 * Recall.tsx — 시점·용어를 여는 화면 2종: 연도 숫자 역주행(yearroll, DT-160) · 검은 화면 용어 정의 카드(define, DT-136)
 * 근거: research/daily USGud2cinco 25초(야간 도로 B롤 위 가운데 흰 "2022", 글자 높이 ≈80px. 2021→2019→2017→2016 으로 내려가는 움직임은 Gemini 설명)
 *       / FPCZKsCIHWc 5~15초(검은 화면 가운데 명조 흰 용어 ≈60px, 아래 회색 정의 2~3줄 ≈34px·줄 간격 ≈57px, 일부 굵게. 화면 확인, 페이드는 Gemini 설명)
 *       정리: research/findings/2026-12-29_new_effects2.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_words(props.words) 를 붙인다:
 *  yearroll {type:'yearroll', t0, t1 (1.2~5초), from (지금 연도), to (돌아갈 연도), tr? (숫자가 멈추는 시각, 기본 t0 + min(1.3, 0.55×길이)),
 *            label? ("처음 유튜브를 시작한 해", 숫자 아래 한 줄), bg?:'dim'(기본, 인물 흐리고 어둡게)|'none'(B롤 위)|'black'}
 *            숫자가 슬롯처럼 from → to 로 굴러가며(빠르게 → 느리게, 움직이는 동안 세로 흐림) 멈출 때 한 번 튕긴다. 굴러가는 동안 왼쪽에 되감기 표시.
 *  define   {type:'define', t0, t1, term ("AI 부업"), text (정의 2~5줄, \n 가능), hi? (굵고 희게 할 말 목록), en? (용어 옆 작은 괄호 글), src? (출처 한 줄)}
 *            검은 화면(가운데가 조금 밝은 그러데이션)에 명조 흰 용어 → 0.9초부터 회색 정의가 줄마다 0.35초 간격으로 떠오른다.
 * 검사(렌더를 멈춤): yearroll — 연도가 1900~2100 정수가 아님·같음·60년 넘게 차이, 시간 범위, to 연도를 t0-3~t1+3초 안에 말하지 않음(props.words 의 "2019" 또는 "19년")
 *                    / define — 용어 44px 로 한 줄 안 됨, 정의 28px 로 5줄 안 됨, 읽을 시간 모자람(1.5초 + 글자 수 ÷ 12초).
 * 출력: React 요소(1920x1080). 설정: 위 필드뿐, 색은 이 파일 상수.
 * 쓰는 때: yearroll = 출연자가 "그전에는…", "2019년에 처음…"처럼 과거로 들어가는 첫 문장, 한 편에 1~2번. define = 인터뷰 시작 전 오해가 많은 용어(AI 부업·어필리에이트)를 한 번 정의(제목 카드 앞 5~10초).
 * 안 쓰는 때: 기간을 차례로 말할 때(→ timecall), 숫자 크기 강조(→ bigtype). define 은 말로 정의하지 않은 편집자 의견, 출처 없는 수치. 본편 중간(화면을 다 가린다).
 * 사용 예: {"type":"yearroll","t0":25,"t1":27.5,"from":2026,"to":2019,"label":"처음 부업을 시작한 해"}
 *          {"type":"define","t0":0,"t1":7,"term":"어필리에이트 마케팅","text":"다른 회사의 상품을 내 채널에서 소개하고, 그 링크로 팔린 만큼 수수료를 받는 방식","hi":["수수료"]}
 * 시험: node tests/test_recall.mjs (아래 순수 함수 블록 + Width.tsx), 정지 화면: D:/video-lab-work/night1229/fx2/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import {fitLines, norm, subsDuring, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_recall.mjs 가 이 블록만 잘라 Width.tsx 와 합쳐 실행한다: React·JSX 금지) ──
export const YEAR = {SIZE: 150, LH: 1.12, CY: 470, LABEL: [46, 30], LW: 1400, STEPS: 12};
export const yearCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`yearroll 효과: ${m}`); };
  const ok = (y: any) => Number.isInteger(y) && y >= 1900 && y <= 2100;
  if (!ok(e.from) || !ok(e.to)) no('from·to 는 1900~2100 정수 연도');
  if (e.from === e.to || Math.abs(e.from - e.to) > 60) no('from 과 to 는 달라야 하고 60년 안');
  if (!(e.t1 - e.t0 >= 1.2 && e.t1 - e.t0 <= 5)) no('1.2~5초만');
  const tr = e.tr ?? e.t0 + Math.min(1.3, 0.55 * (e.t1 - e.t0));
  if (!(tr >= e.t0 + 0.4 && tr <= e.t1 - 0.5)) no('tr(숫자가 멈추는 시각)은 t0+0.4 ~ t1-0.5');
  if (e.bg !== undefined && !['dim', 'none', 'black'].includes(e.bg)) no('bg 는 dim·none·black');
  // 돌아간 연도는 말한 것이어야 한다: words 에 "2019" 또는 "19년" (받아쓰기가 숫자로 적는 경우가 많다)
  const ws = (e._words ?? []).filter((w: any) => w.e >= e.t0 - 3 && w.s <= e.t1 + 3).map((w: any) => w.w).join('');
  if (!norm(ws).includes(String(e.to)) && !norm(ws).includes(`${String(e.to).slice(2)}년`)) no(`${e.to}년은 ${e.t0}~${e.t1}초 ±3초 안에 말한 연도가 아닙니다(props.words 의 "${e.to}" 또는 "${String(e.to).slice(2)}년"). 말한 연도만 씁니다`);
  let ls = 0;
  if (e.label) { for (let z = YEAR.LABEL[0]; z >= YEAR.LABEL[1] && !ls; z--) if (textW(e.label, z) <= YEAR.LW) ls = z; if (!ls) no(`label "${e.label}" 이 ${YEAR.LABEL[1]}px 로도 한 줄에 안 들어갑니다`); }
  return {tr, label: ls};
};
// 지나가는 연도 목록: 12년 넘게 차이 나면 처음·끝을 넣고 고르게 12개만 (한 칸씩 다 보이면 너무 빨라 글자가 안 읽힌다)
export const yearSeq = (from: number, to: number) => {
  const n = Math.abs(to - from), sg = Math.sign(to - from);
  if (n <= YEAR.STEPS) return Array.from({length: n + 1}, (_, i) => from + sg * i);
  return [...new Set(Array.from({length: YEAR.STEPS + 1}, (_, i) => from + sg * Math.round((n * i) / YEAR.STEPS)))];
};
// 굴러간 칸 수(0 ~ n-1): 빠르게 시작해 천천히 멈춤 cubic-bezier(.2,.6,.2,1)
// (remotion Easing 을 쓰지 않는다: 시험이 이 블록만 실행한다) x(u) 를 이분법으로 풀어 y(u)
export const bez = (x1: number, y1: number, x2: number, y2: number) => (x: number) => {
  const c = (a: number, b: number, u: number) => 3 * a * u * (1 - u) ** 2 + 3 * b * u * u * (1 - u) + u ** 3;
  if (x <= 0 || x >= 1) return x <= 0 ? 0 : 1;
  let lo = 0, hi = 1;
  for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (c(x1, x2, m) < x) lo = m; else hi = m; }
  return c(y1, y2, (lo + hi) / 2);
};
export const rollEase = bez(0.2, 0.6, 0.2, 1);
export const rollAt = (t: number, t0: number, tr: number, n: number) => (n - 1) * rollEase(Math.max(0, Math.min(1, (t - t0 - 0.15) / Math.max(0.2, tr - t0 - 0.15))));

export const DEF = {TW: 1500, T: [64, 44], BW: 1200, B: [38, 28], LINES: 5, LH: 1.65, CPS: 12, SRC: 24};
export const defineLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`define 효과: ${m}`); };
  if (!String(e.term ?? '').trim() || !String(e.text ?? '').trim()) no('term(용어)과 text(정의)가 있어야 합니다');
  const head = e.en ? `${e.term} (${e.en})` : String(e.term);
  let ts = 0;
  for (let z = DEF.T[0]; z >= DEF.T[1] && !ts; z--) if (textW(head, z, 'S', 0, true) <= DEF.TW) ts = z;
  if (!ts) no(`용어 "${head}" 가 ${DEF.T[1]}px 로도 한 줄(${DEF.TW}px)에 안 들어갑니다`);
  // 정의는 명조 굵게(hi)까지 넓게 잡고 잰다: 굵은 말이 어느 줄에 와도 넘치지 않게
  const B = fitLines(e.text, DEF.BW, DEF.LINES, DEF.B[0], DEF.B[1], 'S', 0, true);
  if (!B.fits) no(`정의가 길어 ${DEF.B[1]}px 로도 ${DEF.LINES}줄에 안 들어갑니다(${B.lines.length}줄). 두 문장 안으로 줄이세요`);
  const chars = norm(e.term + e.text).length, need = 1.5 + chars / DEF.CPS;
  if (!(e.t1 - e.t0 >= need)) no(`읽을 시간이 모자랍니다: ${chars}자에 ${need.toFixed(1)}초 이상 필요 (지금 ${(e.t1 - e.t0).toFixed(1)}초)`);
  if (e.t1 - e.t0 > 15) no('15초까지만 (오프닝이 길어진다)');
  // 정의 화면은 자막까지 덮는다(맨 위 층): 그동안 말 자막이 있으면 안 보인 채 지나간다(1차 정지 화면 define_long)
  const sb = subsDuring(e._subs, e.t0, e.t1);
  if (sb.length) no(`정의 화면이 말 자막 "${sb[0].text}"(${sb[0].t0}~${sb[0].t1}) 을 가립니다. 자막이 시작하기 전에 끝내세요(t1)`);
  return {title: ts, size: B.size, lines: B.lines, head, need};
};
// hi 말을 굵게 나눈 조각 (한 줄 안에서만 찾는다)
export const hiParts = (line: string, hi: string[] = []) => {
  const out: {s: string; h: boolean}[] = [];
  let rest = line;
  while (rest.length) {
    let at = -1, w = '';
    for (const h of hi) { const i = h ? rest.indexOf(h) : -1; if (i >= 0 && (at < 0 || i < at)) { at = i; w = h; } }
    if (at < 0) { out.push({s: rest, h: false}); break; }
    if (at > 0) out.push({s: rest.slice(0, at), h: false});
    out.push({s: w, h: true}); rest = rest.slice(at + w.length);
  }
  return out;
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', SERIF = 'Batang, "Nanum Myeongjo", serif', YEL = '#FFD400';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

export const YearRoll: React.FC<{e: Ev}> = ({e}) => {
  const C = yearCheck(e);
  const {t, p, pout} = useInOut(e.t0, e.t1, 0.2, 0.3);
  const bg = Math.min(pout, interpolate(t, [e.t0, e.t0 + 0.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.65, 0, 0.35, 1)}));
  const seq = yearSeq(e.from, e.to), n = seq.length, lh = YEAR.SIZE * YEAR.LH;
  const v = rollAt(t, e.t0, C.tr, n), speed = (rollAt(t + 1 / 30, e.t0, C.tr, n) - v) * lh; // 한 프레임에 움직이는 px
  const land = ez(t, C.tr, 0.3), lab = ez(t, C.tr + 0.1, 0.35);
  const thump = t >= C.tr ? 1 + 0.07 * Math.sin(Math.min(1, (t - C.tr) / 0.25) * Math.PI) : 1;
  const rolling = interpolate(t, [C.tr - 0.15, C.tr + 0.05], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    // 흐림 층은 opacity 부모 밖에: 부모 opacity<1 이면 backdrop root 가 되어 p=1 프레임에 한꺼번에 켜진다
    <AbsoluteFill style={{fontFamily: F}}>
      {e.bg === 'none' || e.bg === 'black' ? null : <AbsoluteFill style={{opacity: bg, backdropFilter: 'blur(8px) brightness(.38) saturate(.6)'} as React.CSSProperties} />}
      <AbsoluteFill style={{opacity: p}}>
      {e.bg === 'black' ? <AbsoluteFill style={{background: '#050506'}} /> : null}
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 30%, rgba(0,0,0,.55) 100%)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: YEAR.CY - lh / 2, height: lh, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
        {/* 되감기 표시: 굴러가는 동안만 */}
        <div style={{display: 'flex', marginRight: 34, opacity: rolling * 0.85}}>
          {[0, 1].map((i) => <div key={i} style={{width: 0, height: 0, borderTop: '22px solid transparent', borderBottom: '22px solid transparent', borderRight: `34px solid ${YEL}`}} />)}
        </div>
        <div style={{height: lh, overflow: 'hidden', transform: `scale(${thump})`,
          WebkitMaskImage: 'linear-gradient(transparent 0%, #000 22%, #000 78%, transparent 100%)', maskImage: 'linear-gradient(transparent 0%, #000 22%, #000 78%, transparent 100%)'} as React.CSSProperties}>
          <div style={{transform: `translateY(${-v * lh}px)`, filter: `blur(${Math.min(6, Math.abs(speed) / 14).toFixed(2)}px)`}}>
            {seq.map((y) => <div key={y} style={{height: lh, lineHeight: `${lh}px`, fontWeight: 900, fontSize: YEAR.SIZE, color: '#fff', letterSpacing: -2, textAlign: 'center',
              fontVariantNumeric: 'tabular-nums', textShadow: '0 8px 30px rgba(0,0,0,.6)'}}>{y}</div>)}
          </div>
        </div>
        {/* 왼쪽 표시와 같은 폭을 오른쪽에 비워 숫자를 가운데에 둔다 */}
        <div style={{width: 68 + 34}} />
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: YEAR.CY + lh / 2 + 6, height: 10, display: 'flex', justifyContent: 'center'}}>
        <div style={{width: 260 * land, height: 6, borderRadius: 3, background: YEL}} />
      </div>
      {e.label ? <div style={{position: 'absolute', left: 0, right: 0, top: YEAR.CY + lh / 2 + 40, textAlign: 'center', opacity: lab, transform: `translateY(${(1 - lab) * 14}px)`,
        fontWeight: 800, fontSize: C.label, color: '#F4F4F4', letterSpacing: -1, whiteSpace: 'nowrap', textShadow: '0 4px 16px rgba(0,0,0,.7)'}}>{e.label}</div> : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const Define: React.FC<{e: Ev}> = ({e}) => {
  const L = defineLayout(e);
  const {t, pout} = useInOut(e.t0, e.t1, 0.01, 0.4);
  const qt = ez(t, e.t0 + 0.15, 0.6), tb = e.t0 + 0.9;
  const h = L.title * 1.4 + 40 + L.lines.length * L.size * DEF.LH + (e.src ? 30 + DEF.SRC * 1.4 : 0);
  return (
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 42%, #2a2a2c 0%, #101011 55%, #000 100%)', opacity: pout}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 500 - h / 2, textAlign: 'center', fontFamily: SERIF}}>
        <div style={{fontWeight: 700, fontSize: L.title, lineHeight: 1.4, color: '#F0F0F0', opacity: qt, transform: `translateY(${(1 - qt) * 10}px)`, whiteSpace: 'nowrap', letterSpacing: 0}}>
          {e.term}{e.en ? <span style={{fontSize: '0.62em', color: '#bdbdbd'}}> ({e.en})</span> : null}
        </div>
        <div style={{height: 40}} />
        {L.lines.map((ln, i) => {
          const q = ez(t, tb + i * 0.35, 0.5);
          return <div key={i} style={{fontWeight: 400, fontSize: L.size, lineHeight: DEF.LH, color: '#a9a9ad', opacity: q, whiteSpace: 'pre'}}>
            {hiParts(ln, e.hi).map((x, j) => <span key={j} style={x.h ? {fontWeight: 700, color: '#fff'} : undefined}>{x.s}</span>)}
          </div>;
        })}
        {e.src ? <div style={{marginTop: 30, fontFamily: F, fontWeight: 600, fontSize: DEF.SRC, color: '#77777c', opacity: ez(t, tb + L.lines.length * 0.35, 0.5)}}>출처: {e.src}</div> : null}
      </div>
    </AbsoluteFill>
  );
};
