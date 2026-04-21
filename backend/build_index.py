"""Build FAISS index from course_materials/.

Sources:
  - course_materials/lectures/*.md   (lectures, chunked)
  - course_materials/faq.json         (FAQ entries, atomic)

Output: data/faiss_index.bin + data/metadata.npy
"""
import os
from pathlib import Path

import faiss
import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

from .rag import load_lectures, load_faq


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY missing in .env")
client = OpenAI(api_key=OPENAI_API_KEY)

LECTURES = BASE_DIR / "course_materials" / "lectures"
FAQ = BASE_DIR / "course_materials" / "faq.json"
INDEX_PATH = BASE_DIR / "data" / "faiss_index.bin"
META_PATH = BASE_DIR / "data" / "metadata.npy"


def embed_texts(texts: list[str], batch_size: int = 100) -> np.ndarray:
    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = client.embeddings.create(model="text-embedding-3-small", input=batch)
        vectors.extend(d.embedding for d in resp.data)
        print(f"  embedded {i + len(batch)}/{len(texts)}")
    return np.array(vectors, dtype="float32")


def main() -> None:
    print(f"Loading lectures from {LECTURES}")
    items = load_lectures(LECTURES)
    print(f"  {len(items)} chunks from lectures")
    print(f"Loading FAQ from {FAQ}")
    items.extend(load_faq(FAQ))
    print(f"  {len(items)} total items (lectures + faq)")

    texts = [f"{it['title']}\n{it['text']}" for it in items]
    print(f"Embedding {len(texts)} items...")
    vectors = embed_texts(texts)

    index = faiss.IndexFlatL2(vectors.shape[1])
    index.add(vectors)
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_PATH))

    # metadata как numpy array объектов
    meta = np.array(items, dtype=object)
    np.save(META_PATH, meta)

    by_module: dict[str, int] = {}
    by_level: dict[str, int] = {}
    for it in items:
        by_module[it["module"]] = by_module.get(it["module"], 0) + 1
        by_level[it["level"]] = by_level.get(it["level"], 0) + 1

    print(f"\nSaved {INDEX_PATH} ({INDEX_PATH.stat().st_size // 1024} KB)")
    print(f"Saved {META_PATH}")
    print(f"\nBy module: {by_module}")
    print(f"By level:  {by_level}")


if __name__ == "__main__":
    main()
