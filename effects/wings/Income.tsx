/*
 * Income.tsx — 수입원 좌우 쌓기 + 합계(income, DT-15): 출연자가 수입원을 하나씩 말할 때마다 머리 양옆에 '이름 금액'이 한 줄씩 붙고, 합계를 말하면 아래 가운데에 빨간 띠 사이 큰 합계
 * 근거: -SeZdscYF0s 15~25초(인물 정면, 왼쪽 x 0~800·오른쪽 x 1200~1900 에 흰 굵은 글 + 검은 테두리 + 노란 번짐 '조회수 수익 28만원' 등 5줄, 글자 높이 ≈80, 줄 간격 ≈160(y 440·600·760),
 *       오른쪽 아래 '111만원'(글자 높이 ≈170, x 1000~1530) 위아래 빨간 띠. grid 칸 6배 ±12px).
 *       frame_diff(60fps 파일, 30fps 원본 두 번씩): 항목은 한 프레임에 나타남(12.53·15.17·17.17·19.20·20.70초, 면적 0.035~0.064, 밝기 +1.8~2.7 계단),
 *       받아쓰기 금액 단어와 +0.01·+0.23·+0.39·−0.28·−0.80초(마지막은 "파트너스로" −0.12). 합계는 23.93~24.23초 밝기 98.7→102.2 = cubic-out 0.39초(RMSE 0.025, 스프링 0.019),
 *       "111만원"(22.76) 1.17초 뒤. 항목은 합계가 뜬 뒤에도 컷(26.0초)까지 남음(DB 기록 "항목이 사라지고"와 다름 — 칸 사진 25초에 둘 다 보임).
 *       정리: D:/video-lab-work/night1229/fx5/new_effects5.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  income {type:'income', t0, t1 (3~15초), items: [{amount ("28만원" — 말한 금액 그대로), label? ("조회수 수익" — 말한 말), t (금액을 말한 시각)}] (2~6개, 시간 순),
 *          total?: {text ("111만원", 말한 말), t}, side?: 'left'|'right' (첫 항목 쪽, 기본 left — 왼쪽·오른쪽 번갈아)}
 * 검사(렌더를 멈춤): 3~15초, 항목 2~6·시간 순·t0~t1-0.5, 금액에 숫자 없음, 금액·라벨·합계가 t ±3초 안 말이 아님, 한 줄이 36px 로도 칸(780px)에 안 들어감,
 *   total.t 가 마지막 항목 뒤 ~ t1-0.5 밖, 같은 시간 옆 패널·화면 덮는 효과(SIDE_BUSY).
 * 출력: React 요소(1920x1080) — 위 230 ~ 자막 줄 위. 합계 숫자는 말한 글 그대로(더하지 않는다 — 반올림·내림한 말일 수 있다).
 * 쓰는 때: 인터뷰·정보형에서 "조회수로 28만, 광고로 60만 … 총 111만 원"처럼 수입원을 나열하고 합계를 말할 때 한 번 5~12초. 금액이 있어 성과 고지가 자동으로 붙는다(disclaimer 켠 섹션).
 * 안 쓰는 때: 비용 합계(→ pile), 금액 비교만(→ bars), 한두 줄 덧셈(→ sumtype), 화면 녹화(body) — 녹화 글을 가린다.
 * 사용 예: {"type":"income","t0":12,"t1":26,"items":[{"label":"조회수 수익","amount":"28만원","t":12.5},{"label":"광고 영상","amount":"60만원","t":14.9}],"total":{"text":"111만원","t":22.8}}
 * 시험: node tests/test_income.mjs
 */
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clash} from './Inset';
import {saidNear, textW} from './Width';
import {SIDE_BUSY} from './Cycle';
import {Ev, outline, useInOut} from './Wings';

// ── 순수 함수 (tests/test_income.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx·Cycle.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const INCOME = {TOP: 230, M: 60, COLW: 780, ROW: 150, SIZE: [64, 36], TOTAL: [150, 90], BAR: 24, TOTAL_GAP: 18, POP: 0.067, TOTAL_IN: 0.39,
  BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>};
export const incomeLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`income 효과: ${m}`); };
  const say = (s: string, t: number) => { if (!saidNear(s, t, t, e._words)) no(`"${s}" 는 ${t}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 금액·이름 그대로 씁니다`); };
  if (!(e.t1 - e.t0 >= 3 && e.t1 - e.t0 <= 15)) no('3~15초만');
  const items: any[] = e.items ?? [];
  if (items.length < 2 || items.length > 6) no('items(수입원)는 2~6개');
  items.forEach((it, i) => {
    if (!/[0-9０-９]/.test(String(it.amount ?? ''))) no('항목마다 amount(말한 금액, 숫자 포함 — 예 "28만원")');
    if (!(it.t >= e.t0 && it.t <= e.t1 - 0.5) || (i > 0 && it.t <= items[i - 1].t)) no('items 의 t 는 t0~t1-0.5 안에서 시간 순');
    say(it.amount, it.t);
    if (it.label) say(it.label, it.t);
  });
  if (e.total) {
    if (!String(e.total.text ?? '').trim()) no('total.text(말한 합계)');
    if (!(e.total.t > items[items.length - 1].t && e.total.t <= e.t1 - 0.5)) no('total.t 는 마지막 항목 뒤 ~ t1-0.5');
    say(e.total.text, e.total.t);
  }
  const side0 = e.side ?? 'left';
  if (side0 !== 'left' && side0 !== 'right') no('side 는 left·right');
  clash(e, [...SIDE_BUSY, 'income'], 'income');
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (INCOME.BOTTOM[e._style] ?? INCOME.BOTTOM.intro) - lift;
  // 합계 칸 높이(띠 둘 + 글)를 아래에서 빼고 남은 높이를 줄 수로 나눈다
  let total = 0;
  if (e.total) { for (let z = INCOME.TOTAL[0]; z >= INCOME.TOTAL[1] && !total; z -= 2) if (textW(e.total.text, z) <= 1100 && z * 1.05 + 2 * (INCOME.BAR + INCOME.TOTAL_GAP) <= (bottom - INCOME.TOP) * 0.45) total = z;
    if (!total) no(`합계 "${e.total.text}" 이 ${INCOME.TOTAL[1]}px 로도 안 들어갑니다(hook·질문 바면 total 을 빼세요)`); }
  const totalH = total ? total * 1.05 + 2 * (INCOME.BAR + INCOME.TOTAL_GAP) + 20 : 0;
  const rowsN = Math.ceil(items.length / 2);
  const row = Math.min(INCOME.ROW, (bottom - totalH - INCOME.TOP) / rowsN);
  const base = Math.min(INCOME.SIZE[0], Math.floor(row * 0.55));
  if (base < INCOME.SIZE[1]) no(`줄 높이 ${Math.round(row)}px 가 낮습니다(항목을 줄이거나 total 을 빼세요)`);
  const lines = items.map((it, i) => {
    const text = it.label ? `${it.label} ${it.amount}` : String(it.amount);
    let size = 0;
    for (let z = base; z >= INCOME.SIZE[1] && !size; z--) if (textW(text, z) <= INCOME.COLW) size = z;
    if (!size) no(`"${text}" 이 ${INCOME.SIZE[1]}px 로도 칸(${INCOME.COLW}px)에 안 들어갑니다. 라벨을 줄이세요`);
    const left = (i % 2 === 0) === (side0 === 'left');
    return {text, size, left, y: INCOME.TOP + Math.floor(i / 2) * row, t: it.t};
  });
  return {lines, row, total, totalY: bottom - totalH + 10, bottom};
};
const cubicOut = (u: number) => 1 - (1 - Math.max(0, Math.min(1, u))) ** 3;
// 항목은 2프레임(0.067초) 팝, 합계는 cubic-out 0.39초 (레퍼런스: 항목 한 프레임, 합계 cubic-out 0.39초)
export const incomeItemP = (t: number, it: any) => Math.max(0, Math.min(1, (t - it.t) / INCOME.POP));
export const incomeTotalP = (t: number, e: any) => (e.total ? cubicOut((t - e.total.t) / INCOME.TOTAL_IN) * (t >= e.total.t ? 1 : 0) : 0);
// ── 순수 함수 끝 ──

const F = 'Pretendard', RED = '#E8202A';
// outline 은 Wings 에서 오고 Wings 가 이 파일을 불러오므로(순환) 모듈 맨 위에서 부르면 초기화 전 오류 → 함수로
// 레퍼런스: 흰 글 + 검은 테두리 바깥에 노란 번짐이 뚜렷함(1차 렌더 22px 한 겹은 거의 안 보임 → 세 겹)
const glow = () => `${outline(4, '#111')}, 0 0 10px #FFD400, 0 0 20px #FFD400, 0 0 34px rgba(255,212,0,.85)`;

export const Income: React.FC<{e: Ev}> = ({e}) => {
  const L = incomeLayout(e);
  const {t, pout} = useInOut(e.t0, e.t1, 0.1, 0.2);
  const g = incomeTotalP(t, e);
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: pout}}>
      {L.lines.map((l, i) => {
        const p = incomeItemP(t, l);
        return p <= 0 ? null : (
          <div key={i} style={{position: 'absolute', top: l.y, ...(l.left ? {left: INCOME.M} : {right: INCOME.M}), fontWeight: 900, fontSize: l.size, color: '#fff', whiteSpace: 'nowrap',
            letterSpacing: -1, textShadow: glow(), opacity: p, transform: `scale(${1.15 - 0.15 * p})`, transformOrigin: l.left ? '0 50%' : '100% 50%'}}>{l.text}</div>
        );
      })}
      {g > 0 ? (
        <div style={{position: 'absolute', left: 0, right: 0, top: L.totalY, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: INCOME.TOTAL_GAP}}>
          <div style={{width: textW(e.total.text, L.total) + 120, height: INCOME.BAR, background: RED, transform: `scaleX(${g})`, boxShadow: '0 4px 12px rgba(0,0,0,.35)'}} />
          <div style={{fontWeight: 900, fontStyle: 'italic', fontSize: L.total, lineHeight: 1.05, color: '#fff', letterSpacing: -3, whiteSpace: 'nowrap',
            textShadow: `${outline(5, '#111')}, 0 10px 30px rgba(0,0,0,.5)`, opacity: Math.min(1, g * 1.4), transform: `scale(${0.7 + 0.3 * g})`}}>{e.total.text}</div>
          <div style={{width: textW(e.total.text, L.total) + 120, height: INCOME.BAR, background: RED, transform: `scaleX(${g})`, boxShadow: '0 4px 12px rgba(0,0,0,.35)'}} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
