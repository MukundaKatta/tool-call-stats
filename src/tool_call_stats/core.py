"""Per-tool call statistics for agent tool calls.

:class:`ToolCallStats` accumulates counts and optional latency data across
tool invocations.  Call :meth:`~ToolCallStats.record` after each tool call,
then inspect :meth:`~ToolCallStats.for_tool` or
:meth:`~ToolCallStats.summary` for aggregates.

Example::

    from tool_call_stats import ToolCallStats

    stats = ToolCallStats()

    stats.record("search", success=True, duration_ms=42.0)
    stats.record("search", success=False, duration_ms=5.0)
    stats.record("read", success=True)

    t = stats.for_tool("search")
    print(t.calls)          # 2
    print(t.success_rate)   # 0.5
    print(t.avg_duration_ms)  # 23.5

    print(stats.summary())
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolStats:
    """Aggregated statistics for a single tool.

    Attributes:
        tool_name:        Name of the tool.
        calls:            Total number of calls recorded.
        successes:        Number of successful calls.
        errors:           Number of failed calls.
        total_duration_ms: Sum of all recorded durations (ms), or ``None``
                          if no durations were provided.
    """

    tool_name: str
    calls: int = 0
    successes: int = 0
    errors: int = 0
    total_duration_ms: float | None = None
    _min_ms: float | None = field(default=None, repr=False)
    _max_ms: float | None = field(default=None, repr=False)
    _duration_count: int = field(default=0, repr=False)

    @property
    def success_rate(self) -> float:
        """Fraction of calls that succeeded (0.0–1.0).  Returns 0.0 if no calls."""
        if self.calls == 0:
            return 0.0
        return self.successes / self.calls

    @property
    def error_rate(self) -> float:
        """Fraction of calls that failed (0.0–1.0).  Returns 0.0 if no calls."""
        if self.calls == 0:
            return 0.0
        return self.errors / self.calls

    @property
    def avg_duration_ms(self) -> float | None:
        """Average duration in ms, or ``None`` if no durations were recorded."""
        if self._duration_count == 0 or self.total_duration_ms is None:
            return None
        return self.total_duration_ms / self._duration_count

    @property
    def min_duration_ms(self) -> float | None:
        """Minimum duration in ms across all calls, or ``None``."""
        return self._min_ms

    @property
    def max_duration_ms(self) -> float | None:
        """Maximum duration in ms across all calls, or ``None``."""
        return self._max_ms

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dict representation of this tool's stats."""
        return {
            "tool_name": self.tool_name,
            "calls": self.calls,
            "successes": self.successes,
            "errors": self.errors,
            "success_rate": self.success_rate,
            "error_rate": self.error_rate,
            "total_duration_ms": self.total_duration_ms,
            "avg_duration_ms": self.avg_duration_ms,
            "min_duration_ms": self.min_duration_ms,
            "max_duration_ms": self.max_duration_ms,
        }


class ToolCallStats:
    """Accumulate per-tool call statistics.

    All methods are safe to call from a single thread.  For multi-threaded
    use, wrap with an external lock.

    Example::

        stats = ToolCallStats()
        stats.record("search", success=True, duration_ms=30.0)
        stats.record("search", success=False)
        print(stats.for_tool("search").calls)  # 2
    """

    def __init__(self) -> None:
        self._tools: dict[str, ToolStats] = {}

    # ------------------------------------------------------------------
    # Recording
    # ------------------------------------------------------------------

    def record(
        self,
        tool_name: str,
        *,
        success: bool = True,
        duration_ms: float | None = None,
    ) -> None:
        """Record a single tool call outcome.

        Args:
            tool_name:   Name of the tool that was called.
            success:     Whether the call succeeded (default ``True``).
            duration_ms: Optional wall-clock duration in milliseconds.
        """
        if tool_name not in self._tools:
            self._tools[tool_name] = ToolStats(tool_name=tool_name)

        ts = self._tools[tool_name]
        ts.calls += 1
        if success:
            ts.successes += 1
        else:
            ts.errors += 1

        if duration_ms is not None:
            if ts.total_duration_ms is None:
                ts.total_duration_ms = 0.0
            ts.total_duration_ms += duration_ms
            ts._duration_count += 1
            if ts._min_ms is None or duration_ms < ts._min_ms:
                ts._min_ms = duration_ms
            if ts._max_ms is None or duration_ms > ts._max_ms:
                ts._max_ms = duration_ms

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def for_tool(self, tool_name: str) -> ToolStats:
        """Return the :class:`ToolStats` for *tool_name*.

        Returns a zeroed-out stats object if *tool_name* has never been
        recorded, so callers never have to guard against ``None``.
        """
        if tool_name not in self._tools:
            return ToolStats(tool_name=tool_name)
        return self._tools[tool_name]

    def all_tools(self) -> list[str]:
        """Return sorted list of all tool names that have been recorded."""
        return sorted(self._tools)

    def total_calls(self) -> int:
        """Total number of calls across all tools."""
        return sum(ts.calls for ts in self._tools.values())

    def total_successes(self) -> int:
        """Total successes across all tools."""
        return sum(ts.successes for ts in self._tools.values())

    def total_errors(self) -> int:
        """Total errors across all tools."""
        return sum(ts.errors for ts in self._tools.values())

    def overall_success_rate(self) -> float:
        """Success rate across all tools.  Returns 0.0 if no calls recorded."""
        total = self.total_calls()
        if total == 0:
            return 0.0
        return self.total_successes() / total

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Clear all accumulated statistics."""
        self._tools.clear()

    def reset_tool(self, tool_name: str) -> None:
        """Clear statistics for a specific tool (no-op if not recorded)."""
        self._tools.pop(tool_name, None)

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def summary(self) -> dict[str, Any]:
        """Return a dict with top-level totals and per-tool breakdowns."""
        return {
            "total_calls": self.total_calls(),
            "total_successes": self.total_successes(),
            "total_errors": self.total_errors(),
            "overall_success_rate": self.overall_success_rate(),
            "tools": {name: ts.to_dict() for name, ts in self._tools.items()},
        }

    def __repr__(self) -> str:
        n = len(self._tools)
        c = self.total_calls()
        return f"ToolCallStats(tools={n}, calls={c})"
