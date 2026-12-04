"""Grounding check: compare what the AI said with the real page text, and list what is missing.
Plain Python, no AI. This is our guard against 'convincing but invented' facts."""
from .schemas import Analysis


def check(a: Analysis, source_text: str, source_urls: list[str]) -> Analysis:
    """Remove facts the AI could not have read in the pages we fetched. Records a warning for each removal."""
    warnings = list(a.warnings)
    text = source_text.lower().replace(",", "")

    for field, label in (("employee_count", "Employee count"), ("open_jobs", "Open roles")):
        value = getattr(a, field)
        if value is not None and str(value) not in text:
            warnings.append(f"{label} ({value}) removed: that number does not appear in the fetched pages.")
            setattr(a, field, None)

    for p in a.recommended_personas:
        if p.name and p.name.lower() not in text:
            warnings.append(f"Contact name '{p.name}' removed: not found in the fetched pages.")
            p.name = None

    for e in a.recent_events:
        if e.source_url and e.source_url not in source_urls:
            warnings.append(f"Source link for event '{e.text[:40]}' removed: it is not a page we fetched.")
            e.source_url = None

    a.warnings = warnings
    a.missing_info = find_missing(a)
    return a


def find_missing(a: Analysis) -> list[str]:
    """Plain list of what we could NOT find, so the user knows what to verify."""
    gaps = []
    if a.employee_count is None: gaps.append("Employee count not found")
    if a.open_jobs is None: gaps.append("Number of open roles not found")
    if not a.products: gaps.append("No products identified")
    if not a.recent_events: gaps.append("No recent company events found")
    if not any(p.name for p in a.recommended_personas): gaps.append("No named contact found (roles only)")
    if not a.location: gaps.append("Location not found")
    return gaps
