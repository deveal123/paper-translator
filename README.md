# 📄 Paper Translator — 논문 PDF → 한국어 Markdown 번역 스킬

학술 논문 PDF를 한국어로 번역하는 Claude Code 스킬입니다.  
저작권을 자동 판별하여 **전문 번역** 또는 **요약 번역** 모드를 선택하고,  
수식은 LaTeX로, Figure는 이미지로 추출하여 최종 Markdown 문서를 생성합니다.

---

## 기능 요약

| 기능 | 설명 |
|------|------|
| **저작권 판별** | arXiv/CC 오픈액세스 → 전문 번역, 출판사 저작권 → 요약 번역 |
| **텍스트 추출** | pdfplumber + pypdf로 섹션별 분리, 참고문헌 파싱 |
| **수식 → LaTeX** | 수학 기호 밀집 구간 자동 감지, `$...$` / `$$...$$` 변환 |
| **Figure 추출** | 래스터(pdfimages) + 벡터(pdftoppm) + 위치정보(PyMuPDF) |
| **Markdown 생성** | 메타데이터, 번역/요약, 수식, Figure, 참고문헌 통합 |
| **Related Work 그래프** | 논문 간 관계를 그래프로 저장/조회/수정/내보내기 |

---

## 설치

```bash
git clone <this-repo> paper-translator
cd paper-translator
chmod +x install.sh
./install.sh
```

### Claude Code에 등록

```bash
# 방법 1: 설치 스크립트로
./install.sh --claude-code

# 방법 2: 수동 심볼릭 링크
ln -s /path/to/paper-translator ~/.claude/skills/paper-translator

# 방법 3: 프로젝트별 설정
# .claude/settings.json에 추가:
{
  "skills": ["/path/to/paper-translator"]
}
```

### 의존성

**시스템 패키지:**
```bash
# Ubuntu/Debian
sudo apt install poppler-utils

# macOS
brew install poppler

# Windows (Git Bash에서 install.sh 실행 / 택 1)
winget install oschwartz10612.Poppler
scoop install poppler
choco install poppler
# 또는 수동: https://github.com/oschwartz10612/poppler-windows/releases
# 다운로드 후 bin/ 폴더를 PATH에 추가
```

> Windows에서는 **Git Bash**(또는 MSYS2) 쉘에서 `bash install.sh`를 실행하세요.
> poppler가 없으면 install.sh가 winget/scoop/choco를 자동 탐지해 설치를 시도합니다.

**Python 패키지:**
```bash
pip install pdfplumber pypdf PyMuPDF
```

---

## 사용법

### 1. 메인 파이프라인 (한 번에 전체 실행)

```bash
# 기본: 저작권 자동 판별
python scripts/translate_paper.py paper.pdf

# 출력 디렉토리 지정
python scripts/translate_paper.py paper.pdf --output ./translated/

# 강제 전문 번역
python scripts/translate_paper.py paper.pdf --mode full

# 강제 요약 번역
python scripts/translate_paper.py paper.pdf --mode summary

# Figure 추출 건너뛰기 (빠른 실행)
python scripts/translate_paper.py paper.pdf --skip-figures

# 번역 후 Related Work 그래프에 자동 등록
python scripts/translate_paper.py paper.pdf --register
```

### 2. 개별 스크립트 실행

```bash
# 저작권만 확인
python scripts/check_copyright.py paper.pdf

# 텍스트만 추출
python scripts/extract_text.py paper.pdf ./output/

# Figure만 추출
python scripts/extract_figures.py paper.pdf ./output/

# Markdown만 조립 (이미 추출된 데이터로)
python scripts/build_markdown.py ./output/ --mode full
```

### 3. Related Work 그래프 관리

```bash
# 논문 등록
python scripts/related_graph.py add \
  --id "att2017" \
  --title "Attention Is All You Need" \
  --authors "Vaswani et al." \
  --year 2017 \
  --tags "transformer,attention,NLP"

# 대화형 등록 (인자 없이)
python scripts/related_graph.py add

# 논문 간 관계 연결
python scripts/related_graph.py link bert2019 att2017 extends \
  --note "Transformer를 양방향 사전학습에 적용"

# 관계 유형: cites, extends, contradicts, applies, reviews,
#            inspired_by, compared_with, custom

# 특정 논문 관계 조회
python scripts/related_graph.py show att2017

# 논문 정보 수정
python scripts/related_graph.py edit att2017 --tags "transformer,attention,NLP,seq2seq"

# 검색
python scripts/related_graph.py search "transformer"

# 전체 목록
python scripts/related_graph.py list

# 통계
python scripts/related_graph.py stats

# 내보내기
python scripts/related_graph.py export --format md    # Markdown 테이블
python scripts/related_graph.py export --format json  # JSON 전체
python scripts/related_graph.py export --format dot   # Graphviz DOT

# DOT → PNG 시각화
dot -Tpng data/paper_graph.dot -o data/paper_graph.png

# 논문 삭제 (관련 엣지 함께 삭제)
python scripts/related_graph.py remove att2017

# 관계만 삭제
python scripts/related_graph.py unlink bert2019 att2017
```

---

## 출력 구조

```
paper_output/
├── copyright.json            # 저작권 판별 결과
├── sections.json             # 섹션별 텍스트 + 수식 + 참고문헌
├── figures.json              # Figure 메타데이터
├── figures/
│   ├── raw/                  # pdfimages 원본 추출
│   ├── pymupdf/              # PyMuPDF 추출 (위치정보)
│   ├── rasterized/           # 벡터 그래픽 래스터화
│   └── final/                # 최종 정리된 Figure
│       ├── figure_001.png
│       ├── figure_002.png
│       └── ...
└── translated_paper.md       # ✨ 최종 번역본 Markdown
```

---

## 번역 모드 상세

### 모드 A: 전문 번역 (오픈 액세스)

- 논문 전체를 섹션별로 번역
- 원문 구조 완전 보존 (Abstract → Introduction → ... → References)
- 전문 용어 `English(한국어)` 병기
- 수식은 원본 LaTeX 그대로 유지
- Figure + 캡션 번역 포함

### 모드 B: 요약 번역 (저작권 보호)

- 각 섹션 3~5문장 핵심 요약
- 핵심 기여점(Contribution) 3~5개 명시
- 중요 수식만 LaTeX로 포함
- Figure는 캡션과 함께 표시
- **주요 참고문헌 목록** 별도 정리 (관련도 + 인용 맥락)
- "전문은 원본 논문을 참조하세요" 안내 포함

### 저작권 자동 판별 기준

| 오픈 액세스 신호 | 저작권 보호 신호 |
|------------------|------------------|
| `arxiv.org` URL | `©` 표시 |
| Creative Commons 라이선스 | `All rights reserved` |
| `biorxiv`, `medrxiv` | IEEE, ACM, Springer, Elsevier |
| `preprint` 명시 | `published by ...` |
| `open access` 명시 | DOI (출판사 발행) |

---

## Claude Code에서 자연어로 사용

스킬이 등록되면 Claude Code에서 자연어로 바로 사용할 수 있습니다:

```
> "이 논문 번역해줘" + PDF 경로
> "attention_is_all_you_need.pdf 한국어로 번역"
> "이 논문 요약해주고 참고문헌 정리해줘"
> "지금까지 읽은 논문들의 관계도 보여줘"
> "이 논문을 그래프에 등록하고 transformer 논문과 연결해줘"
```

---

## 그래프 관계 유형

| 관계 | 설명 | 예시 |
|------|------|------|
| `cites` | A가 B를 인용 | BERT → Attention 논문 인용 |
| `extends` | A가 B를 확장/개선 | GPT-2 → GPT 확장 |
| `contradicts` | 상반된 결과 | 논문 A vs B 상반된 결론 |
| `applies` | 방법론 적용 | 의료 AI → Transformer 적용 |
| `reviews` | 서베이에 포함 | 서베이 논문 → 개별 논문 |
| `inspired_by` | 영감을 받음 | ViT → Transformer에서 영감 |
| `compared_with` | 실험적 비교 | Model A vs Model B 비교 |
| `custom` | 사용자 정의 | 자유롭게 |

---

## 문제 해결

### PDF 텍스트가 깨져 나올 때
```bash
pdffonts paper.pdf  # 폰트 상태 확인
# "emb" 열이 "no"면 → 스캔 PDF, OCR 필요
```

### Figure가 추출되지 않을 때
```bash
pdfimages -list paper.pdf  # 래스터 이미지 확인
# 벡터 그래픽은 pdfimages로 안 됨 → pdftoppm 래스터화 사용
```

### 수식 감지가 부정확할 때
`extract_text.py`의 `MATH_INDICATORS` 패턴을 논문 분야에 맞게 조정하세요.

---

## 라이선스

이 스킬은 개인 학습/연구 목적으로 자유롭게 사용할 수 있습니다.  
번역된 논문의 저작권은 원 논문의 저작권 정책을 따릅니다.
