import json
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

import httpx
from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from ..config import Settings
from ..schemas import SchemeFilters, SchemeRecord
from .embeddings import DIMENSION, DENSE_MODEL, SPARSE_MODEL

Profile = Literal["section", "legacy"]
NETWORK_ERRORS = (ResponseHandlingException, UnexpectedResponse, httpx.HTTPError)
PAYLOAD_INDEXES = ("scheme_id", "state_key", "category_keys", "status", "scope", "section")


class IndexUnavailable(RuntimeError):
    """A missing, unreachable, or incompatible Qdrant index."""


@lru_cache(maxsize=8)
def qdrant_client(url: str, key: str | None, timeout: int) -> QdrantClient:
    endpoint = urlsplit(url)
    port = endpoint.port or (443 if endpoint.scheme == "https" else 6333)
    return QdrantClient(url=url, port=port, api_key=key, timeout=timeout, check_compatibility=False)


class VectorStore:
    def __init__(self, settings: Settings, profile: Profile = "section"):
        if not settings.qdrant_url:
            raise IndexUnavailable("Set QDRANT_URL and ingest the catalog first.")
        if (settings.dense_embedding_model, settings.sparse_embedding_model) != (DENSE_MODEL, SPARSE_MODEL):
            raise IndexUnavailable("The index requires BAAI/bge-small-en-v1.5 and Qdrant/bm25.")
        self.settings = settings
        self.name = settings.qdrant_collection
        self.profile = profile
        self.signature = {
            "schema": 1,
            "profile": profile,
            "dense_model": settings.dense_embedding_model,
            "sparse_model": settings.sparse_embedding_model if profile == "section" else None,
            "tokens": [settings.chunk_target_tokens, settings.chunk_max_tokens, settings.chunk_overlap_tokens],
        }
        self.target = json.dumps([settings.qdrant_url.rstrip("/"), self.name, self.signature], sort_keys=True)
        secret = settings.qdrant_api_key
        self.client = qdrant_client(
            settings.qdrant_url, secret.get_secret_value() if secret else None, settings.qdrant_timeout,
        )

    def ensure(self, owner: str, *, create: bool = False, prepare_indexes: bool = False) -> models.CollectionInfo:
        metadata = {"civinsight": self.signature, "catalog_owner": owner}
        if create and not self.client.collection_exists(self.name):
            self.client.create_collection(
                self.name,
                vectors_config={"dense": models.VectorParams(size=DIMENSION, distance=models.Distance.COSINE)},
                sparse_vectors_config=(
                    {"sparse": models.SparseVectorParams(modifier=models.Modifier.IDF)}
                    if self.profile == "section" else None
                ),
                hnsw_config=models.HnswConfigDiff(m=self.settings.hnsw_m, ef_construct=self.settings.hnsw_ef_construct),
                metadata=metadata,
            )
        info = self.client.get_collection(self.name)
        vectors = info.config.params.vectors
        dense = vectors.get("dense") if isinstance(vectors, dict) else None
        sparse = info.config.params.sparse_vectors or {}
        hnsw = info.config.hnsw_config
        compatible = (
            dense is not None and set(vectors) == {"dense"}
            and dense.size == DIMENSION and dense.distance == models.Distance.COSINE
            and (set(sparse) == {"sparse"} and sparse["sparse"].modifier == models.Modifier.IDF
                 if self.profile == "section" else not sparse)
            and hnsw.m == self.settings.hnsw_m and hnsw.ef_construct == self.settings.hnsw_ef_construct
            and all((info.config.metadata or {}).get(key) == value for key, value in metadata.items())
        )
        if not compatible:
            raise IndexUnavailable("Qdrant collection is incompatible or belongs to another catalog. Use a new collection and catalog.")
        if prepare_indexes:
            for field in PAYLOAD_INDEXES:
                entry = info.payload_schema.get(field)
                if entry is None:
                    self.client.create_payload_index(self.name, field, models.PayloadSchemaType.KEYWORD, wait=True)
                elif entry.data_type != models.PayloadSchemaType.KEYWORD:
                    raise IndexUnavailable(f"Qdrant payload index {field} must be a keyword index.")
        return info

    def upsert(self, points: list[models.PointStruct]) -> None:
        if points:
            self.client.upsert(self.name, points, wait=True)

    def prune(self, record: SchemeRecord, keep: list[str]) -> None:
        self.client.delete(
            self.name,
            models.Filter(
                must=[keyword("scheme_id", record.scheme_id)],
                must_not=[models.HasIdCondition(has_id=keep)] if keep else None,
            ),
            wait=True,
        )

    def statistics(self) -> dict:
        info = self.client.get_collection(self.name)
        return {
            "collection": self.name,
            "points": self.client.count(self.name, exact=True).count,
            "indexed_vectors": info.indexed_vectors_count,
            "collection_status": info.status.value,
            "payload_indexes": {name: index.points for name, index in info.payload_schema.items()},
        }


def keyword(key: str, value: str) -> models.FieldCondition:
    return models.FieldCondition(key=key, match=models.MatchValue(value=value))


def query_filter(filters: SchemeFilters, categories: list[str], pending: set[str]) -> models.Filter:
    must = []
    excluded = [keyword("status", "archived")]
    if pending:
        excluded.append(models.FieldCondition(key="scheme_id", match=models.MatchAny(any=sorted(pending))))
    if filters.state:
        must.append(models.Filter(should=[keyword("state_key", filters.state.casefold()), keyword("scope", "central")]))
    if filters.category:
        must.append(models.FieldCondition(key="category_keys", match=models.MatchAny(any=categories)))
    return models.Filter(must=must, must_not=excluded)
