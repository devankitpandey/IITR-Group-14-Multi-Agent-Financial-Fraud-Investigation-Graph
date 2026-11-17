"""Kishore — deterministic, source-attributed local RAG retrieval (offline default)."""
import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from fraudshield.schemas import Evidence

DEFAULT_KNOWLEDGE = Path(__file__).with_name('knowledge.json')
DOCS = json.loads(DEFAULT_KNOWLEDGE.read_text(encoding='utf-8'))  # Backward-compatible critic interface

class Retriever:
    def __init__(self, knowledge_path=None, min_relevance=0.03):
        self.path = Path(knowledge_path) if knowledge_path else DEFAULT_KNOWLEDGE
        self.docs = json.loads(self.path.read_text(encoding='utf-8'))
        if not self.docs or any(not all(d.get(k) for k in ('source_id','section','text','provenance')) for d in self.docs):
            raise ValueError('Knowledge documents must have source_id, section, text and provenance')
        ids = [d['source_id'] for d in self.docs]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate knowledge source IDs')
        self.min_relevance = min_relevance
        self.vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1,2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([self._body(d) for d in self.docs])

    @staticmethod
    def _body(d):
        return f"{d['section']} {d.get('scenario','')} {d['text']}"

    def search(self, query, k=3):
        if not isinstance(query, str) or not query.strip() or k < 1:
            return []
        similarities = cosine_similarity(self.vectorizer.transform([query]), self.matrix).ravel()
        ranking = sorted(range(len(self.docs)), key=lambda i: (-float(similarities[i]), self.docs[i]['source_id']))
        return [Evidence(source_id=self.docs[i]['source_id'], section=self.docs[i]['section'],
                         excerpt=self.docs[i]['text'], relevance=float(similarities[i]))
                for i in ranking if similarities[i] >= self.min_relevance][:k]

    def search_chroma(self, query, k=3):
        """Optional embeddings retrieval; requires chromadb + sentence-transformers and model download."""
        if not query.strip() or k < 1: return []
        import chromadb
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer('all-MiniLM-L6-v2')
        client = chromadb.Client()
        collection = client.get_or_create_collection('fraudshield_guidance_v3')
        collection.upsert(ids=[d['source_id'] for d in self.docs],
                          documents=[self._body(d) for d in self.docs],
                          embeddings=model.encode([self._body(d) for d in self.docs]).tolist())
        result = collection.query(query_embeddings=model.encode([query]).tolist(),
                                  n_results=min(k, len(self.docs)))
        lookup = {d['source_id']: d for d in self.docs}
        return [Evidence(source_id=i, section=lookup[i]['section'], excerpt=lookup[i]['text'])
                for i in result['ids'][0]]

    def search_case(self, signals=None, graph=None, labels=None, k=4):
        """Retrieve guidance for observed indicators; do not use ground-truth labels at inference."""
        graph = graph or {}
        phrases = ['transaction evidence investigation human review']
        if graph.get('paths'):
            phrases.append('rapid pass-through time ordered transfers account chain')
        if graph.get('cycles'):
            phrases.append('circular flow directed transfer cycle timestamps')
        for signal in signals or []:
            reasons = signal.reasons if hasattr(signal, 'reasons') else signal.get('reasons', [])
            phrases.extend(str(reason) for reason in reasons)
        # labels parameter is intentionally ignored to prevent leakage of ground truth.
        return self.search(' '.join(phrases), k=k)
