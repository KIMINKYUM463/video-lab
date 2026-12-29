/*
 * ToolMap.tsx — 도구 위치 지도(toolmap, DT-122): 말한 경쟁 도구를 위에 칩으로 늘어놓고, 오늘 다룰 도구 카드를 가운데에 두어 점선으로 잇는다
 * 근거: JRPwQDBlKW8 45~60초(검은 화면, 왼쪽 위 제목 '…(에이전트) 지도' + 파란 밑줄, 도구 칩 4개 y≈270(높이 ≈60, 가운데 x ≈310·750·1165·1590),
 *       가운데 카드 ≈380x110 at (770,385) 파란 테두리·빛, 카드 위 가장자리에서 칩마다 점선, 카드 아래 회색 알약 '같은 선에서 비교?'. grid 칸 6배 ±12px).
 *       frame_diff(30fps): 47.97·49.03·50.40·51.80·52.30·54.50·56.37·58.00·60.57초에 면적 0.9~1.9% 한 프레임 변화, 평균 밝기 4.0→8.2 계단식
 *       = 칩·카드·선이 한 프레임에 나타난다(Gemini 의 "점선이 뻗는다"와 다름). 정리: research/findings/2026-12-29_new_effects4.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  toolmap {type:'toolmap', t0, t1 (3~15초), title? (말한 말), tools: [{name (말한 도구 이름), t}] 2~6개 (시간 순), main: {name (말한 말), t, note? (카드 아래 알약, 말한 말)}}
 * 검사(렌더를 멈춤): 3~15초, tools 2~6·시간 순·t0~t1-0.3 안, main.t 범위, 글이 말한 말이 아님, 칩이 한 줄에 안 들어감, 제목·카드 넘침, 같은 시간 다른 효과(질문 바·고지·가림 말고 전부).
 * 출력: React 요소(1920x1080) — 어두운 판이 화면 전체를 덮는다(말 자막은 위에 그대로, body 얼굴 원은 덮임). 도구 로고는 그리지 않는다(첫 글자 원 — 상표 그림 없이).
 * 쓰는 때: "그록봇, 닷츠, 클로드… 이 중에서 뮤즈는 어디냐면"처럼 비슷한 도구를 늘어놓고 오늘 다룰 도구의 자리를 말할 때 한 번 5~12초.
 * 안 쓰는 때: 도구 하나만 소개(namecard·dict), 장단점 비교표(table·compare), 말하지 않은 도구를 채워 넣기.
 * 사용 예: {"type":"toolmap","t0":45,"t1":61,"title":"AI 비서 지도","tools":[{"name":"그록봇","t":48},{"name":"닷츠","t":49},{"name":"클로드 듀엣","t":50.4},{"name":"피클","t":51.8}],"main":{"name":"뮤즈","t":54.5,"note":"같은 선에서 비교?"}}
 * 시험: node tests/test_toolmap.mjs
 */
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clash} from './Inset';
import {hash, saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_toolmap.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const TMAP = {X0: 140, X1: 1780, CHIP_Y: 300, CHIP_H: 66, CHIP: [34, 24], ICON: 40, MAIN_Y: 470, MAIN_H: 112, MAIN: [48, 34], NOTE: [28, 22], TITLE: [44, 32], TITLE_Y: 128, GAP: 24, IN: 0.067};
const OK = ['qbar', 'disclaimer', 'redact', 'xfade'];
export const tmapLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`toolmap 효과: ${m}`); };
  const say = (s: string, a: number, b: number) => { if (!saidNear(s, a, b, e._words)) no(`"${s}" 는 ${a}~${b}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 도구만 씁니다`); };
  if (!(e.t1 - e.t0 >= 3 && e.t1 - e.t0 <= 15)) no('3~15초만');
  const tools: any[] = e.tools ?? [];
  if (tools.length < 2 || tools.length > 6) no('tools 는 2~6개');
  tools.forEach((x, i) => {
    if (!String(x.name ?? '').trim()) no('도구마다 name 이 있어야 합니다');
    if (!(x.t >= e.t0 && x.t <= e.t1 - 0.3) || (i > 0 && x.t < tools[i - 1].t)) no('tools 의 t 는 t0~t1-0.3 안에서 시간 순');
  });
  if (!e.main || !String(e.main.name ?? '').trim()) no('main(오늘 다룰 도구 {name, t})이 있어야 합니다');
  if (!(e.main.t >= e.t0 && e.main.t <= e.t1 - 0.5)) no('main.t 는 t0 ~ t1-0.5');
  clash(e, (ty) => !OK.includes(ty), 'toolmap');
  const span = TMAP.X1 - TMAP.X0;
  // 칩 폭 = 아이콘 + 글 + 여백. 모두 한 줄에 사이 24 이상으로 들어가는 가장 큰 글자
  let chip = 0, ws: number[] = [];
  for (let z = TMAP.CHIP[0]; z >= TMAP.CHIP[1] && !chip; z--) {
    ws = tools.map((x) => TMAP.ICON + 14 + textW(x.name, z) + 40);
    if (ws.reduce((s, w) => s + w, 0) + (tools.length - 1) * TMAP.GAP <= span) chip = z;
  }
  if (!chip) no(`도구 칩 ${tools.length}개가 ${TMAP.CHIP[1]}px 로도 한 줄(${span}px)에 안 들어갑니다. 이름을 줄이거나 개수를 줄이세요`);
  // 칩 가운데: 같은 간격 칸의 가운데에 두되, 칸보다 넓은 칩이 있으면 왼쪽부터 붙여 늘어놓고 가운데 정렬
  const slot = span / tools.length;
  let cx = tools.map((_, i) => TMAP.X0 + slot * (i + 0.5));
  if (ws.some((w) => w + TMAP.GAP > slot)) {
    const tot = ws.reduce((s, w) => s + w, 0) + (tools.length - 1) * TMAP.GAP;
    let x = 960 - tot / 2;
    cx = ws.map((w) => { const c = x + w / 2; x += w + TMAP.GAP; return c; });
  }
  let main = 0;
  for (let z = TMAP.MAIN[0]; z >= TMAP.MAIN[1] && !main; z--) if (textW(e.main.name, z) + 64 + 120 <= 900) main = z;
  if (!main) no(`main "${e.main.name}" 이 카드(900px)에 안 들어갑니다`);
  const mainW = Math.max(380, textW(e.main.name, main) + 64 + 24 + 100);
  let note = 0;
  if (e.main.note) {
    for (let z = TMAP.NOTE[0]; z >= TMAP.NOTE[1] && !note; z--) if (textW(e.main.note, z) <= 1000) note = z;
    if (!note) no(`note "${e.main.note}" 이 한 줄에 안 들어갑니다`);
    say(e.main.note, e.main.t, e.t1);
  }
  let title = 0;
  if (e.title) {
    for (let z = TMAP.TITLE[0]; z >= TMAP.TITLE[1] && !title; z--) if (textW(e.title, z) <= 1200) title = z;
    if (!title) no(`title "${e.title}" 이 한 줄에 안 들어갑니다`);
    say(e.title, e.t0, e.t1);
  }
  tools.forEach((x) => say(x.name, x.t, x.t));
  say(e.main.name, e.main.t, e.main.t);
  // 점선: 카드 위 가장자리(양 끝 40 안쪽에 고르게) → 칩 아래 가운데
  const mx0 = 960 - mainW / 2 + 40, mx1 = 960 + mainW / 2 - 40;
  const lines = cx.map((c, i) => ({x1: tools.length > 1 ? mx0 + ((mx1 - mx0) * i) / (tools.length - 1) : 960, y1: TMAP.MAIN_Y - TMAP.MAIN_H / 2, x2: c, y2: TMAP.CHIP_Y + TMAP.CHIP_H / 2}));
  return {chip, ws, cx, main, mainW, note, title, lines};
};
// t 초 상태: 칩은 자기 t 에, 카드·점선·알약은 main.t 에 2프레임(0.067초)으로 나타남(레퍼런스는 한 프레임)
export const tmapAt = (t: number, e: any) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  return {chips: (e.tools as any[]).map((x) => lin((t - x.t) / TMAP.IN)), main: lin((t - e.main.t) / TMAP.IN)};
};
// 첫 글자 원 색(이름이 같으면 같은 색)
export const hue = (s: string) => hash(s) % 360;
// ── 순수 함수 끝 ──

const F = 'Pretendard', BLUE = '#2F7BFF';

export const ToolMap: React.FC<{e: Ev}> = ({e}) => {
  const L = tmapLayout(e);
  const {t, p} = useInOut(e.t0, e.t1, 0.2, 0.2);
  const S = tmapAt(t, e);
  const Icon: React.FC<{name: string; size: number; main?: boolean}> = ({name, size, main}) => (
    <div style={{width: size, height: size, borderRadius: size * 0.28, flex: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 900, fontSize: size * 0.5,
      background: main ? '#fff' : `hsl(${hue(name)} 55% 45%)`, color: main ? BLUE : '#fff'}}>{[...name][0]}</div>
  );
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: p}}>
      <AbsoluteFill style={{background: 'rgba(3,4,6,.97)'}} />
      {/* 제목은 로고(위 28~96) 밑 — 1차 정지 화면에서 로고와 겹쳤다 */}
      {e.title ? <div style={{position: 'absolute', left: 48, top: TMAP.TITLE_Y, fontWeight: 800, fontSize: L.title, color: '#fff', whiteSpace: 'nowrap', letterSpacing: -0.5,
        paddingBottom: 12, borderBottom: `4px solid ${BLUE}`}}>{e.title}</div> : null}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, opacity: S.main}}>
        {L.lines.map((l, i) => <line key={i} x1={l.x1} y1={l.y1} x2={l.x2} y2={l.y2} stroke="rgba(255,255,255,.38)" strokeWidth={2.5} strokeDasharray="7 9" />)}
      </svg>
      {e.tools.map((x: any, i: number) => (
        <div key={i} style={{position: 'absolute', left: L.cx[i] - L.ws[i] / 2, top: TMAP.CHIP_Y - TMAP.CHIP_H / 2, width: L.ws[i], height: TMAP.CHIP_H, boxSizing: 'border-box',
          borderRadius: TMAP.CHIP_H / 2, background: '#15171c', border: '1.5px solid rgba(255,255,255,.12)', display: 'flex', alignItems: 'center', gap: 14, paddingLeft: 14,
          opacity: S.chips[i], fontWeight: 700, fontSize: L.chip, color: '#e9ebef', whiteSpace: 'nowrap'}}>
          <Icon name={x.name} size={TMAP.ICON} />{x.name}
        </div>
      ))}
      <div style={{position: 'absolute', left: 960 - L.mainW / 2, top: TMAP.MAIN_Y - TMAP.MAIN_H / 2, width: L.mainW, height: TMAP.MAIN_H, boxSizing: 'border-box', borderRadius: 22,
        background: '#0b1530', border: `3px solid ${BLUE}`, boxShadow: `0 0 28px rgba(47,123,255,.55)`, display: 'flex', alignItems: 'center', gap: 24, paddingLeft: 26,
        opacity: S.main, fontWeight: 900, fontSize: L.main, color: '#fff', whiteSpace: 'nowrap', letterSpacing: -0.5}}>
        <Icon name={e.main.name} size={64} main />{e.main.name}
      </div>
      {e.main.note ? <div style={{position: 'absolute', left: 0, width: 1920, top: TMAP.MAIN_Y + TMAP.MAIN_H / 2 + 26, display: 'flex', justifyContent: 'center', opacity: S.main}}>
        <div style={{background: '#1b1e24', color: '#b9bec8', fontWeight: 700, fontSize: L.note, padding: '8px 24px 10px', borderRadius: 30, whiteSpace: 'nowrap'}}>{e.main.note}</div>
      </div> : null}
    </AbsoluteFill>
  );
};
