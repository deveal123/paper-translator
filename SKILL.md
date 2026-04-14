---
name: paper-translator
description: "학술 논문 PDF를 한국어로 번역하는 스킬. 논문 PDF 경로를 받아 텍스트 추출, 수식 LaTeX 변환, Figure 이미지 추출, 저작권 판별에 따른 번역/요약, 참고문헌 정리를 수행하고 최종 Markdown 번역본을 생성한다. 사용자가 '논문 번역', 'paper translate', 'PDF 번역', '논문 읽어줘', '이 논문 한국어로', 'translate paper' 등을 언급하면 이 스킬을 트리거한다. 논문과 관련된 related work 그래프 관리 기능도 포함한다."
---

# Paper Translator Skill

학술 논문 PDF → 한국어 Markdown 번역 시스템

## 워크플로우 개요

```
PDF 입력
  ├─ 1단계: PDF 분석 (메타데이터, 페이지 수, 텍스트 추출 가능 여부)
  ├─ 2단계: 저작권 판별 (arXiv/오픈액세스 vs 출판사 저작권)
  ├─ 3단계: 텍스트 추출 + 수식 감지
  ├─ 4단계: Figure/이미지 추출
  ├─ 5단계: 번역 생성 (저작권에 따라 전문번역 또는 요약)
  ├─ 6단계: Markdown 조립
  └─ 7단계: (선택) Related Work 그래프에 등록
```

## 사용법

### 기본 번역
```bash
python scripts/translate_paper.py /path/to/paper.pdf
```

### Related Work 그래프 관리
```bash
python scripts/related_graph.py add <paper_id>          # 논문 등록
python scripts/related_graph.py link <id1> <id2> "관계"  # 관계 연결
python scripts/related_graph.py show <paper_id>          # 연결 조회
python scripts/related_graph.py list                     # 전체 목록
python scripts/related_graph.py export                   # 그래프 내보내기
```

## 상세 단계별 지침

### 1단계: PDF 분석

```bash
pdfinfo paper.pdf
pdftotext -f 1 -l 1 paper.pdf - | head -30
pdfimages -list paper.pdf
pdffonts paper.pdf
```

확인 사항:
- 페이지 수, 파일 크기
- 텍스트 추출 가능 여부 (스캔본이면 OCR 필요)
- 임베디드 이미지 수
- 폰트 상태 (깨진 문자 여부)

### 2단계: 저작권 판별

`scripts/check_copyright.py`를 실행하여 자동 판별:

**오픈 액세스 (전문 번역 가능)**:
- arXiv 프리프린트 (메타데이터에 arxiv.org 포함)
- Creative Commons 라이선스 명시
- 저자가 직접 공개한 프리프린트
- 정부/공공기관 발행 문서

**저작권 보호 (요약 모드)**:
- IEEE, ACM, Springer, Elsevier 등 출판사 저작권 표시
- "All rights reserved", "©" 등의 표현
- 유료 저널 게재 논문

### 3단계: 텍스트 추출 + 수식 감지

텍스트 추출은 `scripts/extract_text.py` 사용:

```python
# pdfplumber로 페이지별 텍스트 추출
# 수식 패턴 감지: 특수문자 밀집 구간, 수학 기호 등
# 수식은 LaTeX 마크업으로 변환 표시
```

수식 변환 규칙:
- 인라인 수식: `$...$`
- 디스플레이 수식: `$$...$$`
- 그리스 문자, 첨자, 분수 등 LaTeX 표준 문법 사용
- 수식 번호가 있으면 `\tag{}`로 보존

### 4단계: Figure 추출

`scripts/extract_figures.py` 사용:

```bash
# 래스터 이미지 추출
pdfimages -png paper.pdf /tmp/figures/fig

# 벡터 그래픽 (차트 등)은 페이지 래스터화
pdftoppm -jpeg -r 200 -f N -l N paper.pdf /tmp/figures/page
```

- 추출된 이미지는 `output/figures/` 디렉토리에 저장
- 작은 이미지(아이콘, 마스크 등)는 자동 필터링 (10KB 미만 제외)
- Figure 캡션도 함께 추출하여 매핑

### 5단계: 번역 생성

**모드 A - 전문 번역 (오픈 액세스)**:
- 논문 전체를 섹션별로 번역
- 원문 구조 (Abstract, Introduction, Method, ...) 유지
- 전문 용어는 `영문(한국어)` 형태로 병기
- 수식은 원본 그대로 LaTeX로 유지

**모드 B - 요약 번역 (저작권 보호)**:
- 각 섹션별 핵심 내용 요약 (3~5문장)
- 주요 기여점(Contribution) 명시
- 핵심 수식은 LaTeX로 포함
- 중요 참고문헌 목록 별도 정리
- "전문은 원본 논문을 참조하세요" 안내 포함

### 6단계: Markdown 조립

`scripts/build_markdown.py`로 최종 문서 생성:

```markdown
# [논문 제목 한국어 번역]
**원제**: Original Title
**저자**: Author1, Author2, ...
**출처**: Journal/Conference, Year
**DOI**: ...
**저작권 상태**: 오픈 액세스 / 저작권 보호

---

## 초록 (Abstract)
[번역 내용]

## 1. 서론 (Introduction)
[번역/요약 내용]

### 수식
$$E = mc^2 \tag{1}$$

## 2. 관련 연구 (Related Work)
[번역/요약 내용]

...

## Figure 목록
![Figure 1: 캡션](figures/fig-000.png)
*Figure 1: 한국어 캡션 번역*

...

## 참고문헌 (주요)
1. [저자] "[제목]", [출처], [연도]. — **핵심 관련도**: [설명]
2. ...

---
*이 번역은 [날짜]에 paper-translator 스킬로 생성되었습니다.*
```

### 7단계: Related Work 그래프 (선택)

`scripts/related_graph.py`로 논문 간 관계를 그래프로 관리:

- **노드**: 개별 논문 (ID, 제목, 저자, 연도, 태그)
- **엣지**: 논문 간 관계 (cites, extends, contradicts, applies, reviews)
- **저장**: `data/paper_graph.json`에 JSON으로 영속 저장
- **조회**: 특정 논문의 관련 논문 트리, 전체 그래프 시각화
- **수정**: 노드/엣지 추가, 삭제, 속성 수정

그래프 관계 유형:
| 관계 | 설명 |
|------|------|
| `cites` | A가 B를 인용 |
| `extends` | A가 B를 확장/개선 |
| `contradicts` | A가 B와 상반된 결과 |
| `applies` | A가 B의 방법론을 적용 |
| `reviews` | A가 B를 포함하여 서베이 |
| `custom` | 사용자 정의 관계 |

## 필수 의존성

```bash
pip install pdfplumber pypdf PyMuPDF --break-system-packages
```

시스템 도구 (보통 사전 설치됨):
- `pdftotext`, `pdfimages`, `pdfinfo`, `pdftoppm` (poppler-utils)

## 파일 구조

```
paper-translator/
├── SKILL.md                    # 이 파일
├── scripts/
│   ├── translate_paper.py      # 메인 파이프라인
│   ├── check_copyright.py      # 저작권 판별
│   ├── extract_text.py         # 텍스트+수식 추출
│   ├── extract_figures.py      # 이미지 추출
│   ├── build_markdown.py       # Markdown 조립
│   └── related_graph.py        # Related Work 그래프 관리
├── data/
│   └── paper_graph.json        # 그래프 데이터 (자동 생성)
└── references/
    └── latex_symbols.md        # LaTeX 수식 참조 테이블
```
