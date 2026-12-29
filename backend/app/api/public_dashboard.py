from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.services.gap_detection.engine import detect_gaps
from app.services.graph_rag.answer import answer_graph_rag
from app.services.graph_rag.pipeline import retrieve_graph_rag
from app.services.knowledge_graph.neo4j import run
from app.services.trends.engine import analyze_all

router = APIRouter(prefix="/api/v1/public", tags=["public-dashboard"])


@router.get("/overview")
def overview() -> dict[str, Any]:
    rows = run(
        "MATCH (n) WITH labels(n)[0] AS label, count(n) AS count "
        "RETURN label, count ORDER BY count DESC"
    )
    relationships = run("MATCH ()-[r]->() RETURN count(r) AS count")
    counts = {str(row["label"]): int(row["count"]) for row in rows if row.get("label")}
    return {
        "source": "neo4j",
        "papers_indexed": counts.get("Paper", 0),
        "concepts": sum(v for k, v in counts.items() if k != "Paper"),
        "evidence_links": int(relationships[0]["count"]) if relationships else 0,
        "node_counts": counts,
    }


@router.get("/graph")
def public_graph(limit: int = Query(100, ge=10, le=150)) -> dict[str, Any]:
    """Return a bounded, evidence-backed slice of the indexed knowledge graph."""
    rows = run(
        """
        MATCH (source)-[rel]->(target)
        WHERE
            (source:Paper OR EXISTS { MATCH (:Paper)-[]-(source) })
            AND
            (target:Paper OR EXISTS { MATCH (:Paper)-[]-(target) })
        RETURN
            elementId(source) AS source_id,
            labels(source) AS source_labels,
            coalesce(source.title, source.name, toString(source.id), elementId(source)) AS source_name,
            elementId(target) AS target_id,
            labels(target) AS target_labels,
            coalesce(target.title, target.name, toString(target.id), elementId(target)) AS target_name,
            type(rel) AS relationship
        ORDER BY relationship
        LIMIT $limit
        """,
        limit=limit,
    )
    nodes: dict[str, dict[str, str]] = {}
    edges: list[dict[str, str]] = []
    for row in rows:
        source_id = str(row["source_id"])
        target_id = str(row["target_id"])
        nodes[source_id] = {
            "id": source_id,
            "label": str((row.get("source_labels") or ["Entity"])[0]),
            "name": str(row.get("source_name") or "Unnamed entity"),
        }
        nodes[target_id] = {
            "id": target_id,
            "label": str((row.get("target_labels") or ["Entity"])[0]),
            "name": str(row.get("target_name") or "Unnamed entity"),
        }
        edges.append({
            "source": source_id,
            "target": target_id,
            "relationship": str(row.get("relationship") or "RELATED_TO"),
        })
    return {
        "source": "neo4j",
        "scope": "indexed_corpus",
        "nodes": list(nodes.values()),
        "edges": edges,
        "truncated": len(rows) == limit,
    }


@router.get("/papers")
def public_papers(limit: int = Query(8, ge=1, le=20)) -> dict[str, Any]:
    """Expose minimal metadata for recently indexed public corpus papers."""
    rows = run(
        """
        MATCH (p:Paper)
        RETURN p.id AS id, p.title AS title, p.year AS year, p.doi AS doi
        ORDER BY p.year DESC, p.title ASC
        LIMIT $limit
        """,
        limit=limit,
    )
    return {"source": "neo4j", "scope": "indexed_corpus", "items": rows, "count": len(rows)}


@router.get("/gaps")
def public_gaps(limit: int = Query(20, ge=1, le=50)):
    return detect_gaps(limit=limit)


@router.get("/trends")
def public_trends(limit: int = Query(30, ge=1, le=50)):
    return analyze_all(limit)


class GraphRAGRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    limit: int = Field(default=8, ge=1, le=20)
    year: int | None = Field(default=None, ge=1900, le=2100)
    topic: str | None = None
    dataset: str | None = None


@router.post("/graph-rag/retrieve")
def public_graph_rag(payload: GraphRAGRequest):
    filters = {"year": payload.year, "topic": payload.topic, "dataset": payload.dataset}
    return retrieve_graph_rag(payload.query, limit=payload.limit, filters=filters)

@router.post("/graph-rag/ask")
async def public_graph_rag_ask(payload: GraphRAGRequest):
    """Return an evidence-grounded natural-language answer for the public dashboard."""
    filters = {"year": payload.year, "topic": payload.topic, "dataset": payload.dataset}
    return await answer_graph_rag(payload.query, limit=payload.limit, filters=filters)
