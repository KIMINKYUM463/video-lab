"""썸네일 픽셀 점검. python check_thumbnail.py 썸네일1.png [썸네일2.jpg ...]
typo_measure.py(같은 폴더)로 글자 줄을 재고 SKILL.md '픽셀 실측 규격'과 비교한다. 필요: pip install easyocr opencv-python
규격 근거: references/validation.md (무료·부업 채널, 같은 채널 안 비교)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import easyocr, typo_measure as tm

# (키, 이름, 판정 함수 -> (기호, 설명))
def rule_head(v):
    if v >= 18 and v <= 25: return "OK", "18~25% 안"
    if v < 15: return "X", "15% 미만: 0.60~0.79배 구간. 헤드라인을 키우세요"
    if v < 18: return "△", "조금 작음: 18% 이상 권장"
    return "△", "25% 초과: 큰 건 괜찮지만 글자 수가 잘리지 않는지 확인"
def rule_area(v):
    if 30 <= v <= 40: return "OK", "30~40% 안"
    if v < 22: return "X", "22% 미만: 글자가 너무 적음"
    if v < 30: return "△", "30% 이상 권장"
    return "△", "40% 초과: 그림이 묻히지 않는지 확인"
def rule_adv(v):
    if v >= 0.86: return "X", "자간 넓음(≥0.86): 부업 장르 0.48배. 자간을 줄이세요"
    if 0.70 <= v <= 0.78: return "OK", "0.70~0.78 안"
    return "△", "범위 밖이지만 성과 차이는 작음"
def rule_lg(v):
    if -0.15 <= v <= -0.09: return "OK", "줄이 살짝 겹치는 촘촘한 행간"
    return "△", "-15%~-9% 권장(부업 1.26배 ☆)"
def rule_ratio(v):
    return ("OK", "7배 이상: 헤드라인이 확실히 주인공") if v >= 7 else ("△", "보조 글자와 크기 차를 7배 이상 권장")
def rule_cy(v):
    return ("X", "헤드라인 중심이 아래 73~84% 띠: 0.86배 ☆. 시간 표시와 겹침") if 0.73 <= v < 0.84 else ("OK", "")
RULES = [("head_h_pct", "헤드라인 높이 %", rule_head), ("text_area_pct", "글자 면적 %", rule_area),
         ("advance", "글자당 가로폭 ÷ 높이", rule_adv), ("line_gap", "행간 ÷ 높이", rule_lg),
         ("size_ratio", "최대/최소 글자 크기비", rule_ratio), ("head_cy", "헤드라인 세로 위치", rule_cy)]

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    tm.reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
    for path in sys.argv[1:]:
        r = tm.measure(path)
        print(f"\n## {os.path.basename(path)}")
        if r is None: print("이미지를 열 수 없음"); continue
        if not r.get("n_lines"): print("X 글자를 찾지 못함: 무료·부업 장르는 글자 있는 썸네일이 기본"); continue
        bad = warn = 0
        for k, name, f in RULES:
            v = r.get(k)
            if v in ("", None): continue
            mark, msg = f(float(v)); bad += mark == "X"; warn += mark == "△"
            print(f"{mark:>2}  {name}: {float(v):.2f}  {msg}")
        print(f"→ 고칠 것 {bad}개, 권장 {warn}개" if bad else f"→ 필수 통과 (권장 {warn}개)")
