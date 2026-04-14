#!/usr/bin/env python3
"""
check_copyright.py — 논문 PDF의 저작권 상태를 판별한다.

사용법:
    python check_copyright.py paper.pdf

출력:
    JSON 형태의 저작권 판별 결과
"""

import sys
import json
import re
from pypdf import PdfReader


# 오픈 액세스 키워드 패턴
OPEN_ACCESS_PATTERNS = [
    r"arxiv\.org",
    r"arXiv:\d{4}\.\d{4,5}",
    r"creative\s*commons",
    r"CC[\s\-]BY",
    r"CC[\s\-]BY[\s\-]SA",
    r"CC[\s\-]BY[\s\-]NC",
    r"CC0",
    r"open\s*access",
    r"public\s*domain",
    r"freely\s*available",
    r"preprint",
    r"licensed\s+under.*creative",
    r"biorxiv\.org",
    r"medrxiv\.org",
    r"openreview\.net",
]

# 저작권 보호 키워드 패턴
COPYRIGHT_PATTERNS = [
    r"©\s*\d{4}",
    r"copyright\s*©",
    r"all\s*rights\s*reserved",
    r"IEEE",
    r"ACM\s*(Digital\s*Library|©|\d{4})",
    r"Springer[\s\-]Verlag",
    r"Springer\s*Nature",
    r"Elsevier\s*(B\.V\.|Ltd|Inc)",
    r"Wiley",
    r"Taylor\s*&\s*Francis",
    r"AAAI\s*Press",
    r"permission\s*to\s*(make\s*digital|copy)",
    r"doi\.org/10\.\d{4,5}",
    r"published\s*by\s*(IEEE|ACM|Springer|Elsevier|Wiley)",
]

# 출판사별 일반적인 정책 (참고용)
PUBLISHER_POLICIES = {
    "arxiv": {"status": "open", "note": "arXiv 프리프린트 — 일반적으로 자유 배포 가능"},
    "biorxiv": {"status": "open", "note": "bioRxiv 프리프린트"},
    "medrxiv": {"status": "open", "note": "medRxiv 프리프린트"},
    "openreview": {"status": "open", "note": "OpenReview 공개 논문"},
    "IEEE": {"status": "copyrighted", "note": "IEEE 저작권 — 요약 모드 권장"},
    "ACM": {"status": "copyrighted", "note": "ACM 저작권 — 요약 모드 권장"},
    "Springer": {"status": "copyrighted", "note": "Springer 저작권 — 요약 모드 권장"},
    "Elsevier": {"status": "copyrighted", "note": "Elsevier 저작권 — 요약 모드 권장"},
    "Wiley": {"status": "copyrighted", "note": "Wiley 저작권 — 요약 모드 권장"},
}


def extract_first_pages_text(pdf_path: str, max_pages: int = 3) -> str:
    """PDF 첫 몇 페이지의 텍스트를 추출."""
    reader = PdfReader(pdf_path)
    text_parts = []
    for i, page in enumerate(reader.pages[:max_pages]):
        extracted = page.extract_text() or ""
        text_parts.append(extracted)
    return "\n".join(text_parts)


def extract_metadata(pdf_path: str) -> dict:
    """PDF 메타데이터 추출."""
    reader = PdfReader(pdf_path)
    meta = reader.metadata or {}
    return {
        "title": str(meta.title or ""),
        "author": str(meta.author or ""),
        "subject": str(meta.subject or ""),
        "creator": str(meta.creator or ""),
        "producer": str(meta.producer or ""),
    }


def check_copyright(pdf_path: str) -> dict:
    """
    저작권 상태를 판별한다.

    Returns:
        {
            "status": "open" | "copyrighted" | "unknown",
            "confidence": "high" | "medium" | "low",
            "signals": [...],
            "publisher": "...",
            "note": "...",
            "recommendation": "full_translation" | "summary_mode"
        }
    """
    text = extract_first_pages_text(pdf_path).lower()
    metadata = extract_metadata(pdf_path)
    meta_text = " ".join(metadata.values()).lower()
    combined = text + " " + meta_text

    open_signals = []
    copyright_signals = []

    # 오픈 액세스 시그널 탐지
    for pattern in OPEN_ACCESS_PATTERNS:
        matches = re.findall(pattern, combined, re.IGNORECASE)
        if matches:
            open_signals.append({"pattern": pattern, "matches": matches[:3]})

    # 저작권 시그널 탐지
    for pattern in COPYRIGHT_PATTERNS:
        matches = re.findall(pattern, combined, re.IGNORECASE)
        if matches:
            copyright_signals.append({"pattern": pattern, "matches": matches[:3]})

    # 출판사 감지
    detected_publisher = None
    for pub_key, pub_info in PUBLISHER_POLICIES.items():
        if pub_key.lower() in combined:
            detected_publisher = pub_key
            break

    # 판별 로직
    open_score = len(open_signals)
    copyright_score = len(copyright_signals)

    if open_score > 0 and copyright_score == 0:
        status = "open"
        confidence = "high"
        recommendation = "full_translation"
    elif open_score > copyright_score:
        status = "open"
        confidence = "medium"
        recommendation = "full_translation"
    elif copyright_score > 0 and open_score == 0:
        status = "copyrighted"
        confidence = "high"
        recommendation = "summary_mode"
    elif copyright_score > open_score:
        status = "copyrighted"
        confidence = "medium"
        recommendation = "summary_mode"
    else:
        status = "unknown"
        confidence = "low"
        recommendation = "summary_mode"  # 안전한 기본값

    # 노트 생성
    note = ""
    if detected_publisher and detected_publisher in PUBLISHER_POLICIES:
        note = PUBLISHER_POLICIES[detected_publisher]["note"]
    elif status == "open":
        note = "오픈 액세스로 판별됨 — 전문 번역 가능"
    elif status == "copyrighted":
        note = "저작권 보호 논문 — 문단별 요약 + 참고문헌 모드 권장"
    else:
        note = "저작권 상태 불명확 — 안전을 위해 요약 모드 사용"

    return {
        "status": status,
        "confidence": confidence,
        "open_signals": [s["pattern"] for s in open_signals],
        "copyright_signals": [s["pattern"] for s in copyright_signals],
        "publisher": detected_publisher,
        "metadata": metadata,
        "note": note,
        "recommendation": recommendation,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python check_copyright.py <pdf_path>")
        sys.exit(1)

    result = check_copyright(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
