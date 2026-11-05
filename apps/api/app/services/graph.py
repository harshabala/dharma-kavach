from __future__ import annotations

import collections
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entity import Entity
from app.models.event import Event
from app.models.relationship import Relationship


def get_investigation_graph(
    db: Session,
    investigation_id: uuid.UUID,
    root_entity_id: uuid.UUID | None = None,
    max_hops: int | None = None,
    min_confidence: float | None = None,
    evidence_only: bool = False,
    predicate: str | None = None,
    as_of_date: datetime | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Extracts the graph structure for an investigation with hop expansion and filtering."""
    # 1. Fetch all relationships
    query = select(Relationship).where(Relationship.investigation_id == investigation_id)
    relationships = list(db.scalars(query).all())

    # Apply edge filters
    filtered_edges: list[Relationship] = []
    for rel in relationships:
        if min_confidence is not None and (
            rel.confidence is None or rel.confidence < min_confidence
        ):
            continue
        if evidence_only and not rel.evidence_ids:
            continue
        if predicate is not None and rel.predicate != predicate:
            continue
        if as_of_date is not None:
            if rel.valid_from and rel.valid_from > as_of_date:
                continue
            if rel.valid_to and rel.valid_to < as_of_date:
                continue
        filtered_edges.append(rel)

    # 2. Build adjacency for hop expansion if root_entity_id is given
    included_entity_ids: set[uuid.UUID] = set()
    included_edge_ids: set[uuid.UUID] = set()

    if root_entity_id is not None:
        included_entity_ids.add(root_entity_id)
        current_level = {root_entity_id}
        hops = max_hops if max_hops is not None else 1

        for _ in range(hops):
            next_level: set[uuid.UUID] = set()
            for edge in filtered_edges:
                if edge.subject_id in current_level and edge.object_id not in included_entity_ids:
                    next_level.add(edge.object_id)
                elif edge.object_id in current_level and edge.subject_id not in included_entity_ids:
                    next_level.add(edge.subject_id)
            included_entity_ids.update(next_level)
            current_level = next_level
            if not current_level:
                break

        # Induced subgraph: include all edges whose endpoints are both in the reached node set
        included_edge_ids = {
            edge.id
            for edge in filtered_edges
            if edge.subject_id in included_entity_ids and edge.object_id in included_entity_ids
        }
    else:
        # Include all filtered edges and all entities in the investigation
        included_edge_ids = {edge.id for edge in filtered_edges}
        entity_query = select(Entity).where(Entity.investigation_id == investigation_id)
        included_entity_ids = {e.id for e in db.scalars(entity_query).all()}

    # 3. Fetch entity details
    entities_query = select(Entity).where(
        Entity.investigation_id == investigation_id,
        Entity.id.in_(included_entity_ids) if included_entity_ids else False,
    )
    entities = list(db.scalars(entities_query).all())

    nodes = [
        {
            "id": str(e.id),
            "canonical_name": e.canonical_name,
            "schema": e.schema,
            "aliases": e.aliases,
            "properties": e.properties,
        }
        for e in entities
    ]

    edges = [
        {
            "id": str(rel.id),
            "subject_id": str(rel.subject_id),
            "predicate": rel.predicate,
            "object_id": str(rel.object_id),
            "confidence": rel.confidence,
            "status": rel.status,
            "evidence_ids": rel.evidence_ids,
            "valid_from": rel.valid_from.isoformat() if rel.valid_from else None,
            "valid_to": rel.valid_to.isoformat() if rel.valid_to else None,
        }
        for rel in filtered_edges
        if rel.id in included_edge_ids
    ]

    return {"nodes": nodes, "edges": edges}


def find_shortest_path(
    db: Session,
    investigation_id: uuid.UUID,
    source_id: uuid.UUID,
    target_id: uuid.UUID,
) -> dict[str, Any] | None:
    """Finds the shortest path between two entities in the investigation graph using BFS."""
    if source_id == target_id:
        source_e = db.get(Entity, source_id)
        if not source_e or source_e.investigation_id != investigation_id:
            return None
        return {
            "distance": 0,
            "nodes": [{"id": str(source_e.id), "canonical_name": source_e.canonical_name}],
            "edges": [],
        }

    query = select(Relationship).where(Relationship.investigation_id == investigation_id)
    edges = list(db.scalars(query).all())

    # Build adjacency list: node_id -> list of (neighbor_id, edge)
    adj: dict[uuid.UUID, list[tuple[uuid.UUID, Relationship]]] = collections.defaultdict(list)
    for edge in edges:
        adj[edge.subject_id].append((edge.object_id, edge))
        adj[edge.object_id].append((edge.subject_id, edge))

    queue = collections.deque([[source_id]])
    visited = {source_id}
    edge_map: dict[tuple[uuid.UUID, uuid.UUID], Relationship] = {}
    for edge in edges:
        edge_map[(edge.subject_id, edge.object_id)] = edge
        edge_map[(edge.object_id, edge.subject_id)] = edge

    shortest_path_nodes: list[uuid.UUID] | None = None

    while queue:
        path = queue.popleft()
        curr = path[-1]
        if curr == target_id:
            shortest_path_nodes = path
            break

        for neighbor, _ in adj[curr]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(path + [neighbor])

    if not shortest_path_nodes:
        return None

    entities_query = select(Entity).where(Entity.id.in_(shortest_path_nodes))
    entities_by_id = {e.id: e for e in db.scalars(entities_query).all()}
    path_entities = [entities_by_id[nid] for nid in shortest_path_nodes if nid in entities_by_id]
    nodes_out = [
        {"id": str(e.id), "canonical_name": e.canonical_name, "schema": e.schema}
        for e in path_entities
    ]

    edges_out = []
    for i in range(len(shortest_path_nodes) - 1):
        u, v = shortest_path_nodes[i], shortest_path_nodes[i + 1]
        edge = edge_map.get((u, v))
        if edge:
            edges_out.append(
                {
                    "id": str(edge.id),
                    "subject_id": str(edge.subject_id),
                    "predicate": edge.predicate,
                    "object_id": str(edge.object_id),
                }
            )

    return {
        "distance": len(shortest_path_nodes) - 1,
        "nodes": nodes_out,
        "edges": edges_out,
    }


def get_investigation_timeline(
    db: Session,
    investigation_id: uuid.UUID,
    entity_id: uuid.UUID | None = None,
) -> list[dict[str, Any]]:
    """Generates a chronologically unified timeline of events for an investigation."""
    events_query = select(Event).where(Event.investigation_id == investigation_id)
    events = list(db.scalars(events_query).all())

    timeline: list[dict[str, Any]] = []

    for ev in events:
        if entity_id and str(entity_id) not in [str(eid) for eid in (ev.entity_ids or [])]:
            continue
        timeline.append(
            {
                "id": str(ev.id),
                "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                "event_type": ev.event_type,
                "description": ev.description,
                "entity_ids": ev.entity_ids,
                "source": "event",
            }
        )

    # Sort timeline by timestamp ascending (null timestamps last)
    timeline.sort(
        key=lambda x: (
            0 if x["timestamp"] else 1,
            x["timestamp"] or "",
        )
    )
    return timeline
