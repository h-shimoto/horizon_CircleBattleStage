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

