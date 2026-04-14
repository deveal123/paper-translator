#!/usr/bin/env python3
"""
build_markdown.py — 추출된 데이터를 종합하여 번역본 Markdown을 생성한다.

사용법:
    python build_markdown.py <output_dir> [--mode full|summary]

입력:
    output_dir/sections.json   — extract_text.py 결과
    output_dir/figures.json    — extract_figures.py 결과
    output_dir/copyright.json  — check_copyright.py 결과

출력:
    output_dir/translated_paper.md
"""

import sys
import os
import json
import re
from datetime import datetime


SECTION_TITLE_MAP = {
    "abstract": "초록 (Abstract)",
    "introduction": "서론 (Introduction)",
    "related work": "관련 연구 (Related Work)",
    "background": "배경 (Background)",
    "methodology": "방법론 (Methodology)",
    "method": "방법 (Method)",
    "methods": "방법 (Methods)",
    "approach": "접근법 (Approach)",
    "model": "모델 (Model)",
    "framework": "프레임워크 (Framework)",
    "architecture": "아키텍처 (Architecture)",
    "experiment": "실험 (Experiment)",
    "experiments": "실험 (Experiments)",
    "evaluation": "평가 (Evaluation)",
    "results": "결과 (Results)",
    "discussion": "논의 (Discussion)",
    "conclusion": "결론 (Conclusion)",
    "conclusions": "결론 (Conclusions)",
    "future work": "향후 연구 (Future Work)",
    "acknowledgment": "감사의 글 (Acknowledgment)",
    "acknowledgements": "감사의 글 (Acknowledgements)",
    "references": "참고문헌 (References)",
    "appendix": "부록 (Appendix)",
}


def translate_section_title(title: str) -> str:
    """섹션 제목을 한국어로 매핑."""
    # 번호 제거 후 비교
    clean = re.sub(r"^[\dIVX]+\.?\s*", "", title).strip().lower()
    # 번호 보존
    num_match = re.match(r"^([\dIVX]+\.?\s*)", title)
    prefix = num_match.group(1) if num_match else ""

    for key, kr_title in SECTION_TITLE_MAP.items():
        if key in clean:
            return f"{prefix}{kr_title}"

    return title  # 매핑 없으면 원문 유지


def format_math_line(text: str, eq_number: str = None) -> str:
    """수식 라인을 LaTeX 형식으로 변환."""
    # 이미 LaTeX 형식이면 그대로
    if text.strip().startswith("$") or text.strip().startswith("\\"):
        formatted = text.strip()
    else:
        formatted = text.strip()

    if eq_number:
        return f"$$\n{formatted} \\tag{{{eq_number}}}\n$$"
    else:
        return f"$$\n{formatted}\n$$"


def build_full_translation_md(sections: list, figures: list,
                               references: list, metadata: dict,
                               copyright_info: dict) -> str:
    """전문 번역 모드 Markdown 생성."""
    lines = []

    # 헤더
    title = metadata.get("title", "제목 없음")
    author = metadata.get("author", "저자 미상")

    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"**원제**: {title}")
    lines.append(f"**저자**: {author}")
    if metadata.get("subject"):
        lines.append(f"**주제**: {metadata['subject']}")
    lines.append(f"**저작권 상태**: ✅ 오픈 액세스 — 전문 번역")
    lines.append(f"**번역 일시**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # 번역 안내
    lines.append("> 💡 **번역 안내**: 이 문서는 오픈 액세스 논문의 전문 번역본입니다.")
    lines.append("> 전문 용어는 `영문(한국어)` 형태로 병기하였으며, 수식은 LaTeX로 표기하였습니다.")
    lines.append("")

    # 섹션별 내용
    for section in sections:
        kr_title = translate_section_title(section["title"])
        lines.append(f"## {kr_title}")
        lines.append("")

        text = section["text"]
        math_lines = {m["line_index"] for m in section.get("math_regions", [])}
        math_map = {m["line_index"]: m for m in section.get("math_regions", [])}

        text_lines = text.split("\n")
        for i, line in enumerate(text_lines):
            if i in math_lines:
                eq_num = math_map[i].get("equation_number")
                lines.append("")
                lines.append(format_math_line(line, eq_num))
                lines.append("")
            else:
                # 일반 텍스트 — Claude가 번역할 원문으로 표시
                if line.strip():
                    lines.append(f"<!-- TRANSLATE: {line.strip()} -->")
                    lines.append(f"{line.strip()}")
                    lines.append("")

        lines.append("")

    # Figure 섹션
    if figures:
        lines.append("---")
        lines.append("")
        lines.append("## 📊 Figure 목록")
        lines.append("")
        for fig in figures:
            fig_num = fig.get("figure_number", fig.get("index", "?"))
            caption = fig.get("caption", "캡션 없음")
            fname = fig.get("filename", "")
            lines.append(f"### Figure {fig_num}")
            lines.append(f"![Figure {fig_num}](figures/final/{fname})")
            lines.append(f"*{caption}*")
            lines.append("")
            lines.append(f"<!-- TRANSLATE_CAPTION: {caption} -->")
            lines.append("")

    # 참고문헌
    if references:
        lines.append("---")
        lines.append("")
        lines.append("## 📚 참고문헌 (References)")
        lines.append("")
        for ref in references:
            lines.append(f"{ref['number']}. {ref['text']}")
            lines.append("")

    # 푸터
    lines.append("---")
    lines.append("")
    lines.append(f"*이 번역은 {datetime.now().strftime('%Y-%m-%d')}에 "
                 f"paper-translator 스킬로 생성되었습니다.*")

    return "\n".join(lines)


def build_summary_translation_md(sections: list, figures: list,
                                  references: list, metadata: dict,
                                  copyright_info: dict) -> str:
    """요약 번역 모드 Markdown 생성 (저작권 보호 논문용)."""
    lines = []

    title = metadata.get("title", "제목 없음")
    author = metadata.get("author", "저자 미상")
    publisher = copyright_info.get("publisher", "미확인")

    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"**원제**: {title}")
    lines.append(f"**저자**: {author}")
    if metadata.get("subject"):
        lines.append(f"**주제**: {metadata['subject']}")
    lines.append(f"**출판사/저작권**: {publisher}")
    lines.append(f"**저작권 상태**: ⚠️ 저작권 보호 — 요약 모드")
    lines.append(f"**번역 일시**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # 요약 모드 안내
    lines.append("> ⚠️ **저작권 안내**: 이 논문은 저작권이 보호되는 출판물입니다.")
    lines.append("> 전문 번역 대신 **섹션별 핵심 요약**과 **주요 참고문헌**을 제공합니다.")
    lines.append("> 전문은 원본 논문을 참조하세요.")
    lines.append("")

    # 핵심 기여점 (있으면)
    lines.append("## 🎯 핵심 기여점 (Key Contributions)")
    lines.append("")
    lines.append("<!-- Claude가 논문 분석 후 3~5개 핵심 기여점을 여기에 작성 -->")
    lines.append("1. ")
    lines.append("2. ")
    lines.append("3. ")
    lines.append("")

    # 섹션별 요약
    for section in sections:
        kr_title = translate_section_title(section["title"])
        char_count = section.get("char_count", len(section.get("text", "")))

        lines.append(f"## {kr_title}")
        lines.append(f"*원문 길이: ~{char_count}자*")
        lines.append("")

        # 수식이 있으면 핵심 수식 표시
        math_regions = section.get("math_regions", [])
        important_math = [m for m in math_regions if m.get("equation_number")]

        if important_math:
            lines.append("### 핵심 수식")
            lines.append("")
            for m in important_math[:5]:  # 최대 5개
                lines.append(format_math_line(m["text"], m["equation_number"]))
                lines.append("")

        lines.append("### 요약")
        lines.append("")
        lines.append(f"<!-- SUMMARIZE_SECTION: 아래는 원문 텍스트. Claude가 3~5문장으로 요약 -->")
        lines.append(f"<!-- ORIGINAL_LENGTH: {char_count} chars -->")
        lines.append("")
        # 원문 첫 부분만 참조용으로 포함 (100자)
        preview = section.get("text", "")[:200].replace("\n", " ")
        lines.append(f"<!-- PREVIEW: {preview}... -->")
        lines.append("")
        lines.append("[섹션 요약이 여기에 들어갑니다]")
        lines.append("")

    # Figure 목록 (캡션만)
    if figures:
        lines.append("---")
        lines.append("")
        lines.append("## 📊 Figure 목록")
        lines.append("")
        for fig in figures:
            fig_num = fig.get("figure_number", fig.get("index", "?"))
            caption = fig.get("caption", "캡션 없음")
            fname = fig.get("filename", "")
            lines.append(f"### Figure {fig_num}")
            lines.append(f"![Figure {fig_num}](figures/final/{fname})")
            lines.append(f"*{caption}*")
            lines.append("")

    # 주요 참고문헌 (상위 항목)
    if references:
        lines.append("---")
        lines.append("")
        lines.append("## 📚 주요 참고문헌 (Key References)")
        lines.append("")
        lines.append("<!-- Claude가 본문에서 자주 인용된 참고문헌을 선별하여 중요도 표시 -->")
        lines.append("")
        for ref in references[:20]:  # 상위 20개
            lines.append(f"{ref['number']}. {ref['text']}")
            lines.append(f"   - **관련도**: <!-- HIGH/MEDIUM/LOW -->")
            lines.append(f"   - **인용 맥락**: <!-- 어떤 맥락에서 인용되었는지 -->")
            lines.append("")

    # 푸터
    lines.append("---")
    lines.append("")
    lines.append(f"*이 요약은 {datetime.now().strftime('%Y-%m-%d')}에 "
                 f"paper-translator 스킬로 생성되었습니다.*")
    lines.append(f"*⚠️ 저작권 보호 논문이므로 전문 번역이 아닌 요약본입니다.*")

    return "\n".join(lines)


def build_markdown(output_dir: str, mode: str = None) -> str:
    """Markdown 조립 메인 함수."""

    # 입력 파일 로드
    sections_path = os.path.join(output_dir, "sections.json")
    figures_path = os.path.join(output_dir, "figures.json")
    copyright_path = os.path.join(output_dir, "copyright.json")

    sections_data = {}
    figures_data = {}
    copyright_data = {}

    if os.path.exists(sections_path):
        with open(sections_path, "r", encoding="utf-8") as f:
            sections_data = json.load(f)

    if os.path.exists(figures_path):
        with open(figures_path, "r", encoding="utf-8") as f:
            figures_data = json.load(f)

    if os.path.exists(copyright_path):
        with open(copyright_path, "r", encoding="utf-8") as f:
            copyright_data = json.load(f)

    # 모드 결정
    if mode is None:
        mode = copyright_data.get("recommendation", "summary_mode")
    if mode in ("full_translation", "full"):
        mode = "full"
    else:
        mode = "summary"

    sections = sections_data.get("sections", [])
    figures = figures_data.get("figures", [])
    references = sections_data.get("references", [])
    metadata = sections_data.get("metadata", {})

    print(f"📝 Markdown 생성 모드: {'전문 번역' if mode == 'full' else '요약 번역'}")
    print(f"   섹션: {len(sections)}개, Figure: {len(figures)}개, 참고문헌: {len(references)}개")

    if mode == "full":
        md_content = build_full_translation_md(
            sections, figures, references, metadata, copyright_data
        )
    else:
        md_content = build_summary_translation_md(
            sections, figures, references, metadata, copyright_data
        )

    # 저장
    output_path = os.path.join(output_dir, "translated_paper.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"\n✅ Markdown 저장: {output_path}")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python build_markdown.py <output_dir> [--mode full|summary]")
        sys.exit(1)

    output_dir = sys.argv[1]
    mode = None
    if "--mode" in sys.argv:
        idx = sys.argv.index("--mode")
        if idx + 1 < len(sys.argv):
            mode = sys.argv[idx + 1]

    build_markdown(output_dir, mode)
