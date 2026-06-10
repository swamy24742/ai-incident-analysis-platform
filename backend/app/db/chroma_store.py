
import hashlib
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from backend.app.utils import config

CHROMA_PATH = "./chroma_data"
COLLECTION_NAME = "incident_memory"


class GeminiEmbeddingFunction(EmbeddingFunction[Documents]):
    def __init__(self) -> None:
        self.model = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=config.GOOGLE_API_KEY
        )

    def __call__(self, input: Documents) -> Embeddings:
        return self.model.embed_documents(list(input))


client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    embedding_function=GeminiEmbeddingFunction(),
    metadata={"hnsw:space": "cosine"}
)


def build_incident_id(parsed: Dict[str, Any]) -> str:
    base = str({
        "service_name": parsed.get("service_name"),
        "environment": parsed.get("environment"),
        "error_type": parsed.get("error_type"),
        "message": parsed.get("message"),
        "stack_trace": parsed.get("stack_trace"),
    })
    return hashlib.sha256(base.encode()).hexdigest()


def build_incident_document(
    parsed: Dict[str, Any],
    root_cause: Dict[str, Any],
    fixes: Optional[Dict[str, Any]] = None
) -> str:
    return f"""
service: {parsed.get('service_name', '')}
environment: {parsed.get('environment', '')}
severity: {parsed.get('severity', '')}
language: {parsed.get('language', '')}
error_type: {parsed.get('error_type', '')}
message: {parsed.get('message', '')}
stack_trace: {parsed.get('stack_trace', '')}

probable_cause: {root_cause.get('probable_cause', '')}
confidence: {root_cause.get('confidence', '')}
recommendation: {root_cause.get('recommendation', '')}

fixes: {fixes if fixes else ''}
""".strip()


def build_metadata(parsed: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "service_name": parsed.get("service_name", "unknown"),
        "environment": parsed.get("environment", "unknown"),
        "severity": parsed.get("severity", "unknown"),
        "language": parsed.get("language", "unknown"),
        "error_type": parsed.get("error_type", "unknown"),
        "source": "runtime_incident",
    }


def save_incident(
    parsed: Dict[str, Any],
    root_cause: Dict[str, Any],
    fixes: Optional[Dict[str, Any]] = None
) -> str:
    incident_id = build_incident_id(parsed)
    document = build_incident_document(parsed, root_cause, fixes)
    metadata = build_metadata(parsed)

    collection.upsert(
        ids=[incident_id],
        documents=[document],
        metadatas=[metadata]
    )
    return incident_id


def _safe_and_filter(parsed: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    clauses = []

    service_name = parsed.get("service_name")
    environment = parsed.get("environment")
    error_type = parsed.get("error_type")

    if service_name:
        clauses.append({"service_name": {"$eq": service_name}})
    if environment:
        clauses.append({"environment": {"$eq": environment}})
    if error_type:
        clauses.append({"error_type": {"$eq": error_type}})

    if not clauses:
        return None

    if len(clauses) == 1:
        return clauses[0]

    return {"$and": clauses}


def find_similar_incidents(
    parsed: Dict[str, Any],
    n_results: int = 3
) -> List[Dict[str, Any]]:
    query_text = f"""
service: {parsed.get('service_name', '')}
environment: {parsed.get('environment', '')}
severity: {parsed.get('severity', '')}
language: {parsed.get('language', '')}
error_type: {parsed.get('error_type', '')}
message: {parsed.get('message', '')}
stack_trace: {parsed.get('stack_trace', '')}
""".strip()

    where_filter = _safe_and_filter(parsed)

    query_kwargs = {
        "query_texts": [query_text],
        "n_results": n_results,
    }

    if where_filter:
        query_kwargs["where"] = where_filter

    results = collection.query(**query_kwargs)

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    ids = results.get("ids", [[]])[0]

    similar_incidents = []
    for i, doc in enumerate(documents):
        similar_incidents.append({
            "id": ids[i] if i < len(ids) else None,
            "document": doc,
            "metadata": metadatas[i] if i < len(metadatas) else {},
            "distance": distances[i] if i < len(distances) else None,
        })

    return similar_incidents