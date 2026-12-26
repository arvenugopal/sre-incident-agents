from __future__ import annotations

from dataclasses import dataclass, field


class BudgetExceededError(Exception):
    """Raised when an incident run exceeds its token or USD cap."""


@dataclass
class BudgetTracker:
    """Tracks per-run token and USD spend to prevent runaway agent loops."""

    max_tokens: int = 25000
    max_usd: float = 2.50
    tokens_used: int = 0
    cost_usd: float = 0.0

    def record(self, tokens: int, usd: float) -> None:
        if self.tokens_used + tokens > self.max_tokens:
            raise BudgetExceededError("Run token budget exceeded")
        if self.cost_usd + usd > self.max_usd:
            raise BudgetExceededError("Run USD budget exceeded")
        self.tokens_used += tokens
        self.cost_usd = round(self.cost_usd + usd, 6)


@dataclass
class KillSwitchRegistry:
    """Global and per-run emergency halt registry."""

    global_halted: bool = False
    halted_runs: set[str] = field(default_factory=set)

    def is_halted(self, run_id: str) -> bool:
        return self.global_halted or run_id in self.halted_runs

    def halt_run(self, run_id: str) -> None:
        self.halted_runs.add(run_id)
