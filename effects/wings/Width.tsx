/*
 * Width.tsx — 글자 폭 실측표와 줄 나누기·크기 맞추기·발화 검사 (Burst.tsx · Tag.tsx · Recall.tsx 가 같이 쓴다. React 없음)
 * 근거: research/findings/2026-12-29_propsqc_fonts.md (글꼴 파일 hmtx 실측). ASCII 95자는 D:/video-lab-work/night1229/fx2/bin/widths.py 로
 *       Pretendard-Black.otf · batang.ttc(0번)에서 다시 잰 advance(1/1000 em). 한글은 Pretendard 0.864em(전 글자 같음), Batang 1.0em.
 * 입력: 글, 글자 크기(px), 글꼴('P' = Pretendard, 'S' = Batang 명조), 글자 사이(letterSpacing px), 명조 굵게 여부.
 * 출력: px 폭. 커닝은 빼고 잰다(실제가 조금 좁다 → 넘침 쪽으로 안전).
 * 쓰는 때: 새 효과의 넘침 검사. 편집기 fit.ts em() 은 Pretendard 한글을 0.94em 로 넉넉히 잡아 카드 오른쪽이 5~10% 빈다(fx 정지 화면) → 실측으로 바꿈.
 * 시험: tests/test_burst.mjs · test_tag.mjs · test_recall.mjs 가 이 파일 전체를 함께 실행한다.
 */
// Pretendard 900. 800·700 은 이보다 최대 0.032em 좁아서 900 값을 쓰면 넘침 쪽으로 안전하다
const P900 = '218,340,375,642,646,1024,674,195,423,423,584,671,307,460,301,396,703,488,626,654,679,647,663,592,668,663,301,301,671,671,671,577,871,767,647,744,711,603,567,749,728,281,568,690,554,903,704,771,636,772,646,646,664,702,767,1055,734,737,671,423,396,423,483,477,482,572,625,586,625,589,388,628,625,283,283,586,283,910,624,605,627,627,417,567,391,627,585,847,576,585,572,423,389,423,671'.split(',').map(Number);
// Batang 400 (명조). 굵게(700)는 Chrome 이 흉내 내며 글자마다 +0.0131em (propsqc_fonts 1절)
const BAT = '333,312,417,623,561,855,833,250,377,377,500,833,292,625,292,375,596,596,596,596,596,596,596,596,596,596,333,333,625,625,625,500,1000,736,708,708,734,672,645,740,766,326,426,746,639,895,775,736,654,738,672,625,750,775,750,945,688,686,625,500,1000,500,500,500,583,542,576,542,576,576,365,583,574,289,292,572,292,846,570,583,574,574,439,520,359,566,572,809,605,588,500,500,583,500,750'.split(',').map(Number);
const XP: Record<string, number> = {'·': 0.301, '→': 0.928, '★': 0.966, '①': 0.91, '×': 0.671, '…': 0.902, '‘': 0.291, '’': 0.291, '“': 0.516, '”': 0.516};
const XS: Record<string, number> = {'·': 0.333, '→': 1, '★': 1, '①': 1, '×': 0.812, '…': 1, '‘': 0.292, '’': 0.292, '“': 0.5, '”': 0.5};
const EMOJI = /\p{Extended_Pictographic}/u;
// 한 글자 폭(em). 이모지는 어느 글꼴 옆이든 Segoe UI Emoji 1.373em. 표에 없는 글자는 1em(넉넉히)
export const chW = (c: string, font = 'P') => {
  const k = c.codePointAt(0) ?? 32;
  if (k === 0xfe0f || k === 0x200d) return 0;
  if (k >= 32 && k <= 126) return (font === 'S' ? BAT : P900)[k - 32] / 1000;
  if ((k >= 0xac00 && k <= 0xd7a3) || (k >= 0x3131 && k <= 0x318e)) return font === 'S' ? 1 : 0.864;
  if (EMOJI.test(c)) return 1.373;
  return (font === 'S' ? XS : XP)[c] ?? 1;
};
// shortcut: ZWJ 이모지(👨‍👩‍👧)는 글자마다 1.373em 으로 더한다(실제는 한 글리프) → 넓게 잡힘. 쓸 일이 생기면 묶음 단위로
export const textW = (s: string, size: number, font = 'P', ls = 0, bold = false) =>
  [...String(s)].reduce((n, c) => n + chW(c, font) * size + ls + (font === 'S' && bold ? 0.0131 * size : 0), 0);

// 폭 W 에 줄 나누기(어절 단위, \n 유지, W 보다 긴 어절은 글자 단위)
export const wrapW = (text: string, size: number, W: number, font = 'P', ls = 0, bold = false) => {
  const out: string[] = [];
  const fits = (s: string) => textW(s, size, font, ls, bold) <= W;
  for (const para of String(text).split('\n')) {
    let cur = '';
    for (const word of para.split(' ').filter((w) => w !== '')) {
      const next = cur ? `${cur} ${word}` : word;
      if (fits(next)) { cur = next; continue; }
      if (cur) out.push(cur);
      cur = '';
      for (const ch of [...word]) {
        if (!fits(cur + ch) && cur) { out.push(cur); cur = ''; }
        cur += ch;
      }
    }
    out.push(cur);
  }
  return out;
};
// 큰 크기부터 1px 씩 줄여 maxLines 줄 안에 들어가는 첫 크기. 못 넣으면 fits=false (렌더를 멈출지는 부르는 쪽이 정한다)
export const fitLines = (text: string, W: number, maxLines: number, base: number, min: number, font = 'P', ls = 0, bold = false) => {
  for (let s = base; s >= min; s--) {
    const lines = wrapW(text, s, W, font, ls, bold);
    if (lines.length <= maxLines) return {size: s, lines, fits: true};
  }
  return {size: min, lines: wrapW(text, min, W, font, ls, bold), fits: false};
};
// 줄 수는 그대로 두고 가장 좁은 폭으로 다시 나눈다(말풍선처럼 줄 길이가 고르게 보이게). \n 이 있으면 손댄 대로 둔다
export const balance = (text: string, size: number, W: number, font = 'P', ls = 0) => {
  const n = wrapW(text, size, W, font, ls).length;
  if (n <= 1 || String(text).includes('\n')) return wrapW(text, size, W, font, ls);
  let lo = 0, hi = W;
  while (hi - lo > 2) { const m = (lo + hi) / 2; if (wrapW(text, size, m, font, ls).length <= n) hi = m; else lo = m; }
  return wrapW(text, size, hi, font, ls);
};

// 실제로 말한 말인지: props.words(타임라인 초 {w,s,e})에서 t ±win 초 안 단어를 이어 붙인 글의 연속 조각. 띄어쓰기·문장부호만 무시 (Myth.tsx 와 같은 규칙)
export const norm = (s: string) => String(s ?? '').replace(/[\s.,!?·~'"“”‘’()\[\]\-…:;]/g, '');
export const saidNear = (text: string, t0: number, t1: number, words: {w: string; s: number; e: number}[] | undefined, win = 3) =>
  Array.isArray(words) && words.length > 0 &&
  norm(words.filter((w) => w.e >= t0 - win && w.s <= t1 + win).sort((a, b) => a.s - b.s).map((w) => w.w).join('')).includes(norm(text));
// t0~t1 에 0.15초 넘게 겹치는 말 자막 (말풍선·암전 한마디가 뜬 동안에는 같은 말이 아래 자막으로 두 번 나오지 않게 끈다)
export const subsDuring = (subs: {t0: number; t1: number; text: string}[] | undefined, t0: number, t1: number) =>
  (subs ?? []).filter((s) => Math.min(s.t1, t1) - Math.max(s.t0, t0) > 0.15);
// 0~1 사이 고정 난수(같은 글이면 같은 모양): 가시 길이·연기 위치용
export const rnd = (seed: number) => { const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x); };
export const hash = (s: string) => [...String(s)].reduce((h, c) => (h * 31 + (c.codePointAt(0) ?? 0)) % 100003, 7);
