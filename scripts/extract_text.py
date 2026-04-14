#!/usr/bin/env python3
"""
extract_text.py — PDF에서 텍스트를 추출하고 수식을 감지/LaTeX 변환한다.

사용법:
    python extract_text.py paper.pdf [output_dir]

출력:
    - sections.json: 섹션별로 분리된 텍스트와 수식 정보
"""

import sys
import os
import re
import json
import pdfplumber
from pypdf import PdfReader


# 논문 섹션 패턴 (번호 있는/없는 헤딩)
SECTION_PATTERNS = [
    # "1. Introduction", "2 Related Work", "III. METHOD"
    r"^(?:\d+\.?\s+|[IVX]+\.?\s+)(Abstract|Introduction|Related\s*Work|Background|"
    r"Methodology|Method|Methods|Approach|Model|Framework|Architecture|"
    r"Experiment|Experiments|Evaluation|Results|Discussion|"
    r"Conclusion|Conclusions|Future\s*Work|Acknowledgment|Acknowledgements|"
    r"References|Bibliography|Appendix|Supplementary)",
    # 번호 없는 헤딩
    r"^(ABSTRACT|INTRODUCTION|RELATED\s*WORK|BACKGROUND|"
    r"METHODOLOGY|METHOD|METHODS|APPROACH|EXPERIMENTS?|"
    r"EVALUATION|RESULTS|DISCUSSION|CONCLUSIONS?|REFERENCES|APPENDIX)",
]

# 수식 감지용 패턴
MATH_INDICATORS = [
    r"[∑∏∫∂∇∆√∞≈≠≤≥±∓×÷∝∀∃∈∉⊂⊃⊆⊇∪∩∧∨¬⇒⇔→←↑↓]",
    r"[αβγδεζηθικλμνξπρστυφχψω]",
    r"[ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΠΡΣΤΥΦΧΨΩ]",
    r"\b(argmax|argmin|max|min|sup|inf|lim|log|exp|sin|cos|tan|det)\b",
    r"[_^]{",  # TeX-like subscript/superscript
    r"\\\w+\{",  # TeX commands
]

# 수식 번호 패턴
EQUATION_NUMBER_PATTERN = r"\((\d+)\)\s*$"


def extract_text_by_page(pdf_path: str) -> list:
    """pdfplumber로 페이지별 텍스트 추출."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            # 테이블도 추출 시도
            tables = page.extract_tables() or []
            pages.append({
                "page_number": i + 1,
                "text": text,
                "tables": tables,
                "width": float(page.width),
                "height": float(page.height),
            })
    return pages


def detect_math_regions(text: str) -> list:
    """텍스트에서 수식으로 보이는 영역을 감지."""
    math_regions = []
    lines = text.split("\n")

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        # 수학 기호 밀도 체크
        math_char_count = 0
        for pattern in MATH_INDICATORS:
            math_char_count += len(re.findall(pattern, stripped))

        # 수식 라인 판별 조건
        is_math = False
        ratio = math_char_count / max(len(stripped), 1)

        # 1) 수학 기호 밀도가 높은 라인
        if ratio > 0.15 and math_char_count >= 3:
            is_math = True
        # 2) 수식 번호가 있는 라인
        elif re.search(EQUATION_NUMBER_PATTERN, stripped):
            is_math = True
        # 3) 짧고 특수문자가 많은 라인 (독립 수식)
        elif len(stripped) < 80 and ratio > 0.1 and math_char_count >= 2:
            is_math = True

        if is_math:
            eq_num_match = re.search(EQUATION_NUMBER_PATTERN, stripped)
            math_regions.append({
                "line_index": i,
                "text": stripped,
                "equation_number": eq_num_match.group(1) if eq_num_match else None,
                "math_density": round(ratio, 3),
            })

    return math_regions


def split_into_sections(pages: list) -> list:
    """페이지별 텍스트를 논문 섹션으로 분리."""
    full_text = "\n".join(p["text"] for p in pages)
    lines = full_text.split("\n")

    sections = []
    current_section = {"title": "Header", "lines": [], "math_regions": []}

    for i, line in enumerate(lines):
        stripped = line.strip()

        # 섹션 헤딩 감지
        is_heading = False
        for pattern in SECTION_PATTERNS:
            if re.match(pattern, stripped, re.IGNORECASE):
                is_heading = True
                break

        if is_heading and current_section["lines"]:
            # 현재 섹션 저장
            current_section["text"] = "\n".join(current_section["lines"])
            current_section["math_regions"] = detect_math_regions(current_section["text"])
            sections.append(current_section)
            current_section = {"title": stripped, "lines": [], "math_regions": []}
        else:
            current_section["lines"].append(line)

    # 마지막 섹션 저장
    if current_section["lines"]:
        current_section["text"] = "\n".join(current_section["lines"])
        current_section["math_regions"] = detect_math_regions(current_section["text"])
        sections.append(current_section)

    return sections


def extract_references(text: str) -> list:
    """참고문헌 섹션에서 개별 참고문헌 추출."""
    refs = []
    # [1], [2] 형태의 참고문헌 번호
    ref_pattern = r"\[(\d+)\]\s*(.+?)(?=\[\d+\]|\Z)"
    matches = re.findall(ref_pattern, text, re.DOTALL)

    for num, content in matches:
        content = " ".join(content.split())  # 공백 정규화
        refs.append({
            "number": int(num),
            "text": content.strip(),
        })

    # 번호 형태가 아닌 경우 (1. Author, ... 형태)
    if not refs:
        ref_pattern2 = r"(\d+)\.\s+(.+?)(?=\d+\.\s|\Z)"
        matches2 = re.findall(ref_pattern2, text, re.DOTALL)
        for num, content in matches2:
            content = " ".join(content.split())
            refs.append({
                "number": int(num),
                "text": content.strip(),
            })

    return refs


def process_paper(pdf_path: str, output_dir: str = None) -> dict:
    """논문 PDF를 처리하여 구조화된 데이터를 반환."""
    if output_dir is None:
        output_dir = os.path.splitext(pdf_path)[0] + "_output"
    os.makedirs(output_dir, exist_ok=True)

    print(f"[1/4] 페이지별 텍스트 추출 중... ({pdf_path})")
    pages = extract_text_by_page(pdf_path)
    print(f"      → {len(pages)}페이지 추출 완료")

    print("[2/4] 섹션 분리 중...")
    sections = split_into_sections(pages)
    print(f"      → {len(sections)}개 섹션 감지")

    print("[3/4] 수식 영역 감지 중...")
    total_math = sum(len(s["math_regions"]) for s in sections)
    print(f"      → {total_math}개 수식 라인 감지")

    print("[4/4] 참고문헌 추출 중...")
    references = []
    for section in sections:
        title_lower = section["title"].lower()
        if "reference" in title_lower or "bibliography" in title_lower:
            references = extract_references(section["text"])
            break
    print(f"      → {len(references)}개 참고문헌 추출")

    # 메타데이터 추출
    reader = PdfReader(pdf_path)
    meta = reader.metadata or {}

    result = {
        "source_file": os.path.basename(pdf_path),
        "total_pages": len(pages),
        "metadata": {
            "title": str(meta.title or ""),
            "author": str(meta.author or ""),
            "subject": str(meta.subject or ""),
        },
        "sections": [
            {
                "title": s["title"],
                "text": s["text"],
                "math_regions": s["math_regions"],
                "char_count": len(s["text"]),
            }
            for s in sections
        ],
        "references": references,
        "tables_by_page": {
            str(p["page_number"]): p["tables"]
            for p in pages
            if p["tables"]
        },
    }

    # JSON 저장
    output_path = os.path.join(output_dir, "sections.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 결과 저장: {output_path}")

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python extract_text.py <pdf_path> [output_dir]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    process_paper(pdf_path, output_dir)
