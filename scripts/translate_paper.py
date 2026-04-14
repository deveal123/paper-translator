#!/usr/bin/env python3
"""
translate_paper.py — 논문 번역 메인 파이프라인

사용법:
    python translate_paper.py paper.pdf [--output DIR] [--mode full|summary|auto]
                                        [--register] [--skip-figures]
"""

import sys
import os
import json
import argparse
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from check_copyright import check_copyright
from extract_text import process_paper as extract_text
from extract_figures import process_figures as extract_figures
from build_markdown import build_markdown


def run_pipeline(pdf_path: str, output_dir: str, mode: str = "auto",
                 register: bool = False, skip_figures: bool = False):
    if not os.path.exists(pdf_path):
        print(f"ERROR: 파일 없음: {pdf_path}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    start_time = time.time()

    # 1단계: 저작권
    copyright_result = check_copyright(pdf_path)
    copyright_path = os.path.join(output_dir, "copyright.json")
    with open(copyright_path, "w", encoding="utf-8") as f:
        json.dump(copyright_result, f, ensure_ascii=False, indent=2)

    if mode == "auto":
        mode = "full" if copyright_result["recommendation"] == "full_translation" else "summary"

    # 2단계: 텍스트
    text_result = extract_text(pdf_path, output_dir)

    # 3단계: Figure
    if not skip_figures:
        extract_figures(pdf_path, output_dir)

    # 4단계: Markdown
    md_path = build_markdown(output_dir, mode)

    elapsed = time.time() - start_time
    print(f"done: {md_path} (copyright={copyright_result['status']}, mode={mode}, {elapsed:.1f}s)")

    if register:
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
                print(f"registered: [{paper_id}] {title}")
            else:
                print(f"already registered: [{paper_id}]")
        except Exception as e:
            print(f"register failed: {e}")


def main():
    parser = argparse.ArgumentParser(description="논문 PDF → 한국어 Markdown 번역")
    parser.add_argument("pdf_path")
    parser.add_argument("--output", "-o", default=None)
    parser.add_argument("--mode", "-m", choices=["auto", "full", "summary"], default="auto")
    parser.add_argument("--register", "-r", action="store_true")
    parser.add_argument("--skip-figures", action="store_true")
    args = parser.parse_args()

    if args.output is None:
        base = os.path.splitext(os.path.basename(args.pdf_path))[0]
        args.output = f"{base}_output"

    run_pipeline(args.pdf_path, args.output, args.mode, args.register, args.skip_figures)


if __name__ == "__main__":
    main()
