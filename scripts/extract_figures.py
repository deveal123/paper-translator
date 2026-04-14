#!/usr/bin/env python3
"""
extract_figures.py — PDF에서 Figure 이미지를 추출한다.

사용법:
    python extract_figures.py paper.pdf [output_dir]

기능:
    1. 래스터 이미지 추출 (pdfimages / PyMuPDF)
    2. 벡터 그래픽 페이지 래스터화 (pdftoppm)
    3. Figure 캡션 매핑
    4. 작은/무의미한 이미지 필터링
"""

import sys
import os
import re
import json
import subprocess
import shutil


MIN_IMAGE_SIZE_BYTES = 10_000    # 10KB 미만 이미지 제외
MIN_IMAGE_DIMENSION = 50          # 50px 미만 이미지 제외
RASTERIZE_DPI = 200               # 벡터 그래픽 래스터화 해상도


def extract_raster_images(pdf_path: str, output_dir: str) -> list:
    """pdfimages로 래스터 이미지 추출."""
    img_dir = os.path.join(output_dir, "raw")
    os.makedirs(img_dir, exist_ok=True)

    # 이미지 목록 조회
    result = subprocess.run(
        ["pdfimages", "-list", pdf_path],
        capture_output=True, text=True
    )

    image_info = []
    if result.returncode == 0:
        lines = result.stdout.strip().split("\n")
        if len(lines) > 1:
            for line in lines[2:]:  # 헤더 2줄 스킵
                parts = line.split()
                if len(parts) >= 7:
                    image_info.append({
                        "page": int(parts[0]),
                        "width": int(parts[3]),
                        "height": int(parts[4]),
                        "color": parts[5] if len(parts) > 5 else "",
                        "type": parts[2] if len(parts) > 2 else "",
                    })

    # PNG로 추출
    prefix = os.path.join(img_dir, "fig")
    subprocess.run(
        ["pdfimages", "-png", pdf_path, prefix],
        capture_output=True
    )

    # 추출된 파일 목록
    extracted = []
    for fname in sorted(os.listdir(img_dir)):
        fpath = os.path.join(img_dir, fname)
        if not os.path.isfile(fpath):
            continue

        fsize = os.path.getsize(fpath)
        if fsize < MIN_IMAGE_SIZE_BYTES:
            os.remove(fpath)  # 작은 이미지 제거
            continue

        extracted.append({
            "filename": fname,
            "path": fpath,
            "size_bytes": fsize,
            "source": "raster",
        })

    return extracted


def rasterize_figure_pages(pdf_path: str, output_dir: str, figure_pages: list) -> list:
    """특정 페이지를 래스터화하여 Figure로 저장."""
    raster_dir = os.path.join(output_dir, "rasterized")
    os.makedirs(raster_dir, exist_ok=True)

    extracted = []
    for page_num in figure_pages:
        prefix = os.path.join(raster_dir, f"page_{page_num}")
        subprocess.run(
            ["pdftoppm", "-jpeg", "-r", str(RASTERIZE_DPI),
             "-f", str(page_num), "-l", str(page_num),
             pdf_path, prefix],
            capture_output=True
        )

        # pdftoppm 출력 파일 찾기
        for fname in os.listdir(raster_dir):
            if fname.startswith(f"page_{page_num}") and fname not in [
                e["filename"] for e in extracted
            ]:
                fpath = os.path.join(raster_dir, fname)
                extracted.append({
                    "filename": fname,
                    "path": fpath,
                    "size_bytes": os.path.getsize(fpath),
                    "source": "rasterized_page",
                    "page": page_num,
                })

    return extracted


def detect_figure_pages(pdf_path: str) -> list:
    """Figure 캡션이 있는 페이지를 감지."""
    try:
        import pdfplumber
    except ImportError:
        return []

    figure_pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            # "Figure N", "Fig. N", "Fig N" 패턴 찾기
            if re.search(r"(?:Figure|Fig\.?)\s*\d+", text, re.IGNORECASE):
                figure_pages.append(i + 1)

    return figure_pages


def extract_figure_captions(pdf_path: str) -> list:
    """Figure 캡션 텍스트를 추출."""
    try:
        import pdfplumber
    except ImportError:
        return []

    captions = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            # Figure 캡션 패턴
            caption_pattern = r"((?:Figure|Fig\.?)\s*\d+[.:]\s*.+?)(?:\n\n|\n(?=[A-Z\d])|\Z)"
            matches = re.findall(caption_pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                # 캡션 정리 (줄바꿈 → 공백)
                caption_text = " ".join(match.split())
                # Figure 번호 추출
                num_match = re.match(r"(?:Figure|Fig\.?)\s*(\d+)", caption_text, re.IGNORECASE)
                fig_num = int(num_match.group(1)) if num_match else None

                captions.append({
                    "figure_number": fig_num,
                    "caption": caption_text,
                    "page": i + 1,
                })

    return captions


def extract_with_pymupdf(pdf_path: str, output_dir: str) -> list:
    """PyMuPDF로 이미지 추출 (위치 정보 포함)."""
    try:
        import fitz
    except ImportError:
        return []

    mu_dir = os.path.join(output_dir, "pymupdf")
    os.makedirs(mu_dir, exist_ok=True)

    doc = fitz.open(pdf_path)
    extracted = []

    for page_idx, page in enumerate(doc):
        images = page.get_images(full=True)
        for img_idx, img in enumerate(images):
            xref = img[0]
            try:
                pix = fitz.Pixmap(doc, xref)
                # CMYK → RGB 변환
                if pix.n - pix.alpha > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)

                # 크기 필터
                if pix.width < MIN_IMAGE_DIMENSION or pix.height < MIN_IMAGE_DIMENSION:
                    continue

                fname = f"p{page_idx+1}_img{img_idx+1}.png"
                fpath = os.path.join(mu_dir, fname)
                pix.save(fpath)

                fsize = os.path.getsize(fpath)
                if fsize < MIN_IMAGE_SIZE_BYTES:
                    os.remove(fpath)
                    continue

                extracted.append({
                    "filename": fname,
                    "path": fpath,
                    "size_bytes": fsize,
                    "source": "pymupdf",
                    "page": page_idx + 1,
                    "width": pix.width,
                    "height": pix.height,
                })
            except Exception as e:
                print(f"  ⚠ 이미지 추출 실패 (xref={xref}): {e}")

    doc.close()
    return extracted


def process_figures(pdf_path: str, output_dir: str = None) -> dict:
    """Figure 추출 메인 파이프라인."""
    if output_dir is None:
        output_dir = os.path.splitext(pdf_path)[0] + "_output"

    figures_dir = os.path.join(output_dir, "figures")
    os.makedirs(figures_dir, exist_ok=True)

    print(f"[1/5] 래스터 이미지 추출 중...")
    raster_images = extract_raster_images(pdf_path, figures_dir)
    print(f"      → {len(raster_images)}개 래스터 이미지")

    print(f"[2/5] PyMuPDF로 이미지 추출 중...")
    pymupdf_images = extract_with_pymupdf(pdf_path, figures_dir)
    print(f"      → {len(pymupdf_images)}개 이미지 (위치 정보 포함)")

    print(f"[3/5] Figure 페이지 감지 중...")
    figure_pages = detect_figure_pages(pdf_path)
    print(f"      → Figure 감지 페이지: {figure_pages}")

    print(f"[4/5] Figure 페이지 래스터화 중...")
    rasterized = rasterize_figure_pages(pdf_path, figures_dir, figure_pages)
    print(f"      → {len(rasterized)}개 페이지 래스터화")

    print(f"[5/5] Figure 캡션 추출 중...")
    captions = extract_figure_captions(pdf_path)
    print(f"      → {len(captions)}개 캡션")

    # 최종 Figure 디렉토리에 정리 복사
    final_dir = os.path.join(figures_dir, "final")
    os.makedirs(final_dir, exist_ok=True)

    all_images = pymupdf_images if pymupdf_images else raster_images
    # 래스터화된 페이지도 추가
    all_images.extend(rasterized)

    final_figures = []
    for idx, img in enumerate(all_images):
        ext = os.path.splitext(img["filename"])[1]
        new_name = f"figure_{idx+1:03d}{ext}"
        new_path = os.path.join(final_dir, new_name)
        shutil.copy2(img["path"], new_path)

        fig_entry = {
            "index": idx + 1,
            "filename": new_name,
            "path": new_path,
            "source": img["source"],
            "page": img.get("page"),
            "size_bytes": img["size_bytes"],
            "caption": None,
        }

        # 캡션 매핑 시도 (같은 페이지)
        if img.get("page"):
            for cap in captions:
                if cap["page"] == img["page"] and cap not in [
                    f.get("_matched_caption") for f in final_figures
                ]:
                    fig_entry["caption"] = cap["caption"]
                    fig_entry["figure_number"] = cap.get("figure_number")
                    fig_entry["_matched_caption"] = cap
                    break

        final_figures.append(fig_entry)

    result = {
        "source_file": os.path.basename(pdf_path),
        "total_figures": len(final_figures),
        "figures_dir": final_dir,
        "figures": [
            {k: v for k, v in f.items() if k != "_matched_caption"}
            for f in final_figures
        ],
        "captions": captions,
    }

    # JSON 저장
    output_path = os.path.join(output_dir, "figures.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 결과 저장: {output_path}")
    print(f"   Figure 디렉토리: {final_dir}")

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python extract_figures.py <pdf_path> [output_dir]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    process_figures(pdf_path, output_dir)
