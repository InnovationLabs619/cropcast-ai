"""RAG advisory assistant over the curated CROPCAST knowledge base.

Retrieval: TF-IDF (scikit-learn, already a backend dependency) over
section-level chunks of backend/knowledge_base/*.md, cosine similarity.
No heavy embedding model (Render free tier); the retriever is isolated
behind `retrieve()` so an embedding provider can be swapped in later.

Generation: extractive by default (answer composed from retrieved text with
citations). If OPENAI_API_KEY or GEMINI_API_KEY is set in the backend
environment, an LLM writes the answer grounded ONLY in retrieved chunks.
The response always states its mode and carries citations + a disclaimer.
"""
import hashlib
import os
import re
from datetime import date
from pathlib import Path

KB_DIR = Path(__file__).resolve().parents[2] / "knowledge_base"
INDEX_PATH = Path(__file__).resolve().parent.parent / "artifacts" / "rag_index.joblib"

DISCLAIMER = ("General guidance from the CROPCAST knowledge base, not "
              "personalised advice and not a guaranteed price or outcome. "
              "Verify scheme details, dates and eligibility with official "
              "sources / your local agriculture or horticulture officer "
              "before acting.")

_index_cache = None


# ---------- knowledge base loading / chunking ----------
def _parse_doc(path: Path):
    text = path.read_text(encoding="utf-8")
    title, source = path.stem.replace("-", " ").title(), ""
    body = text
    if text.startswith("---"):
        head, _, body = text[3:].partition("\n---")
        for line in head.splitlines():
            if line.startswith("title:"):
                title = line.split(":", 1)[1].strip()
            elif line.startswith("source:"):
                source = line.split(":", 1)[1].strip()
    language = "te" if "telugu" in path.name else "en"
    chunks = []
    sections = re.split(r"\n## ", body)
    for section in sections[1:]:  # first part is the # heading/intro
        heading, _, content = section.partition("\n")
        content = content.strip()
        if len(content) < 40:
            continue
        chunks.append({
            "doc_id": path.stem, "doc_title": title,
            "section": heading.strip(), "text": content,
            "language": language, "source": source,
            "file": f"backend/knowledge_base/{path.name}",
        })
    return {"doc_id": path.stem, "title": title, "language": language,
            "source": source, "file": f"backend/knowledge_base/{path.name}",
            "sections": [c["section"] for c in chunks]}, chunks


def load_knowledge_base(kb_dir: Path = KB_DIR):
    docs, chunks = [], []
    for path in sorted(kb_dir.glob("*.md")):
        doc, doc_chunks = _parse_doc(path)
        docs.append(doc)
        chunks.extend(doc_chunks)
    return docs, chunks


def _kb_fingerprint(kb_dir: Path = KB_DIR):
    digest = hashlib.sha256()
    for path in sorted(kb_dir.glob("*.md")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


# ---------- TF-IDF index ----------
def build_index(kb_dir: Path = KB_DIR):
    from sklearn.feature_extraction.text import TfidfVectorizer
    docs, chunks = load_knowledge_base(kb_dir)
    corpus = [f"{c['doc_title']} {c['section']} {c['text']}" for c in chunks]
    vectorizer = TfidfVectorizer(
        lowercase=True, ngram_range=(1, 2), sublinear_tf=True,
        token_pattern=r"(?u)[^\W\d_][\w]*")
    matrix = vectorizer.fit_transform(corpus)
    return {"docs": docs, "chunks": chunks, "vectorizer": vectorizer,
            "matrix": matrix, "fingerprint": _kb_fingerprint(kb_dir),
            "built_at": str(date.today()), "retriever": "tfidf-cosine-v1"}


def save_index(index, path: Path = INDEX_PATH):
    import joblib
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(index, path, compress=3)
    return str(path)


def get_index():
    """Load persisted index if it matches the KB on disk, else build in
    memory (fast: the KB is small). Cached per process."""
    global _index_cache
    if _index_cache is not None:
        return _index_cache
    index = None
    try:
        if INDEX_PATH.exists():
            import joblib
            candidate = joblib.load(INDEX_PATH)
            if candidate.get("fingerprint") == _kb_fingerprint():
                index = candidate
    except Exception:
        index = None
    if index is None:
        index = build_index()
    _index_cache = index
    return index


def retrieve(question: str, language: str = "en", top_k: int = 4):
    from sklearn.metrics.pairwise import cosine_similarity
    index = get_index()
    query_vec = index["vectorizer"].transform([question])
    scores = cosine_similarity(query_vec, index["matrix"]).ravel()
    ranked = []
    for i, score in enumerate(scores):
        chunk = index["chunks"][i]
        adjusted = float(score)
        if language == "te" and chunk["language"] == "te":
            adjusted *= 1.6
        elif language == "en" and chunk["language"] == "te":
            adjusted *= 0.4
        ranked.append((adjusted, float(score), chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    results = []
    for adjusted, raw, chunk in ranked[:top_k]:
        if raw <= 0.02:
            continue
        results.append({**chunk, "score": round(raw, 4),
                        "adjusted_score": round(adjusted, 4)})
    return results, index


# ---------- answer composition ----------
def _sentences(text, limit=2):
    parts = re.split(r"(?<=[.!?।])\s+", text.replace("\n", " "))
    return " ".join(p.strip() for p in parts[:limit] if p.strip())


def _extractive_answer(question, chunks, language):
    if not chunks:
        if language == "te":
            return ("ఈ ప్రశ్నకు సంబంధించిన సమాచారం మా knowledge base లో "
                    "దొరకలేదు. దయచేసి మీ agriculture / horticulture officer "
                    "ని అడగండి, లేదా ప్రశ్నను ఇంకో విధంగా అడగండి.")
        return ("I could not find relevant guidance in the CROPCAST knowledge "
                "base for that question. Please ask your local agriculture / "
                "horticulture officer, or try rephrasing (for example about "
                "glut risk, mandi prices, schemes, or post-harvest handling).")
    intro = ("మా knowledge base ప్రకారం:" if language == "te"
             else "From the CROPCAST knowledge base:")
    lines = [intro]
    for i, chunk in enumerate(chunks[:3], start=1):
        lines.append(f"- {_sentences(chunk['text'])} [{i}]")
    return "\n".join(lines)


def _http_post_json(url, payload, headers):
    import httpx
    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
    kwargs = {"timeout": 45, "trust_env": False}
    if proxy:
        kwargs["proxy"] = proxy
    if os.getenv("SSL_CERT_FILE"):
        kwargs["verify"] = os.environ["SSL_CERT_FILE"]
    with httpx.Client(**kwargs) as client:
        resp = client.post(url, json=payload, headers=headers)
    resp.raise_for_status()
    return resp.json()


def _llm_answer(question, chunks, language):
    """Returns (answer, provider) or (None, None). Grounded in chunks only."""
    context = "\n\n".join(
        f"[{i}] {c['doc_title']} — {c['section']}\n{c['text']}"
        for i, c in enumerate(chunks, start=1))
    lang_name = "natural everyday Telugu" if language == "te" else "simple English"
    prompt = (
        "You are the CROPCAST AI advisory assistant for tomato farmers in "
        "Telangana and Andhra Pradesh. Answer ONLY from the sources below. "
        "Cite sources as [1], [2] etc. Never invent prices, scheme amounts, "
        "dates or guarantees. If the sources do not answer the question, "
        f"say so. Answer in {lang_name}.\n\nSources:\n{context}\n\n"
        f"Question: {question}")
    try:
        if os.getenv("OPENAI_API_KEY"):
            data = _http_post_json(
                "https://api.openai.com/v1/chat/completions",
                {"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                 "messages": [{"role": "user", "content": prompt}],
                 "temperature": 0.2},
                {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
            return data["choices"][0]["message"]["content"].strip(), "openai"
        if os.getenv("GEMINI_API_KEY"):
            model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
            data = _http_post_json(
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent",
                {"contents": [{"parts": [{"text": prompt}]}]},
                {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip(), "gemini"
    except Exception:
        return None, None
    return None, None


def ask(question: str, language: str = "en", top_k: int = 4):
    language = "te" if language == "te" else "en"
    chunks, index = retrieve(question, language=language, top_k=top_k)
    citations = [{"n": i, "doc_title": c["doc_title"], "section": c["section"],
                  "file": c["file"], "language": c["language"],
                  "score": c["score"]}
                 for i, c in enumerate(chunks, start=1)]
    answer, provider = (None, None)
    if chunks:
        answer, provider = _llm_answer(question, chunks, language)
    if answer:
        mode = "llm"
        mode_note = (f"Answer generated by {provider} grounded only in the "
                     "retrieved knowledge-base chunks cited below.")
    else:
        answer = _extractive_answer(question, chunks, language)
        mode = "extractive"
        mode_note = ("No LLM API key configured (or provider unavailable): "
                     "answer is composed extractively from the retrieved "
                     "knowledge-base text. Set OPENAI_API_KEY or "
                     "GEMINI_API_KEY in the backend environment for "
                     "generated answers.")
    return {
        "question": question, "language": language, "answer": answer,
        "mode": mode, "mode_note": mode_note, "provider": provider,
        "citations": citations,
        "retrieved_chunks": [
            {"doc_title": c["doc_title"], "section": c["section"],
             "text": c["text"], "score": c["score"], "language": c["language"]}
            for c in chunks],
        "retriever": index.get("retriever", "tfidf-cosine-v1"),
        "disclaimer": DISCLAIMER,
    }


def list_docs():
    index = get_index()
    return {"documents": index["docs"], "chunks": len(index["chunks"]),
            "retriever": index.get("retriever"),
            "index_built_at": index.get("built_at"),
            "note": "Curated general guidance; verify scheme/agronomy "
                    "specifics with official sources."}
