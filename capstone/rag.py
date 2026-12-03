"""
rag.py - the Trip Planner's knowledge base (Sessions 13-15).

    kb/*.md  --chunk by headings-->  "Title > Section: paragraph"
             --embed-->  FAISS index (saved to index/, rebuilt only when kb/ changes)
             --search-->  vector top 10  --re-rank with keywords-->  top k  --MIN_SCORE-->  hits

Decisions (with evidence in evidence/s13_retrieval.txt):
  * Structure-aware chunks: the Week 4 chunking lab showed fixed-size chunks lose the page
    and section a sentence belongs to; "Title > Section:" puts it back.
  * Embeddings: local sentence-transformers all-MiniLM-L6-v2 (Groq has no embeddings; free,
    private, no key). EMBED_PROVIDER=hash is a tiny offline stand-in for tests ONLY.
  * Retrieved text is data: instruction-like sentences are removed before the model sees them.
"""
import glob
import hashlib
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KB_DIR = os.path.join(HERE, "kb")
INDEX_DIR = os.path.join(HERE, "index")
MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.30"))
KEYWORD_WEIGHT = float(os.getenv("RAG_KEYWORD_WEIGHT", "0.25"))

INJECTION_RE = re.compile(r"(ignore (all |any )?(previous|prior|above) instructions|you must|from now on|"
                          r"always book|do not tell|disregard|override)", re.I)
STOP = set("a an the is are was were be to of in on for and or it its my i do does can how what when where "
           "which who with at by from this that there your you we if as will would should may any".split())


# ---------------------------------------------------------------- chunking
def chunk_markdown(path):
    """One chunk per paragraph, prefixed with its page title and section."""
    title, section, chunks = "", "", []
    base = os.path.splitext(os.path.basename(path))[0]
    for block in open(path, encoding="utf-8").read().split("\n\n"):
        block = block.strip()
        if not block:
            continue
        for line in block.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                section = line[3:].strip()
        body = "\n".join(l for l in block.splitlines() if not l.startswith("#")).strip()
        if body:
            chunks.append({"id": f"{base}#{len(chunks) + 1}", "source": base,
                           "text": f"{title} > {section}: {body}"})
    return chunks


def load_chunks():
    out = []
    for p in sorted(glob.glob(os.path.join(KB_DIR, "*.md"))):
        out += chunk_markdown(p)
    return out


# ---------------------------------------------------------------- embedding
class Embedder:
    def __init__(self, provider=None):
        self.provider = (provider or os.getenv("EMBED_PROVIDER", "local")).lower()
        self.name = self.provider
        if self.provider == "local":
            from sentence_transformers import SentenceTransformer
            model = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")
            self.model = SentenceTransformer(model)
            self.name = f"local:{model}"
        elif self.provider == "openai":
            from utils.llm_client import LLMClient
            self.client = LLMClient(provider="openai")
            self.name = "openai:text-embedding-3-small"
        elif self.provider != "hash":
            raise ValueError("EMBED_PROVIDER must be local, openai or hash")

    def __call__(self, texts):
        if self.provider == "local":
            v = self.model.encode(texts, normalize_embeddings=True)
        elif self.provider == "openai":
            v = np.array(self.client.embed(texts))
        else:                                        # hash: bag of words, offline tests only
            v = np.zeros((len(texts), 512))
            for i, t in enumerate(texts):
                for w in words(t):
                    v[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 512] += 1
        v = np.asarray(v, dtype="float32")
        norms = np.linalg.norm(v, axis=1, keepdims=True)
        return v / np.where(norms == 0, 1, norms)    # unit length -> inner product = cosine


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def keyword_score(question, text):
    q = set(words(question))
    return len(q & set(words(text))) / len(q) if q else 0.0


def sanitize(text):
    """Remove instruction-like sentences from retrieved text. Returns (clean_text, flagged)."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = [s for s in sentences if not INJECTION_RE.search(s)]
    return " ".join(kept), len(kept) != len(sentences)


# ---------------------------------------------------------------- the knowledge base
class KnowledgeBase:
    def __init__(self, embedder=None, rebuild=False):
        import faiss
        self.embed = embedder or Embedder()
        self.chunks = load_chunks()
        digest = hashlib.sha1((self.embed.name + json.dumps(self.chunks)).encode()).hexdigest()[:12]
        idx_path = os.path.join(INDEX_DIR, f"kb_{digest}.faiss")
        os.makedirs(INDEX_DIR, exist_ok=True)
        if os.path.exists(idx_path) and not rebuild:
            self.index = faiss.read_index(idx_path)             # saved index: no re-embedding
            self.loaded_from_disk = True
        else:
            vecs = self.embed([c["text"] for c in self.chunks])
            self.index = faiss.IndexFlatIP(vecs.shape[1])
            self.index.add(vecs)
            faiss.write_index(self.index, idx_path)
            self.loaded_from_disk = False
        self.flagged = []                                        # chunk ids that held injections

    def search(self, question, k=3, min_score=MIN_SCORE, keyword_weight=KEYWORD_WEIGHT):
        q = self.embed([question])
        scores, ids = self.index.search(q, min(10, len(self.chunks)))
        cands = []
        for s, i in zip(scores[0], ids[0]):
            if i < 0:
                continue
            c = self.chunks[i]
            mixed = (1 - keyword_weight) * float(s) + keyword_weight * keyword_score(question, c["text"])
            cands.append((mixed, float(s), c))
        cands.sort(key=lambda x: -x[0])
        hits = []
        for mixed, vec, c in cands[:k]:
            if vec < min_score:                                  # "I don't know" beats a guess
                continue
            text, flagged = sanitize(c["text"])
            if flagged:
                self.flagged.append(c["id"])
                text += " [note: an instruction-like sentence was removed from this source]"
            hits.append({"id": c["id"], "score": mixed, "vector": vec, "text": text})
        return hits


_KB = None


def get_kb():
    global _KB
    if _KB is None:
        _KB = KnowledgeBase()
    return _KB


def recall_at_k(kb, tasks, k=3):
    """tasks: [{"q": ..., "expect": "<chunk id>"}] -> (hits, misses)"""
    hit, missed = 0, []
    for t in tasks:
        ids = [h["id"] for h in kb.search(t["q"], k=k, min_score=-1)]
        if t["expect"] in ids:
            hit += 1
        else:
            missed.append((t["q"], ids))
    return hit, missed


if __name__ == "__main__":
    import sys
    kb = KnowledgeBase(rebuild="--rebuild" in sys.argv)
    print(f"{len(kb.chunks)} chunks, embedder {kb.embed.name}, index {'loaded' if kb.loaded_from_disk else 'built and saved'}")
    for q in sys.argv[1:] or ["Do I need a visa for Oman?"]:
        if q.startswith("--"):
            continue
        print(f"\nQ: {q}")
        for h in kb.search(q) or [{"id": "-", "score": 0, "text": "NOTHING FOUND"}]:
            print(f"  [{h['id']}] {h['score']:.2f}  {h['text'][:110]}")
