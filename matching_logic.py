import numpy as np
from sentence_transformers import SentenceTransformer
TAG_KEYWORDS = {"python":["python", "パイソン"],
                "Discord":["discord", "ディスコード"],}

def extract_tags(text: str) -> list[str]:
    normalized_text = text.casefold()
    tags = []

    for tag, keywords in TAG_KEYWORDS.items():
        if any(keyword.casefold() in normalized_text for keyword in keywords):
            tags.append(tag)
            
    return tags

def lad_model() -> SentenceTransformer:
    return SentenceTransformer("intfloat/multilingual-e5-small")

def embed_text(model: SentenceTransformer, text: str) -> list[float]:
    vector = model.encode(f"query: {text}", convert_to_numpy=True)
    return vector.tolist()

def cosine_similarity(left, right):
    left_vector = np.asarray(left, dtype=float)
    right_vector = np.asarray(right, dtype=float)

    length_product = np.linalg.norm(left_vector) * np.linalg.norm(right_vector)
    if length_product == 0:
        raise ValueError("長さが0のベクトルは比較できません")

    return float(np.dot(left_vector, right_vector) / length_product)