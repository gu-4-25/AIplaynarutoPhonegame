"""Offline state and intent validation. No network or device control."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    patch: str
    variant: str
    name: str
    cooldown_ms: int
    source: str


class Round:
    def __init__(self, patch):
        self.patch = patch
        self.started = {}

    def observe_start(self, side, skill, at_ms):
        """Call only on a confirmed cooldown start, using match time."""
        if (side not in ("self", "enemy") or skill.patch != self.patch
                or not skill.source or skill.cooldown_ms <= 0 or at_ms < 0):
            raise ValueError("Check side, version, evidence and timing")
        key = (side, skill)
        self.started[key] = max(self.started.get(key, 0), at_ms)

    def remaining(self, side, skill, now_ms):
        start = self.started.get((side, skill))
        if start is None or now_ms < start:
            return None
        return max(0, start + skill.cooldown_ms - now_ms)

    def preview(self, skill, match_ms, age_ms, revision, current_revision, ttl_ms=100):
        """Return a dry-run intent. Age uses wall-clock elapsed time since capture."""
        if not 0 <= age_ms < ttl_ms or revision != current_revision:
            return "hold"
        if self.remaining("self", skill, match_ms) != 0:
            return "hold"
        return "tap:" + skill.name


def cost(seconds, hz, inputs=1000, outputs=30, input_price=1, output_price=10):
    """CNY at per-million token rates, steady request frequency."""
    return seconds * hz * (inputs * input_price + outputs * output_price) / 1e6


if __name__ == "__main__":
    for hz in (0.2, 1, 5, 10):
        print(f"{hz:g} Hz   3 min: {cost(180,hz):.4f} CNY   1 h: {cost(3600,hz):.3f} CNY")
