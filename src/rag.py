"""Section-aware PDF chunks, vector search and traceable dependency retrieval."""
import re
import hashlib
import numpy as np
from pypdf import PdfReader
from .config import ROOT, EMBED_MODEL, TOP_K

def chunks_from_pdf(path=ROOT/"Ferncastle_Home_Policy.pdf"):
    # Preserve table spacing. Skip the contents page headings before the body.
    text = "\n".join(p.extract_text(extraction_mode="layout") for p in PdfReader(path).pages)
    text = re.sub(r"(?m)^.*Ferncastle Home \| Customer Policy.*$", "", text)
    start = re.search(r"(?m)^\s*1\.1 Who we are\s*$", text)
    if not start:
        raise ValueError("Policy body not found")
    text = text[start.start():]
    headings = list(re.finditer(r"(?m)^\s*(\d{1,2}\.\d+|(?:9|10|11)\.)[ \t]+([^\n]+)", text))
    out=[]
    for i, h in enumerate(headings):
        section = h.group(1).rstrip(".")
        body = text[h.start():headings[i+1].start() if i+1<len(headings) else len(text)].strip()
        # Remove standalone main-section headers from the tail of preceding subsections.
        body = re.sub(r"(?m)^\s*[2-8]\. [^\n]+\s*$", "", body).strip()
        # Sections are short; table rows stay together. Chunk boundaries are subsection boundaries.
        out.append({"id": section+"-"+hashlib.sha256(body.encode()).hexdigest()[:10], "section":section, "text":body})
    if len(out)<20: raise ValueError("Incomplete policy extraction")
    return out

class VectorStore:
    def __init__(self, client=None):
        self.chunks=chunks_from_pdf()
        self.client=client
        self.mode="OpenAI embeddings / NumPy cosine vector store" if client else "local TF-IDF / NumPy cosine vector store"
        texts=[c["text"] for c in self.chunks]
        if client:
            self.matrix=self.embed(texts)
        else:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self.vectorizer=TfidfVectorizer(ngram_range=(1,2),stop_words="english",sublinear_tf=True)
            self.matrix=self.vectorizer.fit_transform(texts).toarray()
    def embed(self,texts):
        if self.client:
            e=self.client.embeddings.create(model=EMBED_MODEL,input=texts)
            arr=np.array([d.embedding for d in sorted(e.data,key=lambda x:x.index)])
        else:
            arr=self.vectorizer.transform(texts).toarray()
        return arr/np.maximum(np.linalg.norm(arr,axis=1,keepdims=True),1e-12)
    def retrieve(self, question, topics=(), dependencies=()):
        queries=[question,*topics]
        scores=(self.embed(queries) @ self.matrix.T).max(axis=0)
        indices=list(np.argsort(-scores)[:TOP_K])
        # Definitions, exceptions, and tables are fetched by section as explicit linked context.
        # All text is from indexed PDF chunks; no policy values live in the prompt/code.
        for n,c in enumerate(self.chunks):
            if c["section"] in dependencies and n not in indices: indices.append(n)
        return [{**self.chunks[n],"score":round(float(scores[n]),5),"retrieval":"cosine" if n in list(np.argsort(-scores)[:TOP_K]) else "linked section"} for n in indices]
