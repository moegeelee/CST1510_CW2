"""Rule-based answers using only the classroom examples and the current summary."""

import re


def _data_answer(words, context):
    table, _, comparison = context.partition("\n")
    if words.intersection({"compare", "comparison", "change", "changed", "trend", "trends",
                           "growth", "higher", "internet", "population", "expectancy"}):
        if not comparison.startswith("World Bank,"):
            return "Open Compare and select “Ask about this comparison” to include the figures."
        return comparison

    count = re.search(r"(\d+) entries", table)
    if not count:
        return "No country summary is available."
    total = int(count.group(1))
    if total == 0:
        return "The table has 0 entries, so there is no percentage or average to calculate."

    regions = {"asia", "asian", "europe", "european", "america", "american", "oceania", "australia"}
    if regions.intersection(words):
        return "Open Dashboard and select the continent to see its count and averages."

    metrics = [name for name in ("cases", "deaths", "tests") if name in words]
    if metrics:
        if words.intersection({"africa", "african"}):
            return "Only the entry count is available for Africa. The metrics cover the full table."
        # Split at sentence boundaries, keeping decimal points in the values.
        figures = {}
        for sentence in table.split(". "):
            name, _, detail = sentence.partition(": ")
            figures[name] = detail
        results = []
        for name in metrics:
            detail = figures.get(name, "no reported values")
            results.append(f"{name.capitalize()}: {detail}.")
        return " ".join(results) + " These figures cover the full table. Snapshot date unknown."

    if words.intersection({"africa", "african"}):
        africa = re.search(r"Entries in Africa: (\d+)", table)
        if not africa:
            return "The number of entries in Africa is unknown."
        number = int(africa.group(1))
        return f"Africa accounts for {number} of {total} entries ({number / total:.2%})."
    if words.intersection({"summary", "summarise", "summarize", "statistics", "metrics",
                           "average", "mean", "minimum", "maximum"}):
        return table
    if words.intersection({"entries", "countries", "rows", "records", "count"}):
        return f"The full table has {total} entries. Snapshot date unknown."
    return ("Offline, try asking what percentage of entries are in Africa, "
            "the mean cases, or how two selected countries changed.")


def local_answer(domain, question, context):
    """Match keywords to supported questions without contacting a provider."""
    words = set(re.findall(r"[a-z]+", question.lower()))
    if domain == "Data Science":
        return _data_answer(words, context)
    if domain == "Cybersecurity":
        if "TRAINING-04" in context and words.intersection({
            "team", "report", "incident", "risk", "severity", "first", "containment",
            "prevent", "prevention", "cause", "causes", "opened", "steps", "escalate",
        }):
            return ("In TRAINING-04, first withdraw access and ask the unintended team "
                    "to avoid opening or forwarding the report. Notify the data owner. "
                    "Risk is Medium because the wrong team received it, but there is no "
                    "evidence anyone opened it. The cause is unknown. Check recipients "
                    "before sharing future reports.")
        return "Offline, ask about the fictional report, its risk or what the team should do first."
    if domain == "IT Operations":
        if "09:00 import" in context and words.intersection({
            "users", "import", "dashboard", "snapshot", "service", "status", "impact",
            "available", "failed", "check", "timeout", "cause", "recovery", "recover",
        }):
            return ("In this example the dashboard is online. Users can read the previous "
                    "snapshot, but it may be out of date. The 09:00 import timed out for "
                    "an unknown reason. Check the import log first. Confirm recovery with "
                    "a completed import and a newer timestamp on the dashboard.")
        return "Offline, ask about the fictional import, dashboard availability or recovery."
    return "Choose Data Science, Cybersecurity or IT Operations."
