#!/usr/bin/env python3
"""Build + persist the TF-IDF RAG index over backend/knowledge_base/*.md.
The backend also rebuilds in memory if the persisted index is stale/missing,
so this is an optimisation + verification step, not a hard requirement."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.rag import ask, build_index, save_index  # noqa: E402


def main():
    index = build_index()
    path = save_index(index)
    print(f"Indexed {len(index['chunks'])} chunks from "
          f"{len(index['docs'])} documents -> {path}")
    for doc in index["docs"]:
        print(f"  {doc['doc_id']}: {len(doc['sections'])} sections "
              f"({doc['language']})")
    smoke = ask("What should I do if tomato glut risk is HIGH?")
    print("\nSmoke test mode:", smoke["mode"])
    print(smoke["answer"][:400])
    print("Citations:", [(c["doc_title"], c["section"])
                          for c in smoke["citations"]])


if __name__ == "__main__":
    main()
