#!/usr/bin/env python3
"""
related_graph.py — 논문 간 Related Work 그래프를 관리한다.

그래프 구조:
    - 노드(Node): 개별 논문 (id, title, authors, year, tags, abstract_summary)
    - 엣지(Edge): 논문 간 관계 (source, target, relation, note)

저장: data/paper_graph.json (JSON)

사용법:
    python related_graph.py add                             # 대화형 논문 등록
    python related_graph.py add --id "att2017" --title "Attention Is All You Need" --authors "Vaswani et al." --year 2017 --tags "transformer,attention"
    python related_graph.py link <source_id> <target_id> <relation> [--note "설명"]
    python related_graph.py unlink <source_id> <target_id>
    python related_graph.py show <paper_id>                 # 특정 논문의 관계 조회
    python related_graph.py info <paper_id>                 # 논문 상세 정보
    python related_graph.py edit <paper_id> --title "새 제목" --tags "new,tags"
    python related_graph.py remove <paper_id>               # 논문 삭제 (연결 포함)
    python related_graph.py list                            # 전체 논문 목록
    python related_graph.py search <query>                  # 제목/태그 검색
    python related_graph.py export [--format md|json|dot]   # 내보내기
    python related_graph.py stats                           # 그래프 통계
"""

import sys
import os
import json
import argparse
from datetime import datetime
from collections import defaultdict

# 데이터 파일 경로
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "data")
GRAPH_FILE = os.path.join(DATA_DIR, "paper_graph.json")

# 허용 관계 유형
RELATION_TYPES = {
    "cites": "인용 (A가 B를 인용)",
    "extends": "확장 (A가 B를 개선/확장)",
    "contradicts": "상반 (A가 B와 상반된 결과)",
    "applies": "적용 (A가 B의 방법론을 적용)",
    "reviews": "서베이 (A가 B를 포함하여 리뷰)",
    "inspired_by": "영감 (A가 B에서 영감을 받음)",
    "compared_with": "비교 (A와 B가 실험적으로 비교됨)",
    "custom": "사용자 정의 관계",
}


def load_graph() -> dict:
    """그래프 데이터 로드."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(GRAPH_FILE):
        with open(GRAPH_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"nodes": {}, "edges": [], "metadata": {"created": datetime.now().isoformat()}}


def save_graph(graph: dict):
    """그래프 데이터 저장."""
    graph["metadata"]["updated"] = datetime.now().isoformat()
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)


def generate_id(title: str) -> str:
    """제목에서 간단한 ID 생성."""
    import re
    clean = re.sub(r"[^a-zA-Z0-9\s]", "", title.lower())
    words = clean.split()[:4]
    return "_".join(words)


# ─── 명령어 구현 ───


def cmd_add(args):
    """논문 등록."""
    graph = load_graph()

    paper_id = args.id
    title = args.title
    authors = args.authors
    year = args.year
    tags = args.tags

    # 대화형 입력 (인자 없을 때)
    if not title:
        title = input("논문 제목: ").strip()
    if not paper_id:
        paper_id = input(f"논문 ID (Enter로 자동 생성): ").strip()
        if not paper_id:
            paper_id = generate_id(title)
    if not authors:
        authors = input("저자 (예: Kim et al.): ").strip()
    if not year:
        year_input = input("연도: ").strip()
        year = int(year_input) if year_input else None
    else:
        year = int(year)
    if not tags:
        tags = input("태그 (쉼표 구분): ").strip()

    if paper_id in graph["nodes"]:
        print(f"⚠️  이미 존재하는 ID: {paper_id}")
        overwrite = input("덮어쓰시겠습니까? (y/N): ").strip().lower()
        if overwrite != "y":
            return

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

    graph["nodes"][paper_id] = {
        "id": paper_id,
        "title": title,
        "authors": authors or "",
        "year": year,
        "tags": tag_list,
        "abstract_summary": args.abstract if hasattr(args, 'abstract') and args.abstract else "",
        "added": datetime.now().isoformat(),
        "source_file": args.source if hasattr(args, 'source') and args.source else "",
    }

    save_graph(graph)
    print(f"✅ 논문 등록: [{paper_id}] {title}")


def cmd_link(args):
    """논문 간 관계 연결."""
    graph = load_graph()

    source = args.source_id
    target = args.target_id
    relation = args.relation
    note = args.note or ""

    if source not in graph["nodes"]:
        print(f"❌ 존재하지 않는 ID: {source}")
        return
    if target not in graph["nodes"]:
        print(f"❌ 존재하지 않는 ID: {target}")
        return
    if relation not in RELATION_TYPES and relation != "custom":
        print(f"❌ 유효하지 않은 관계 유형: {relation}")
        print(f"   허용 유형: {', '.join(RELATION_TYPES.keys())}")
        return

    # 중복 체크
    for edge in graph["edges"]:
        if edge["source"] == source and edge["target"] == target and edge["relation"] == relation:
            print(f"⚠️  이미 존재하는 관계: {source} --[{relation}]--> {target}")
            return

    graph["edges"].append({
        "source": source,
        "target": target,
        "relation": relation,
        "note": note,
        "created": datetime.now().isoformat(),
    })

    save_graph(graph)
    src_title = graph["nodes"][source]["title"]
    tgt_title = graph["nodes"][target]["title"]
    print(f"✅ 관계 등록: [{source}] --[{relation}]--> [{target}]")
    print(f"   {src_title} → {tgt_title}")


def cmd_unlink(args):
    """관계 삭제."""
    graph = load_graph()
    before = len(graph["edges"])
    graph["edges"] = [
        e for e in graph["edges"]
        if not (e["source"] == args.source_id and e["target"] == args.target_id)
    ]
    after = len(graph["edges"])

    if before == after:
        print(f"⚠️  해당 관계를 찾을 수 없습니다.")
    else:
        save_graph(graph)
        print(f"✅ {before - after}개 관계 삭제")


def cmd_show(args):
    """특정 논문의 관계 조회."""
    graph = load_graph()
    paper_id = args.paper_id

    if paper_id not in graph["nodes"]:
        print(f"❌ 존재하지 않는 ID: {paper_id}")
        return

    node = graph["nodes"][paper_id]
    print(f"\n📄 [{paper_id}] {node['title']}")
    print(f"   저자: {node['authors']}  |  연도: {node.get('year', '?')}")
    print(f"   태그: {', '.join(node.get('tags', []))}")
    print()

    # 나가는 관계 (이 논문 → 다른 논문)
    outgoing = [e for e in graph["edges"] if e["source"] == paper_id]
    if outgoing:
        print("  → 이 논문이 참조하는 논문:")
        for e in outgoing:
            target = graph["nodes"].get(e["target"], {})
            note = f' — "{e["note"]}"' if e.get("note") else ""
            print(f"    --[{e['relation']}]--> [{e['target']}] {target.get('title', '?')}{note}")
    else:
        print("  → (참조하는 논문 없음)")

    # 들어오는 관계 (다른 논문 → 이 논문)
    incoming = [e for e in graph["edges"] if e["target"] == paper_id]
    if incoming:
        print(f"\n  ← 이 논문을 참조하는 논문:")
        for e in incoming:
            source = graph["nodes"].get(e["source"], {})
            note = f' — "{e["note"]}"' if e.get("note") else ""
            print(f"    <--[{e['relation']}]-- [{e['source']}] {source.get('title', '?')}{note}")
    else:
        print("  ← (이 논문을 참조하는 논문 없음)")

    print()


def cmd_info(args):
    """논문 상세 정보."""
    graph = load_graph()
    paper_id = args.paper_id

    if paper_id not in graph["nodes"]:
        print(f"❌ 존재하지 않는 ID: {paper_id}")
        return

    node = graph["nodes"][paper_id]
    print(json.dumps(node, ensure_ascii=False, indent=2))


def cmd_edit(args):
    """논문 정보 수정."""
    graph = load_graph()
    paper_id = args.paper_id

    if paper_id not in graph["nodes"]:
        print(f"❌ 존재하지 않는 ID: {paper_id}")
        return

    node = graph["nodes"][paper_id]
    if args.title:
        node["title"] = args.title
    if args.authors:
        node["authors"] = args.authors
    if args.year:
        node["year"] = int(args.year)
    if args.tags:
        node["tags"] = [t.strip() for t in args.tags.split(",") if t.strip()]

    node["modified"] = datetime.now().isoformat()
    save_graph(graph)
    print(f"✅ 수정 완료: [{paper_id}] {node['title']}")


def cmd_remove(args):
    """논문 삭제 (관련 엣지 포함)."""
    graph = load_graph()
    paper_id = args.paper_id

    if paper_id not in graph["nodes"]:
        print(f"❌ 존재하지 않는 ID: {paper_id}")
        return

    title = graph["nodes"][paper_id]["title"]

    # 관련 엣지 삭제
    edge_count = len([
        e for e in graph["edges"]
        if e["source"] == paper_id or e["target"] == paper_id
    ])
    graph["edges"] = [
        e for e in graph["edges"]
        if e["source"] != paper_id and e["target"] != paper_id
    ]
    del graph["nodes"][paper_id]

    save_graph(graph)
    print(f"✅ 삭제 완료: [{paper_id}] {title} (관련 엣지 {edge_count}개 함께 삭제)")


def cmd_list(args):
    """전체 논문 목록."""
    graph = load_graph()

    if not graph["nodes"]:
        print("📭 등록된 논문이 없습니다.")
        return

    print(f"\n📚 등록된 논문 ({len(graph['nodes'])}개)")
    print("-" * 80)

    # 연도순 정렬
    sorted_nodes = sorted(
        graph["nodes"].values(),
        key=lambda n: n.get("year") or 0,
        reverse=True,
    )

    for node in sorted_nodes:
        year = node.get("year", "?")
        tags = ", ".join(node.get("tags", []))
        edge_count = sum(
            1 for e in graph["edges"]
            if e["source"] == node["id"] or e["target"] == node["id"]
        )
        print(f"  [{node['id']}] ({year}) {node['title']}")
        print(f"    저자: {node['authors']}  |  태그: {tags}  |  연결: {edge_count}개")

    print(f"\n총 엣지: {len(graph['edges'])}개")


def cmd_search(args):
    """제목/태그 검색."""
    graph = load_graph()
    query = args.query.lower()

    results = []
    for node in graph["nodes"].values():
        if (query in node["title"].lower() or
            query in node.get("authors", "").lower() or
            any(query in tag.lower() for tag in node.get("tags", []))):
            results.append(node)

    if not results:
        print(f"🔍 '{args.query}'에 대한 결과가 없습니다.")
        return

    print(f"\n🔍 '{args.query}' 검색 결과 ({len(results)}개)")
    for node in results:
        year = node.get("year", "?")
        print(f"  [{node['id']}] ({year}) {node['title']} — {node['authors']}")


def cmd_export(args):
    """그래프 내보내기."""
    graph = load_graph()
    fmt = args.format or "md"

    if fmt == "json":
        output_path = os.path.join(DATA_DIR, "paper_graph_export.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(graph, f, ensure_ascii=False, indent=2)
        print(f"✅ JSON 내보내기: {output_path}")

    elif fmt == "dot":
        # Graphviz DOT 형식
        output_path = os.path.join(DATA_DIR, "paper_graph.dot")
        lines = ['digraph PaperGraph {', '  rankdir=LR;', '  node [shape=box, style=rounded];', '']
        for nid, node in graph["nodes"].items():
            label = f"{node['title']}\\n({node.get('year', '?')})"
            lines.append(f'  "{nid}" [label="{label}"];')
        lines.append('')
        for edge in graph["edges"]:
            lines.append(f'  "{edge["source"]}" -> "{edge["target"]}" [label="{edge["relation"]}"];')
        lines.append('}')

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"✅ DOT 내보내기: {output_path}")
        print(f"   시각화: dot -Tpng {output_path} -o paper_graph.png")

    elif fmt == "md":
        output_path = os.path.join(DATA_DIR, "paper_graph.md")
        lines = ["# Related Work 그래프", ""]
        lines.append(f"*{datetime.now().strftime('%Y-%m-%d')} 기준*")
        lines.append(f"*논문 {len(graph['nodes'])}개, 관계 {len(graph['edges'])}개*")
        lines.append("")

        # 논문 목록
        lines.append("## 논문 목록")
        lines.append("")
        for node in sorted(graph["nodes"].values(), key=lambda n: n.get("year") or 0, reverse=True):
            tags = ", ".join(f"`{t}`" for t in node.get("tags", []))
            lines.append(f"- **[{node['id']}]** {node['title']} ({node.get('year', '?')}) — {node['authors']}")
            if tags:
                lines.append(f"  - 태그: {tags}")
        lines.append("")

        # 관계 목록
        lines.append("## 관계")
        lines.append("")
        lines.append("| 출발 | 관계 | 도착 | 비고 |")
        lines.append("|------|------|------|------|")
        for edge in graph["edges"]:
            src = graph["nodes"].get(edge["source"], {}).get("title", edge["source"])
            tgt = graph["nodes"].get(edge["target"], {}).get("title", edge["target"])
            note = edge.get("note", "")
            lines.append(f"| {src} | `{edge['relation']}` | {tgt} | {note} |")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"✅ Markdown 내보내기: {output_path}")


def cmd_stats(args):
    """그래프 통계."""
    graph = load_graph()
    nodes = graph["nodes"]
    edges = graph["edges"]

    print(f"\n📊 그래프 통계")
    print(f"   논문 수: {len(nodes)}")
    print(f"   관계 수: {len(edges)}")

    if edges:
        # 관계 유형별 수
        relation_counts = defaultdict(int)
        for e in edges:
            relation_counts[e["relation"]] += 1
        print(f"\n   관계 유형별:")
        for rel, count in sorted(relation_counts.items(), key=lambda x: -x[1]):
            desc = RELATION_TYPES.get(rel, "")
            print(f"     {rel}: {count}개 — {desc}")

    if nodes:
        # 연결 많은 논문
        degree = defaultdict(int)
        for e in edges:
            degree[e["source"]] += 1
            degree[e["target"]] += 1

        if degree:
            top = sorted(degree.items(), key=lambda x: -x[1])[:5]
            print(f"\n   연결 많은 논문 (Top 5):")
            for nid, deg in top:
                title = nodes[nid]["title"] if nid in nodes else nid
                print(f"     [{nid}] {title} — {deg}개 연결")

        # 태그 분포
        tag_counts = defaultdict(int)
        for node in nodes.values():
            for tag in node.get("tags", []):
                tag_counts[tag] += 1

        if tag_counts:
            print(f"\n   태그 분포:")
            for tag, count in sorted(tag_counts.items(), key=lambda x: -x[1])[:10]:
                print(f"     {tag}: {count}개")


# ─── CLI 파서 ───

def main():
    parser = argparse.ArgumentParser(description="Related Work 그래프 관리")
    subparsers = parser.add_subparsers(dest="command", help="명령어")

    # add
    p_add = subparsers.add_parser("add", help="논문 등록")
    p_add.add_argument("--id", default=None)
    p_add.add_argument("--title", default=None)
    p_add.add_argument("--authors", default=None)
    p_add.add_argument("--year", type=int, default=None)
    p_add.add_argument("--tags", default=None)
    p_add.add_argument("--abstract", default=None)
    p_add.add_argument("--source", default=None, help="원본 PDF 경로")

    # link
    p_link = subparsers.add_parser("link", help="관계 연결")
    p_link.add_argument("source_id")
    p_link.add_argument("target_id")
    p_link.add_argument("relation", choices=list(RELATION_TYPES.keys()))
    p_link.add_argument("--note", default=None)

    # unlink
    p_unlink = subparsers.add_parser("unlink", help="관계 삭제")
    p_unlink.add_argument("source_id")
    p_unlink.add_argument("target_id")

    # show
    p_show = subparsers.add_parser("show", help="논문 관계 조회")
    p_show.add_argument("paper_id")

    # info
    p_info = subparsers.add_parser("info", help="논문 상세 정보")
    p_info.add_argument("paper_id")

    # edit
    p_edit = subparsers.add_parser("edit", help="논문 정보 수정")
    p_edit.add_argument("paper_id")
    p_edit.add_argument("--title", default=None)
    p_edit.add_argument("--authors", default=None)
    p_edit.add_argument("--year", default=None)
    p_edit.add_argument("--tags", default=None)

    # remove
    p_remove = subparsers.add_parser("remove", help="논문 삭제")
    p_remove.add_argument("paper_id")

    # list
    subparsers.add_parser("list", help="전체 목록")

    # search
    p_search = subparsers.add_parser("search", help="검색")
    p_search.add_argument("query")

    # export
    p_export = subparsers.add_parser("export", help="내보내기")
    p_export.add_argument("--format", choices=["md", "json", "dot"], default="md")

    # stats
    subparsers.add_parser("stats", help="통계")

    args = parser.parse_args()

    commands = {
        "add": cmd_add,
        "link": cmd_link,
        "unlink": cmd_unlink,
        "show": cmd_show,
        "info": cmd_info,
        "edit": cmd_edit,
        "remove": cmd_remove,
        "list": cmd_list,
        "search": cmd_search,
        "export": cmd_export,
        "stats": cmd_stats,
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()
        print(f"\n허용 관계 유형:")
        for k, v in RELATION_TYPES.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
