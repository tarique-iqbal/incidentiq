from __future__ import annotations

from qdrant_client.models import Distance, VectorParams


def collection_vector_params(dimension: int) -> VectorParams:
    return VectorParams(size=dimension, distance=Distance.COSINE)
