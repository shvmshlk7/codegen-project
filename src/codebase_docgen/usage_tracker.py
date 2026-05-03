from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class UsageReport:
    artifact_count: int
    character_count: int
    estimated_tokens: int
    estimated_cost_usd: float


def estimate_usage(artifacts: dict[str, str], rate_per_1k_tokens: float = 0.00015) -> UsageReport:
    character_count = sum(len(content) for content in artifacts.values())
    estimated_tokens = max(1, character_count // 4)
    estimated_cost_usd = round((estimated_tokens / 1000) * rate_per_1k_tokens, 6)
    return UsageReport(
        artifact_count=len(artifacts),
        character_count=character_count,
        estimated_tokens=estimated_tokens,
        estimated_cost_usd=estimated_cost_usd,
    )


def render_usage_report(report: UsageReport) -> str:
    return "\n".join(
        [
            "# Usage Report",
            "",
            f"- Artifacts: `{report.artifact_count}`",
            f"- Characters: `{report.character_count}`",
            f"- Estimated tokens: `{report.estimated_tokens}`",
            f"- Estimated cost (USD): `{report.estimated_cost_usd}`",
            "",
            "Token and cost numbers are heuristic estimates for planning incremental documentation runs.",
            "",
        ]
    )
