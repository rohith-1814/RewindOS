"""Optional, local, in-memory ranking. No remote model lookup."""

import os
from functools import lru_cache


@lru_cache(maxsize=1)
def model(folder):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        folder, local_files_only=True, trust_remote_code=False, device="cpu"
    )


def rank(query, docs):
    import faiss

    encoder = model(os.environ["REWIND_MODEL"])
    data = encoder.encode(
        [query, *docs], normalize_embeddings=True, convert_to_numpy=True
    )
    index = faiss.IndexFlatIP(data.shape[1])
    index.add(data[1:])
    values, idx = index.search(data[:1], min(12, len(docs)))
    return [(int(i), float(v)) for i, v in zip(idx[0], values[0]) if v >= 0.35]
