#!/usr/bin/env python3
"""
translate_paper.py — 논문 번역 메인 파이프라인

PDF 하나를 입력받아 전체 프로세스를 순차 실행:
    1. PDF 분석 + 저작권 판별
    2. 텍스트 추출 + 수식 감지
    3. Figure 추출
    4. Markdown 번역본 조립

사용법:
    python translate_paper.py paper.pdf [--output output_dir] [--mode full|summary|auto]
    python translate_paper.py paper.pdf --register  # 번역 후 Related Work 그래프에 등록

옵션:
    --output DIR     출력 디렉토리 (기본: paper_output/)
    --mode MODE      번역 모드 (auto=저작권 자동 판별, full=전문번역, summary=요약)
    --register       번역 후 Related Work 그래프에 논문 등록
    --skip-figures   Figure 추출 건너뛰기
"""

import sys
import os
import json
import argparse
import time

# 스크립트 디렉토리를 path에 추가
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from check_copyright import check_copyright
from extract_text import process_paper as extract_text
from extract_figures import process_figures as extract_figures
from build_markdown import build_markdown


def print_banner():
    print("""
╔══════════════════════════════════════════════════╗
║          📄 Paper Translator Skill               ║
║          논문 PDF → 한국어 Markdown 번역           ║
╚══════════════════════════════════════════════════╝
    """)


def print_step(step_num: int, total: int, description: str):
    bar = "█" * step_num + "░" * (total - step_num)
    print(f"\n[{bar}] 단계 {step_num}/{total}: {description}")
    print("=" * 60)


def run_pipeline(pdf_path: str, output_dir: str, mode: str = "auto",
                 register: bool = False, skip_figures: bool = False):
    """메인 파이프라인 실행."""

    if not os.path.exists(pdf_path):
        print(f"❌ 파일을 찾을 수 없습니다: {pdf_path}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    total_steps = 4 if not skip_figures else 3
    start_time = time.time()

    print_banner()
    print(f"📂 입력: {pdf_path}")
    print(f"📁 출력: {output_dir}")
    print(f"🔧 모드: {mode}")
    print()

    # ─── 1단계: 저작권 판별 ───
    step = 1
    print_step(step, total_steps, "저작권 판별")

    copyright_result = check_copyright(pdf_path)
    copyright_path = os.path.join(output_dir, "copyright.json")
    with open(copyright_path, "w", encoding="utf-8") as f:
        json.dump(copyright_result, f, ensure_ascii=False, indent=2)

    status_emoji = "✅" if copyright_result["status"] == "open" else "⚠️"
    print(f"\n{status_emoji} 저작권 상태: {copyright_result['status']} "
          f"(확신도: {copyright_result['confidence']})")
    print(f"   {copyright_result['note']}")

    # 모드 결정
    if mode == "auto":
        mode = "full" if copyright_result["recommendation"] == "full_translation" else "summary"
    print(f"   → 번역 모드: {'전문 번역' if mode == 'full' else '요약 번역'}")

    # ─── 2단계: 텍스트 추출 ───
    step += 1
    print_step(step, total_steps, "텍스트 추출 + 수식 감지")

    text_result = extract_text(pdf_path, output_dir)
    section_count = len(text_result.get("sections", []))
    ref_count = len(text_result.get("references", []))
    math_count = sum(
        len(s.get("math_regions", []))
        for s in text_result.get("sections", [])
    )
    print(f"\n   📊 추출 결과: {section_count}개 섹션, {math_count}개 수식, {ref_count}개 참고문헌")

    # ─── 3단계: Figure 추출 (선택) ───
    if not skip_figures:
        step += 1
        print_step(step, total_steps, "Figure 이미지 추출")

        figure_result = extract_figures(pdf_path, output_dir)
        fig_count = figure_result.get("total_figures", 0)
        caption_count = len(figure_result.get("captions", []))
        print(f"\n   🖼️  추출 결과: {fig_count}개 이미지, {caption_count}개 캡션")

    # ─── 4단계: Markdown 조립 ───
    step += 1
    print_step(step, total_steps, "Markdown 번역본 생성")

    md_path = build_markdown(output_dir, mode)

    # ─── 완료 ───
    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"✅ 파이프라인 완료! ({elapsed:.1f}초)")
    print(f"\n📁 출력 파일:")
    print(f"   📝 번역본:    {md_path}")
    print(f"   📋 텍스트:    {os.path.join(output_dir, 'sections.json')}")
    print(f"   ©️  저작권:    {copyright_path}")
    if not skip_figures:
        print(f"   🖼️  Figure:    {os.path.join(output_dir, 'figures')}/")
    print()

    # ─── Related Work 등록 (선택) ───
    if register:
        print("📎 Related Work 그래프에 등록 중...")
        try:
            from related_graph import load_graph, save_graph, generate_id

            graph = load_graph()
            metadata = text_result.get("metadata", {})
            title = metadata.get("title", os.path.basename(pdf_path))
            paper_id = generate_id(title)

            if paper_id not in graph["nodes"]:
                graph["nodes"][paper_id] = {
                    "id": paper_id,
                    "title": title,
                    "authors": metadata.get("author", ""),
                    "year": None,
                    "tags": [],
                    "abstract_summary": "",
                    "source_file": os.path.basename(pdf_path),
                    "translated_file": md_path,
                    "added": __import__("datetime").datetime.now().isoformat(),
                }
                save_graph(graph)
                print(f"   ✅ 등록 완료: [{paper_id}] {title}")
            else:
                print(f"   ⚠️  이미 등록됨: [{paper_id}]")
        except Exception as e:
            print(f"   ❌ 등록 실패: {e}")

    print("""
╔══════════════════════════════════════════════════╗
║  💡 다음 단계:                                    ║
║                                                   ║
║  1. translated_paper.md를 열어                     ║
║     <!-- TRANSLATE: ... --> 주석의 원문을           ║
║     Claude에게 번역 요청하세요.                     ║
║                                                   ║
║  2. Related Work 등록:                             ║
║     python related_graph.py add                   ║
║     python related_graph.py link id1 id2 cites    ║
║                                                   ║
║  3. 그래프 시각화:                                  ║
║     python related_graph.py export --format dot   ║
╚══════════════════════════════════════════════════╝
    """)


def main():
    parser = argparse.ArgumentParser(description="논문 PDF → 한국어 Markdown 번역")
    parser.add_argument("pdf_path", help="번역할 PDF 파일 경로")
    parser.add_argument("--output", "-o", default=None, help="출력 디렉토리")
    parser.add_argument("--mode", "-m", choices=["auto", "full", "summary"],
                       default="auto", help="번역 모드 (기본: auto)")
    parser.add_argument("--register", "-r", action="store_true",
                       help="Related Work 그래프에 등록")
    parser.add_argument("--skip-figures", action="store_true",
                       help="Figure 추출 건너뛰기")

    args = parser.parse_args()

    if args.output is None:
        base = os.path.splitext(os.path.basename(args.pdf_path))[0]
        args.output = f"{base}_output"

    run_pipeline(
        pdf_path=args.pdf_path,
        output_dir=args.output,
        mode=args.mode,
        register=args.register,
        skip_figures=args.skip_figures,
    )


if __name__ == "__main__":
    main()
