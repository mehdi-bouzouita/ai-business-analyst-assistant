"""Deterministic draft checks and a requirements traceability matrix.

Structural errors and review warnings are separate. A clean report is not
proof of semantic correctness, stakeholder approval or absence of hallucinations.
"""
from collections import Counter
import re

from app.schemas.business_analysis import BusinessAnalysis

QUALITY_RULES_VERSION = "1.0"


def evaluate_quality(draft: BusinessAnalysis, business_context: str) -> dict:
    """Return a JSON-compatible report; never modify the draft or call a LLM."""
    issues = []
    groups = {
        "objectives": draft.objectives, "stakeholders": draft.stakeholders,
        "business_requirements": draft.business_requirements,
        "system_requirements": draft.system_requirements, "user_stories": draft.user_stories,
        "risks": draft.risks, "kpis": draft.kpis,
        "automation_opportunities": draft.automation_opportunities,
    }
    prefixes = {"objectives": "BO", "stakeholders": "ST", "business_requirements": "BR",
                "user_stories": "US", "risks": "R", "kpis": "KPI", "automation_opportunities": "AUTO"}

    def issue(code, severity, path, message):
        issues.append({"code": code, "severity": severity, "path": path, "message": message})

    counts = Counter(item.id for items in groups.values() for item in items)
    indexes = {group: {item.id: item for item in items if counts[item.id] == 1}
               for group, items in groups.items()}
    for group, items in groups.items():
        for i, item in enumerate(items):
            prefix = prefixes.get(group)
            if group == "system_requirements":
                prefix = "FR" if item.category == "functional" else "NFR"
            path = f"{group}[{i}].id"
            if not re.fullmatch(rf"{prefix}-[0-9]{{2,}}", item.id):
                issue("invalid_id", "error", path, f"Expected an identifier with prefix {prefix}- and at least two digits.")
            if counts[item.id] > 1:
                issue("duplicate_id", "error", path, "Identifier is not unique across the draft.")

    total_refs = valid_refs = 0
    links = {}
    relations = [
        ("business_requirements", "objective_ids", "objectives"),
        ("system_requirements", "business_requirement_ids", "business_requirements"),
        ("user_stories", "stakeholder_id", "stakeholders"),
        ("user_stories", "requirement_ids", "system_requirements"),
        ("kpis", "objective_ids", "objectives"),
        ("automation_opportunities", "requirement_ids", "system_requirements"),
    ]
    for source, field, target in relations:
        for i, item in enumerate(groups[source]):
            raw = getattr(item, field)
            refs = [raw] if isinstance(raw, str) else raw
            path = f"{source}[{i}].{field}"
            if not refs:
                issue("missing_reference", "error", path, "At least one traceability reference is required.")
            resolved = set()
            for j, ref in enumerate(refs):
                total_refs += 1
                ref_path = path if isinstance(raw, str) else f"{path}[{j}]"
                if ref not in indexes[target]:
                    issue("invalid_reference", "error", ref_path, f"Reference must resolve uniquely to {target}.")
                else:
                    valid_refs += 1
                    if ref in resolved:
                        issue("duplicate_reference", "warning", ref_path, "Repeated reference adds no traceability.")
                    resolved.add(ref)
            if counts[item.id] == 1:
                links[(source, item.id, field)] = resolved

    def linked(group, item_id, field):
        return links.get((group, item_id, field), set())

    # Whitespace normalization tolerates line wrapping, not invented words.
    normalize = lambda value: " ".join(value.split())
    source = normalize(business_context)
    explicit_count = verified = 0
    for group in ("objectives", "stakeholders", "business_requirements", "system_requirements", "constraints"):
        for i, item in enumerate(getattr(draft, group)):
            ev = item.evidence
            path = f"{group}[{i}].evidence"
            quote = normalize(ev.source_quote or "")
            if ev.origin == "explicit":
                explicit_count += 1
                if quote and quote in source:
                    verified += 1
                else:
                    issue("unverified_quote", "error", path, "Explicit evidence requires a nonempty quotation present in the input.")
            elif ev.source_quote is not None:
                issue("unexpected_quote", "warning", path, "Inferred or proposed evidence should have a null source quote.")
            if not ev.rationale.strip():
                issue("missing_rationale", "warning", path, "Explain the evidence classification.")

    active_br = {r.id for r in draft.business_requirements if r.priority != "Won't" and counts[r.id] == 1}
    active_sr = {r.id for r in draft.system_requirements if r.priority != "Won't" and counts[r.id] == 1}
    story_refs = set().union(*(linked("user_stories", s.id, "requirement_ids") for s in draft.user_stories))
    objective_refs = set().union(*(linked("business_requirements", r, "objective_ids") for r in active_br))
    br_refs = set().union(*(linked("system_requirements", r, "business_requirement_ids") for r in active_sr))
    kpi_refs = set().union(*(linked("kpis", k.id, "objective_ids") for k in draft.kpis))
    for group in ("objectives", "stakeholders", "business_requirements", "system_requirements", "user_stories", "kpis"):
        if not groups[group]:
            issue("empty_section", "warning", group, "No items supplied; confirm whether this section is applicable.")
    for i, obj in enumerate(draft.objectives):
        if obj.id not in objective_refs:
            issue("objective_without_requirement", "warning", f"objectives[{i}]", "No in-scope business requirement supports this objective.")
        if obj.id not in kpi_refs:
            issue("objective_without_kpi", "warning", f"objectives[{i}]", "No KPI measures this objective.")
    for i, req in enumerate(draft.business_requirements):
        if req.id in active_br and req.id not in br_refs:
            issue("business_requirement_without_system_requirement", "warning", f"business_requirements[{i}]", "No in-scope system requirement implements this need.")
    for i, req in enumerate(draft.system_requirements):
        if req.id in active_sr and req.id not in story_refs:
            issue("system_requirement_without_story", "warning", f"system_requirements[{i}]", "No user story covers this in-scope requirement; confirm applicability.")
        if req.id in active_sr and linked("system_requirements", req.id, "business_requirement_ids") - active_br:
            issue("scope_conflict", "warning", f"system_requirements[{i}]", "In-scope system requirement refers to a Won't business requirement.")
        if req.category == "non-functional" and req.id in active_sr and re.search(r"\b(to be (?:defined|confirmed|agreed)|not yet (?:defined|confirmed)|agreed.{0,40}threshold|threshold.{0,40}to be)\b", req.description, re.I):
            issue("nfr_measurement_pending", "warning", f"system_requirements[{i}]", "Possible unresolved measurement threshold; confirm testable criteria with stakeholders.")
    for i, story in enumerate(draft.user_stories):
        refs = linked("user_stories", story.id, "requirement_ids")
        if refs - active_sr:
            issue("scope_conflict", "warning", f"user_stories[{i}]", "Implementation story refers to a Won't requirement.")
        if not story.acceptance_criteria or any(not c.strip() for c in story.acceptance_criteria):
            issue("missing_acceptance_criteria", "error", f"user_stories[{i}].acceptance_criteria", "Provide at least one criterion and no blank criteria.")
    for i, kpi in enumerate(draft.kpis):
        for field in ("name", "formula", "unit", "data_source", "frequency"):
            if not getattr(kpi, field).strip():
                issue("incomplete_kpi", "warning", f"kpis[{i}].{field}", "KPI measurement definition is incomplete.")
    for i, risk in enumerate(draft.risks):
        if "Unknown" in (risk.impact, risk.likelihood):
            issue("risk_rating_pending", "warning", f"risks[{i}]", "Confirm impact and likelihood; unknown is preferable to invented ratings.")
    for i, opportunity in enumerate(draft.automation_opportunities):
        if not opportunity.human_oversight.strip():
            issue("missing_human_oversight", "warning", f"automation_opportunities[{i}].human_oversight", "Describe human oversight or explain why it is not needed.")
    priorities = Counter(r.priority for r in [*draft.business_requirements, *draft.system_requirements])
    for group in ("business_requirements", "system_requirements"):
        for i, req in enumerate(groups[group]):
            if not req.priority_rationale.strip():
                issue("missing_priority_rationale", "warning", f"{group}[{i}].priority_rationale", "Explain the proposed MoSCoW priority.")
    total_priorities = sum(priorities.values())
    if total_priorities >= 4 and priorities["Must"] / total_priorities >= 0.8:
        issue("must_priority_concentration", "warning", "requirements", "At least 80% of requirements are Must; review trade-offs. This is a product heuristic, not a MoSCoW rule.")

    # One row per uniquely identified system requirement, with resolved links only.
    matrix = []
    for req in draft.system_requirements:
        if counts[req.id] != 1:
            continue
        brs = linked("system_requirements", req.id, "business_requirement_ids")
        objectives = set().union(*(linked("business_requirements", br, "objective_ids") for br in brs))
        stories = [s for s in draft.user_stories if req.id in linked("user_stories", s.id, "requirement_ids")]
        matrix.append({"system_requirement_id": req.id, "category": req.category, "priority": req.priority,
                       "business_requirement_ids": sorted(brs), "objective_ids": sorted(objectives),
                       "user_story_ids": sorted(s.id for s in stories),
                       "acceptance_criteria_count": sum(len([c for c in s.acceptance_criteria if c.strip()]) for s in stories),
                       "kpi_ids": sorted(k.id for k in draft.kpis if objectives & linked("kpis", k.id, "objective_ids"))})
    errors = sum(i["severity"] == "error" for i in issues)
    warnings = len(issues) - errors
    return {"rules_version": QUALITY_RULES_VERSION,
            "status": "errors_found" if errors else "review_needed" if warnings else "checks_passed",
            "summary": {"errors": errors, "warnings": warnings},
            "metrics": {"identifier_count": sum(counts.values()), "unique_identifier_count": len(counts),
                        "references_total": total_refs, "references_valid": valid_refs,
                        "explicit_quotes_total": explicit_count, "explicit_quotes_verified": verified,
                        "objectives_total": len(draft.objectives), "objectives_with_kpi": len(set(indexes["objectives"]) & kpi_refs),
                        "in_scope_system_requirements_total": len(active_sr), "in_scope_system_requirements_with_story": len(active_sr & story_refs),
                        "priority_distribution": {p: priorities[p] for p in ("Must", "Should", "Could", "Won't")}},
            "issues": issues, "traceability": matrix}
