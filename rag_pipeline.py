"""RAG pipeline utilities shared between the notebook and LangGraph workflow.

Provides: model loading, dense_search, hybrid_search, rerank, hierarchical_retrieve, build_graph.
"""
"""Lightweight RAG pipeline with lazy model import to avoid heavy deps at import time."""
from rank_bm25 import BM25Okapi
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re
import networkx as nx

_MODEL = None
_EMBEDDINGS = None
_DOCUMENTS = None
_BM25 = None

def init_pipeline(documents):
    """
    Initialize pipeline with documents and lazy-load heavy model.
    This delays importing `sentence_transformers` until actually needed so tools
    that only import this module won't require ML libraries.
    """
    global _MODEL, _EMBEDDINGS, _DOCUMENTS, _BM25
    _DOCUMENTS = list(documents)
    tokens = [re.findall(r"\w+", d.lower()) for d in _DOCUMENTS]
    _BM25 = BM25Okapi(tokens)
    if _MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer
        except Exception as e:
            raise RuntimeError("Failed to import sentence-transformers. Install with CPU PyTorch wheel and ensure transformers is compatible. Error: " + str(e))
        _MODEL = SentenceTransformer('all-MiniLM-L6-v2')
    _EMBEDDINGS = _MODEL.encode(_DOCUMENTS, convert_to_numpy=True)
    return True

def dense_search(query, top_k=5):
    q_emb = _MODEL.encode([query], convert_to_numpy=True)
    sims = cosine_similarity(q_emb, _EMBEDDINGS)[0]
    idx = np.argsort(-sims)[:top_k]
    return [(int(i), float(sims[i]), _DOCUMENTS[int(i)]) for i in idx]

def hybrid_search(query, top_k=5, w_sparse=0.4, w_dense=0.6):
    tokens = re.findall(r"\w+", query.lower())
    bm25_scores = _BM25.get_scores(tokens)
    q_emb = _MODEL.encode([query], convert_to_numpy=True)
    dense_scores = cosine_similarity(q_emb, _EMBEDDINGS)[0]
    def norm(xs):
        xs = np.array(xs)
        if xs.max() - xs.min() < 1e-6:
            return np.zeros_like(xs)
        return (xs - xs.min()) / (xs.max() - xs.min())
    bs = norm(bm25_scores)
    ds = norm(dense_scores)
    final = w_sparse * bs + w_dense * ds
    idx = np.argsort(-final)[:top_k]
    return [(int(i), float(final[i]), _DOCUMENTS[int(i)]) for i in idx]

def rerank(query, candidates):
    q_emb = _MODEL.encode([query], convert_to_numpy=True)
    texts = [c[2] for c in candidates]
    emb = _MODEL.encode(texts, convert_to_numpy=True)
    sims = cosine_similarity(q_emb, emb)[0]
    idxs = np.argsort(-sims)
    return [candidates[i] for i in idxs]

def hierarchical_retrieve(query, top_sections=3, top_paragraphs=2, top_sentences=3):
    sec_scores = hybrid_search(query, top_k=top_sections)
    hits = []
    for sec in sec_scores:
        d = sec[2]
        paragraphs = [p.strip() for p in re.split(r'\n+', d) if p.strip()]
        for p in paragraphs[:top_paragraphs]:
            sents = [s.strip() for s in re.split(r'(?<=[\.!?]) +', p) if s.strip()]
            q_emb = _MODEL.encode([query], convert_to_numpy=True)
            sent_embs = _MODEL.encode(sents, convert_to_numpy=True) if sents else np.array([])
            if len(sents):
                sims = cosine_similarity(q_emb, sent_embs)[0]
                top_idx = np.argsort(-sims)[:top_sentences]
                for i in top_idx:
                    hits.append({'section_idx': sec[0], 'paragraph': p, 'sentence': sents[int(i)], 'score': float(sims[int(i)])})
    hits = sorted(hits, key=lambda x: -x['score'])
    return hits[:10]

def build_graph(documents, min_nodes=20):
    G = nx.Graph()
    entities = set()
    for d in documents:
        for m in re.findall(r"\b[A-Z]{2,}(?: [A-Z]{2,})*\b", d):
            entities.add(m)
    industry_nodes = ['Finance','SaaS','Manufacturing','Security','Policy','Product','Market','Compliance']
    all_nodes = list(entities) + industry_nodes
    for n in all_nodes:
        G.add_node(str(n), label=str(n))
    nodes = list(G.nodes())
    for i in range(len(nodes)):
        for j in range(i+1, min(i+4, len(nodes))):
            G.add_edge(nodes[i], nodes[j], weight=1)
    # add synthetic nodes if too small
    i = 0
    while len(G.nodes()) < min_nodes:
        n = f"Node-{i}"
        G.add_node(n)
        # connect to a random existing node
        if nodes:
            G.add_edge(n, nodes[i % len(nodes)])
        i += 1
    return G
