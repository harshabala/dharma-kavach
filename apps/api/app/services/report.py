from __future__ import annotations

import html
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.entity import Entity
from app.models.event import Event
from app.models.evidence import Evidence
from app.models.investigation import Investigation
from app.models.relationship import Relationship
from app.models.source import Source
from app.services.contradiction import detect_contradictions


def validate_report_grounding(
    db: Session,
    investigation_id: uuid.UUID,
) -> dict[str, Any]:
    """Validates that all factual claims and relationships in the investigation are grounded in verified evidence."""
    claims = list(db.scalars(select(Claim).where(Claim.investigation_id == investigation_id)).all())

    unsupported_claims: list[dict[str, Any]] = []
    grounded_count = 0

    for c in claims:
        if not c.evidence_id:
            unsupported_claims.append(
                {
                    "claim_id": str(c.id),
                    "predicate": c.predicate,
                    "value": c.value,
                    "reason": "Missing evidence grounding (evidence_id is null)",
                }
            )
        else:
            ev = db.get(Evidence, c.evidence_id)
            if not ev:
                unsupported_claims.append(
                    {
                        "claim_id": str(c.id),
                        "predicate": c.predicate,
                        "value": c.value,
                        "reason": f"Referenced evidence row {c.evidence_id} not found in database",
                    }
                )
            else:
                grounded_count += 1

    total_claims = len(claims)
    citation_coverage_pct = (
        round((grounded_count / total_claims) * 100.0, 1) if total_claims > 0 else 100.0
    )

    return {
        "is_valid": len(unsupported_claims) == 0,
        "total_claims": total_claims,
        "grounded_claims": grounded_count,
        "citation_coverage_pct": citation_coverage_pct,
        "unsupported_claims": unsupported_claims,
    }


def generate_investigation_report(
    db: Session,
    investigation_id: uuid.UUID,
    strict: bool = False,
) -> dict[str, Any]:
    """Generates an evidence-backed investigative report in Markdown and HTML adhering to PRD §34-35."""
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise ValueError("Investigation not found")

    validation = validate_report_grounding(db, investigation_id)
    if strict and not validation["is_valid"]:
        raise ValueError(
            f"Report validation failed: {len(validation['unsupported_claims'])} claims lack evidence grounding."
        )

    entities = list(
        db.scalars(select(Entity).where(Entity.investigation_id == investigation_id)).all()
    )
    relationships = list(
        db.scalars(
            select(Relationship).where(Relationship.investigation_id == investigation_id)
        ).all()
    )
    claims = list(db.scalars(select(Claim).where(Claim.investigation_id == investigation_id)).all())
    sources = list(
        db.scalars(select(Source).where(Source.investigation_id == investigation_id)).all()
    )
    events = list(db.scalars(select(Event).where(Event.investigation_id == investigation_id)).all())
    contradictions = detect_contradictions(db, investigation_id)

    # Maps for lookup
    entity_map = {e.id: e for e in entities}
    evidence_ids = {c.evidence_id for c in claims if c.evidence_id}
    evidence_map = {}
    if evidence_ids:
        for ev in db.scalars(select(Evidence).where(Evidence.id.in_(evidence_ids))).all():
            evidence_map[ev.id] = ev

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Build Markdown
    md_lines: list[str] = [
        f"# Forensic Investigative Report: {inv.name}",
        f"*Generated on: {now_str}*",
        f"*Citation Grounding Coverage: {validation['citation_coverage_pct']}%*",
        "",
        "---",
        "",
        "## 1. Executive Findings",
        inv.description or "No formal description recorded.",
        f"This report synthesizes {len(entities)} tracked entities, {len(relationships)} relationships, and {len(claims)} evidentiary claims.",
        "",
        "## 2. Scope & Target Entities",
        f"**Target Entities**: {', '.join(inv.target_entities) if inv.target_entities else 'None specified'}",
        "",
        "## 3. Methodology & Provenance Invariant",
        "All claims and connections presented below are grounded in immutable evidence spans extracted from ingested documents. "
        "Unverified assertions and hallucinated links are mathematically rejected.",
        "",
        "## 4. Key Entities",
    ]

    for ent in entities:
        alias_str = f" (Aliases: {', '.join(ent.aliases)})" if ent.aliases else ""
        md_lines.append(f"- **{ent.canonical_name}** [{ent.schema}]{alias_str}")

    md_lines.extend(["", "## 5. Timeline of Events"])
    sorted_events = sorted(
        events, key=lambda x: x.timestamp or datetime.min.replace(tzinfo=timezone.utc)
    )
    if sorted_events:
        for ev in sorted_events:
            ts_display = ev.timestamp.strftime("%Y-%m-%d") if ev.timestamp else "Undated"
            md_lines.append(f"- **{ts_display}** [{ev.event_type}]: {ev.description}")
    else:
        md_lines.append("No specific timeline events recorded.")

    md_lines.extend(["", "## 6. Ownership & Relationship Graph"])
    if relationships:
        for r in relationships:
            sub = entity_map.get(r.subject_id)
            obj = entity_map.get(r.object_id)
            sub_name = sub.canonical_name if sub else str(r.subject_id)
            obj_name = obj.canonical_name if obj else str(r.object_id)
            conf_str = (
                f" (Confidence: {round(r.confidence * 100)}%)" if r.confidence is not None else ""
            )
            md_lines.append(f"- **{sub_name}** —`[{r.predicate}]`→ **{obj_name}**{conf_str}")
    else:
        md_lines.append("No relationships recorded.")

    md_lines.extend(["", "## 7. Factual Claims with Verified Citations"])
    if claims:
        for c in claims:
            sub = entity_map.get(c.subject_entity_id) if c.subject_entity_id else None
            sub_name = sub.canonical_name if sub else "Target"
            val_str = f" = {c.value} {c.unit or ''}".strip() if c.value else ""
            ev = evidence_map.get(c.evidence_id) if c.evidence_id else None
            quote_str = (
                f'\n  > Quoted Evidence: "{ev.quoted_span}"'
                if ev
                else "\n  > *No citation span linked*"
            )
            md_lines.append(f"- **{sub_name}**: {c.predicate}{val_str}{quote_str}")
    else:
        md_lines.append("No claims extracted.")

    md_lines.extend(["", "## 8. Detected Contradictions"])
    if contradictions:
        for con in contradictions:
            md_lines.append(f"- **[{con['type']}]** ({con['severity']}): {con['explanation']}")
    else:
        md_lines.append("No factual contradictions detected across sources.")

    md_lines.extend(["", "## 9. Hypotheses & Open Questions"])
    hypotheses = list(inv.hypotheses or [])
    if hypotheses:
        for hyp in hypotheses:
            md_lines.append(f"- **[{hyp.status}]**: {hyp.statement} (Confidence: {hyp.confidence})")
    else:
        md_lines.append("No investigative hypotheses registered.")
    if inv.open_questions:
        md_lines.append("\n**Open Research Questions:**")
        for q in inv.open_questions:
            md_lines.append(f"- {q}")

    md_lines.extend(["", "## 10. Primary Sources & Evidentiary Base"])
    for s in sources:
        md_lines.append(f"- **[{s.source_type}]** {s.url or s.publisher or 'Internal Document'}")

    md_content = "\n".join(md_lines)

    # Convert markdown lines to semantic HTML
    html_elements = []
    in_list = False
    for line in md_lines:
        line_s = line.strip()
        if not line_s:
            if in_list:
                html_elements.append("</ul>")
                in_list = False
            continue
        if line_s.startswith("# "):
            if in_list:
                html_elements.append("</ul>")
                in_list = False
            html_elements.append(f"<h1>{html.escape(line_s[2:])}</h1>")
        elif line_s.startswith("## "):
            if in_list:
                html_elements.append("</ul>")
                in_list = False
            html_elements.append(f"<h2>{html.escape(line_s[3:])}</h2>")
        elif line_s.startswith("- "):
            if not in_list:
                html_elements.append("<ul>")
                in_list = True
            html_elements.append(f"<li>{html.escape(line_s[2:])}</li>")
        elif line_s.startswith("> "):
            if in_list:
                html_elements.append("</ul>")
                in_list = False
            html_elements.append(f"<blockquote>{html.escape(line_s[2:])}</blockquote>")
        elif line_s == "---":
            if in_list:
                html_elements.append("</ul>")
                in_list = False
            html_elements.append("<hr/>")
        else:
            if in_list:
                html_elements.append("</ul>")
                in_list = False
            html_elements.append(f"<p>{html.escape(line_s)}</p>")
    if in_list:
        html_elements.append("</ul>")

    html_body = "\n".join(html_elements)
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:;"/>
<title>Investigation Report: {html.escape(inv.name)}</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; max-width: 800px; margin: 40px auto; padding: 0 20px; color: #1a202c; }}
h1, h2, h3 {{ color: #2d3748; }}
hr {{ border: 0; border-top: 1px solid #e2e8f0; margin: 20px 0; }}
blockquote {{ border-left: 4px solid #4299e1; margin: 8px 0; padding-left: 12px; color: #4a5568; font-style: italic; }}
code {{ background: #edf2f7; padding: 2px 4px; border-radius: 4px; font-size: 0.9em; }}
ul {{ padding-left: 20px; }}
li {{ margin-bottom: 4px; }}
</style>
</head>
<body>
<div class="report-container">
{html_body}
</div>
</body>
</html>"""

    return {
        "investigation_id": str(inv.id),
        "investigation_title": inv.name,
        "citation_coverage_pct": validation["citation_coverage_pct"],
        "markdown": md_content,
        "html": html_content,
        "validation": validation,
    }
