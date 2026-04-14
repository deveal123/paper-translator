#!/usr/bin/env bash
# install.sh — paper-translator 스킬 원커맨드 설치
#
# 사용법:
#   bash install.sh                   ← 글로벌 설치 (기본, 모든 프로젝트에서 사용)
#   bash install.sh --project         ← 현재 프로젝트에만 설치
#   bash install.sh --dir /경로       ← 지정 경로에 설치
#   bash install.sh --deps-only       ← 의존성만 설치 (파일 복사 안 함)
#   bash install.sh --uninstall       ← 제거

set -e

# ─── 색상 ───
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; CYAN='\033[0;36m'; NC='\033[0m'

SKILL_NAME="paper-translator"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# ─── 인자 파싱 ───
MODE="global"
CUSTOM_DIR=""
DEPS_ONLY=false
UNINSTALL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --project)   MODE="project"; shift ;;
        --dir)       MODE="custom"; CUSTOM_DIR="$2"; shift 2 ;;
        --deps-only) DEPS_ONLY=true; shift ;;
        --uninstall) UNINSTALL=true; shift ;;
        -h|--help)
            echo "사용법: bash install.sh [옵션]"
            echo ""
            echo "옵션:"
            echo "  (없음)          글로벌 설치 (~/.claude/skills/)"
            echo "  --project       현재 프로젝트에 설치 (./.claude/skills/)"
            echo "  --dir /경로     지정 경로에 설치"
            echo "  --deps-only     의존성만 설치"
            echo "  --uninstall     스킬 제거"
            echo "  -h, --help      이 도움말"
            exit 0
            ;;
        *) echo -e "${RED}알 수 없는 옵션: $1${NC}"; exit 1 ;;
    esac
done

# ─── 설치 경로 결정 ───
case $MODE in
    global)  INSTALL_DIR="$HOME/.claude/skills/${SKILL_NAME}" ;;
    project) INSTALL_DIR=".claude/skills/${SKILL_NAME}" ;;
    custom)  INSTALL_DIR="${CUSTOM_DIR}/${SKILL_NAME}" ;;
esac

# ─── 제거 모드 ───
if [ "$UNINSTALL" = true ]; then
    echo -e "${CYAN}📄 Paper Translator 스킬 제거${NC}"
    echo ""
    TARGETS=(
        "$HOME/.claude/skills/${SKILL_NAME}"
        ".claude/skills/${SKILL_NAME}"
    )
    [ -n "$CUSTOM_DIR" ] && TARGETS+=("${CUSTOM_DIR}/${SKILL_NAME}")

    removed=false
    for target in "${TARGETS[@]}"; do
        if [ -d "$target" ] || [ -L "$target" ]; then
            rm -rf "$target"
            echo -e "  ${GREEN}✓${NC} 삭제됨: $target"
            removed=true
        fi
    done

    if [ "$removed" = false ]; then
        echo -e "  ${YELLOW}⚠${NC} 설치된 스킬을 찾을 수 없습니다."
    else
        echo -e "\n${GREEN}✅ 제거 완료${NC}"
        echo "  (Python 패키지는 수동 제거: pip uninstall pdfplumber pypdf PyMuPDF)"
    fi
    exit 0
fi

# ─── 배너 ───
echo -e "${CYAN}"
echo "╔══════════════════════════════════════════════════╗"
echo "║       📄 Paper Translator 스킬 설치              ║"
echo "╚══════════════════════════════════════════════════╝"
echo -e "${NC}"

case $MODE in
    global)  echo -e "📍 설치 위치: ${GREEN}~/.claude/skills/${SKILL_NAME}${NC} (모든 프로젝트)" ;;
    project) echo -e "📍 설치 위치: ${GREEN}.claude/skills/${SKILL_NAME}${NC} (현재 프로젝트)" ;;
    custom)  echo -e "📍 설치 위치: ${GREEN}${INSTALL_DIR}${NC}" ;;
esac
echo ""

# ═══════════════════════════════════════════════════
# 1단계: 시스템 도구 확인 + 설치
# ═══════════════════════════════════════════════════
echo -e "${BLUE}[1/3] 시스템 도구 확인...${NC}"

# Windows에선 python3가 없고 python만 있을 수 있음
PYTHON_BIN="python3"
if ! command -v python3 &> /dev/null && command -v python &> /dev/null; then
    PYTHON_BIN="python"
fi
ALL_OK=true
for tool in "$PYTHON_BIN" pdftotext pdfimages pdftoppm pdfinfo; do
    if command -v "$tool" &> /dev/null; then
        echo -e "  ${GREEN}✓${NC} $tool"
    else
        echo -e "  ${RED}✗${NC} $tool"
        ALL_OK=false
    fi
done

if [ "$ALL_OK" = false ]; then
    echo ""
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo -e "  poppler 설치 중..."
        brew install poppler 2>/dev/null || {
            echo -e "  ${YELLOW}→ 수동 설치 필요: ${CYAN}brew install poppler${NC}"
        }
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo -e "  poppler-utils 설치 중..."
        sudo apt update -qq && sudo apt install -y poppler-utils 2>/dev/null || {
            echo -e "  ${YELLOW}→ 수동 설치 필요: ${CYAN}sudo apt install poppler-utils${NC}"
        }
    elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" || "$OSTYPE" == "win32" ]]; then
        echo -e "  Windows 감지 — poppler 설치 시도..."
        if command -v winget &> /dev/null; then
            winget install -e --id oschwartz10612.Poppler --accept-source-agreements --accept-package-agreements 2>/dev/null \
                || echo -e "  ${YELLOW}→ winget 설치 실패. 수동: ${CYAN}winget install oschwartz10612.Poppler${NC}"
        elif command -v scoop &> /dev/null; then
            scoop install poppler 2>/dev/null || echo -e "  ${YELLOW}→ 수동: ${CYAN}scoop install poppler${NC}"
        elif command -v choco &> /dev/null; then
            choco install -y poppler 2>/dev/null || echo -e "  ${YELLOW}→ 수동: ${CYAN}choco install poppler${NC}"
        else
            echo -e "  ${YELLOW}→ winget/scoop/choco 없음. 수동 설치 필요:${NC}"
            echo -e "    ${CYAN}https://github.com/oschwartz10612/poppler-windows/releases${NC}"
            echo -e "    다운로드 후 bin/ 폴더를 PATH에 추가하세요."
        fi
        echo -e "  ${YELLOW}⚠${NC} 설치 후 새 셸을 열어야 PATH가 반영됩니다."
    else
        echo -e "  ${YELLOW}→ poppler-utils를 수동으로 설치해 주세요.${NC}"
    fi
fi

# ═══════════════════════════════════════════════════
# 2단계: Python 패키지 설치
# ═══════════════════════════════════════════════════
echo ""
echo -e "${BLUE}[2/3] Python 패키지 설치...${NC}"

PIP_OPTS=""
# Windows가 아닐 때만 --break-system-packages 고려 (Debian/Ubuntu PEP 668 대응)
if [[ "$OSTYPE" != "msys" && "$OSTYPE" != "cygwin" && "$OSTYPE" != "win32" ]]; then
    if ! "$PYTHON_BIN" -c "import sys; sys.exit(0 if hasattr(sys,'base_prefix') and sys.base_prefix!=sys.prefix else 1)" 2>/dev/null; then
        "$PYTHON_BIN" -c "import sysconfig; print(sysconfig.get_path('purelib'))" 2>/dev/null | grep -q "dist-packages" && PIP_OPTS="--break-system-packages"
    fi
fi

FAILED_PKGS=""
for pair in "pdfplumber:pdfplumber" "pypdf:pypdf" "PyMuPDF:fitz"; do
    pkg="${pair%%:*}"
    mod="${pair##*:}"
    if "$PYTHON_BIN" -c "import ${mod}" 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} $pkg"
    else
        echo -e "  ${YELLOW}→${NC} $pkg 설치 중..."
        if "$PYTHON_BIN" -m pip install "$pkg" $PIP_OPTS -q && "$PYTHON_BIN" -c "import ${mod}" 2>/dev/null; then
            echo -e "    ${GREEN}완료${NC}"
        else
            echo -e "    ${RED}실패${NC} — 수동 설치: ${CYAN}$PYTHON_BIN -m pip install $pkg${NC}"
            FAILED_PKGS="$FAILED_PKGS $pkg"
        fi
    fi
done

if [ -n "$FAILED_PKGS" ]; then
    echo ""
    echo -e "${RED}❌ Python 패키지 설치 실패:${FAILED_PKGS}${NC}"
    echo -e "${YELLOW}   의존성이 갖춰지지 않아 스킬 등록을 중단합니다.${NC}"
    echo -e "   위 수동 설치 명령을 실행한 뒤 다시 ${CYAN}bash install.sh${NC} 를 실행하세요."
    exit 1
fi

if [ "$DEPS_ONLY" = true ]; then
    echo -e "\n${GREEN}✅ 의존성 설치 완료${NC}"
    exit 0
fi

# ═══════════════════════════════════════════════════
# 3단계: 스킬 파일 복사 → Claude Code 자동 인식
# ═══════════════════════════════════════════════════
echo ""
echo -e "${BLUE}[3/3] Claude Code에 스킬 등록...${NC}"

# 기존 설치 확인
if [ -d "$INSTALL_DIR" ] || [ -L "$INSTALL_DIR" ]; then
    echo -e "  ${YELLOW}⚠${NC} 이미 설치됨: $INSTALL_DIR"
    read -p "  덮어쓸까요? (Y/n): " ans
    if [[ "$ans" == "n" || "$ans" == "N" ]]; then
        echo -e "\n${GREEN}✅ 기존 설치 유지${NC}"
        exit 0
    fi
    rm -rf "$INSTALL_DIR"
fi

# 복사
mkdir -p "$INSTALL_DIR"
for item in SKILL.md README.md scripts references; do
    [ -e "${SCRIPT_DIR}/${item}" ] && cp -r "${SCRIPT_DIR}/${item}" "${INSTALL_DIR}/${item}"
done

# data 디렉토리
mkdir -p "${INSTALL_DIR}/data"
if [ ! -f "${INSTALL_DIR}/data/paper_graph.json" ]; then
    echo '{"nodes":{},"edges":[],"metadata":{"created":"'"$(date -Iseconds)"'"}}' \
        > "${INSTALL_DIR}/data/paper_graph.json"
fi

# install.sh 자체도 복사 (업데이트/제거용)
cp "${SCRIPT_DIR}/install.sh" "${INSTALL_DIR}/install.sh" 2>/dev/null || true
chmod +x "${INSTALL_DIR}/scripts/"*.py 2>/dev/null || true

echo -e "  ${GREEN}✓${NC} SKILL.md"
echo -e "  ${GREEN}✓${NC} scripts/ (6개 스크립트)"
echo -e "  ${GREEN}✓${NC} data/paper_graph.json"
echo -e "  ${GREEN}✓${NC} references/latex_symbols.md"

# ═══════════════════════════════════════════════════
# 완료
# ═══════════════════════════════════════════════════
echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════╗"
echo "║  ✅ 설치 완료!                                   ║"
echo "╚══════════════════════════════════════════════════╝"
echo -e "${NC}"
echo -e "스킬 위치: ${GREEN}${INSTALL_DIR}${NC}"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e " ${CYAN}사용법${NC}"
echo ""
echo " Claude Code에서 자연어로:"
echo "   \"이 논문 번역해줘 ~/papers/sample.pdf\""
echo "   \"논문 요약하고 참고문헌 정리해줘\""
echo ""
echo " 슬래시 명령어로:"
echo "   /paper-translator ~/papers/sample.pdf"
echo ""
echo " Related Work 그래프:"
echo "   \"이 논문을 그래프에 등록해줘\""
echo "   \"논문 간 관계도 보여줘\""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if ! command -v claude &> /dev/null; then
    echo -e "${YELLOW}💡 Claude Code 미설치 → npm install -g @anthropic-ai/claude-code${NC}"
fi
echo -e "💡 Claude Code를 ${YELLOW}재시작${NC}하면 스킬이 자동 인식됩니다."
echo ""
echo "기타:"
echo "  업데이트: 이 폴더에서 다시 bash install.sh"
echo "  제거:     bash install.sh --uninstall"
echo ""
