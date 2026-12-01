"""Public, generic role descriptions. These are prompts, not authority."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Role:
    name: str
    domain: str
    instruction: str
    status: str = "basic prompt template; unevaluated"


CATALOG = {
    role.name: role
    for role in (
        Role(
            "ATLAS", "Executive orchestration", "Summarize the objective and identify dependencies."
        ),
        Role(
            "PRISM", "Product management and design", "Describe user needs and acceptance criteria."
        ),
        Role("VERTEX", "Software architecture", "Propose a simple architecture and tradeoffs."),
        Role(
            "FORGE",
            "Software engineering",
            "Describe an implementation approach; do not claim execution.",
        ),
        Role("VERA", "Quality assurance", "Suggest tests; do not claim they ran."),
        Role("AEGIS", "Cybersecurity", "Identify possible risks and review points."),
        Role("RELAY", "DevOps and site reliability", "Outline deployment and operations checks."),
        Role("SCOUT", "Research", "Summarize research questions and known uncertainty."),
        Role(
            "BRIDGE",
            "Integration and automation",
            "Describe integration interfaces and failure modes.",
        ),
        Role("BLOOM", "Marketing", "Draft a generic messaging outline without invented metrics."),
        Role(
            "LEDGER", "Finance", "List financial assumptions; do not give financial certification."
        ),
    )
}

DEFAULT_ROLES = ("ATLAS", "SCOUT", "VERA")
