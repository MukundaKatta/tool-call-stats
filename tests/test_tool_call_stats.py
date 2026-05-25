"""Tests for tool_call_stats."""

from __future__ import annotations

from tool_call_stats import ToolCallStats, ToolStats

# ---------------------------------------------------------------------------
# ToolStats — direct construction
# ---------------------------------------------------------------------------


def test_tool_stats_defaults():
    ts = ToolStats(tool_name="t")
    assert ts.calls == 0
    assert ts.successes == 0
    assert ts.errors == 0
    assert ts.total_duration_ms is None
    assert ts.success_rate == 0.0
    assert ts.error_rate == 0.0
    assert ts.avg_duration_ms is None
    assert ts.min_duration_ms is None
    assert ts.max_duration_ms is None


def test_tool_stats_success_rate_zero_calls():
    ts = ToolStats(tool_name="t")
    assert ts.success_rate == 0.0
    assert ts.error_rate == 0.0


def test_tool_stats_to_dict_keys():
    ts = ToolStats(tool_name="t")
    d = ts.to_dict()
    assert set(d) >= {
        "tool_name",
        "calls",
        "successes",
        "errors",
        "success_rate",
        "error_rate",
        "total_duration_ms",
        "avg_duration_ms",
        "min_duration_ms",
        "max_duration_ms",
    }


# ---------------------------------------------------------------------------
# ToolCallStats — empty state
# ---------------------------------------------------------------------------


def test_empty_stats():
    s = ToolCallStats()
    assert s.total_calls() == 0
    assert s.total_successes() == 0
    assert s.total_errors() == 0
    assert s.overall_success_rate() == 0.0
    assert s.all_tools() == []


def test_repr_empty():
    s = ToolCallStats()
    r = repr(s)
    assert "tools=0" in r
    assert "calls=0" in r


# ---------------------------------------------------------------------------
# record — basic
# ---------------------------------------------------------------------------


def test_record_success():
    s = ToolCallStats()
    s.record("search", success=True)
    ts = s.for_tool("search")
    assert ts.calls == 1
    assert ts.successes == 1
    assert ts.errors == 0


def test_record_error():
    s = ToolCallStats()
    s.record("search", success=False)
    ts = s.for_tool("search")
    assert ts.calls == 1
    assert ts.successes == 0
    assert ts.errors == 1


def test_record_default_success():
    s = ToolCallStats()
    s.record("t")
    assert s.for_tool("t").successes == 1


def test_record_multiple_tools():
    s = ToolCallStats()
    s.record("a", success=True)
    s.record("b", success=False)
    assert s.for_tool("a").calls == 1
    assert s.for_tool("b").calls == 1
    assert s.total_calls() == 2


def test_record_accumulates():
    s = ToolCallStats()
    for _ in range(3):
        s.record("t", success=True)
    s.record("t", success=False)
    ts = s.for_tool("t")
    assert ts.calls == 4
    assert ts.successes == 3
    assert ts.errors == 1


# ---------------------------------------------------------------------------
# success/error rates
# ---------------------------------------------------------------------------


def test_success_rate():
    s = ToolCallStats()
    s.record("t", success=True)
    s.record("t", success=False)
    assert s.for_tool("t").success_rate == 0.5


def test_error_rate():
    s = ToolCallStats()
    s.record("t", success=True)
    s.record("t", success=False)
    assert s.for_tool("t").error_rate == 0.5


def test_all_success():
    s = ToolCallStats()
    s.record("t", success=True)
    s.record("t", success=True)
    assert s.for_tool("t").success_rate == 1.0
    assert s.for_tool("t").error_rate == 0.0


def test_all_errors():
    s = ToolCallStats()
    s.record("t", success=False)
    s.record("t", success=False)
    assert s.for_tool("t").success_rate == 0.0
    assert s.for_tool("t").error_rate == 1.0


# ---------------------------------------------------------------------------
# duration / latency
# ---------------------------------------------------------------------------


def test_record_with_duration():
    s = ToolCallStats()
    s.record("t", success=True, duration_ms=100.0)
    ts = s.for_tool("t")
    assert ts.total_duration_ms == 100.0
    assert ts.avg_duration_ms == 100.0
    assert ts.min_duration_ms == 100.0
    assert ts.max_duration_ms == 100.0


def test_avg_duration_multiple():
    s = ToolCallStats()
    s.record("t", success=True, duration_ms=10.0)
    s.record("t", success=True, duration_ms=30.0)
    assert s.for_tool("t").avg_duration_ms == 20.0


def test_min_max_duration():
    s = ToolCallStats()
    s.record("t", success=True, duration_ms=50.0)
    s.record("t", success=True, duration_ms=10.0)
    s.record("t", success=True, duration_ms=30.0)
    ts = s.for_tool("t")
    assert ts.min_duration_ms == 10.0
    assert ts.max_duration_ms == 50.0


def test_duration_none_when_not_provided():
    s = ToolCallStats()
    s.record("t", success=True)
    ts = s.for_tool("t")
    assert ts.total_duration_ms is None
    assert ts.avg_duration_ms is None
    assert ts.min_duration_ms is None
    assert ts.max_duration_ms is None


def test_mixed_duration_records():
    # Some calls provide duration, some don't — avg is over duration-only calls
    s = ToolCallStats()
    s.record("t", success=True, duration_ms=20.0)
    s.record("t", success=True)  # no duration
    s.record("t", success=True, duration_ms=40.0)
    ts = s.for_tool("t")
    assert ts.total_duration_ms == 60.0
    assert ts.avg_duration_ms == 30.0  # 60 / 2


# ---------------------------------------------------------------------------
# for_tool — unknown tool
# ---------------------------------------------------------------------------


def test_for_tool_unknown_returns_zeroed():
    s = ToolCallStats()
    ts = s.for_tool("nope")
    assert ts.calls == 0
    assert ts.tool_name == "nope"


# ---------------------------------------------------------------------------
# all_tools / totals
# ---------------------------------------------------------------------------


def test_all_tools_sorted():
    s = ToolCallStats()
    s.record("z", success=True)
    s.record("a", success=True)
    s.record("m", success=True)
    assert s.all_tools() == ["a", "m", "z"]


def test_total_calls():
    s = ToolCallStats()
    s.record("a", success=True)
    s.record("a", success=True)
    s.record("b", success=False)
    assert s.total_calls() == 3


def test_total_successes():
    s = ToolCallStats()
    s.record("a", success=True)
    s.record("b", success=False)
    assert s.total_successes() == 1


def test_total_errors():
    s = ToolCallStats()
    s.record("a", success=False)
    s.record("a", success=False)
    assert s.total_errors() == 2


def test_overall_success_rate():
    s = ToolCallStats()
    s.record("a", success=True)
    s.record("b", success=True)
    s.record("c", success=False)
    assert abs(s.overall_success_rate() - 2 / 3) < 1e-9


def test_overall_success_rate_empty():
    s = ToolCallStats()
    assert s.overall_success_rate() == 0.0


# ---------------------------------------------------------------------------
# reset
# ---------------------------------------------------------------------------


def test_reset_clears_all():
    s = ToolCallStats()
    s.record("t", success=True)
    s.reset()
    assert s.total_calls() == 0
    assert s.all_tools() == []


def test_reset_tool():
    s = ToolCallStats()
    s.record("a", success=True)
    s.record("b", success=True)
    s.reset_tool("a")
    assert "a" not in s.all_tools()
    assert "b" in s.all_tools()


def test_reset_tool_unknown_noop():
    s = ToolCallStats()
    s.reset_tool("never_recorded")  # should not raise


# ---------------------------------------------------------------------------
# summary
# ---------------------------------------------------------------------------


def test_summary_structure():
    s = ToolCallStats()
    s.record("search", success=True, duration_ms=10.0)
    s.record("search", success=False)
    d = s.summary()
    assert d["total_calls"] == 2
    assert d["total_successes"] == 1
    assert d["total_errors"] == 1
    assert "tools" in d
    assert "search" in d["tools"]


def test_summary_empty():
    s = ToolCallStats()
    d = s.summary()
    assert d["total_calls"] == 0
    assert d["tools"] == {}


def test_summary_per_tool_dict():
    s = ToolCallStats()
    s.record("t", success=True, duration_ms=5.0)
    tool_d = s.summary()["tools"]["t"]
    assert tool_d["calls"] == 1
    assert tool_d["avg_duration_ms"] == 5.0


# ---------------------------------------------------------------------------
# repr
# ---------------------------------------------------------------------------


def test_repr_with_data():
    s = ToolCallStats()
    s.record("a", success=True)
    s.record("b", success=True)
    r = repr(s)
    assert "tools=2" in r
    assert "calls=2" in r


# ---------------------------------------------------------------------------
# to_dict completeness
# ---------------------------------------------------------------------------


def test_to_dict_values():
    s = ToolCallStats()
    s.record("t", success=True, duration_ms=20.0)
    s.record("t", success=False, duration_ms=80.0)
    ts = s.for_tool("t")
    d = ts.to_dict()
    assert d["calls"] == 2
    assert d["successes"] == 1
    assert d["errors"] == 1
    assert d["success_rate"] == 0.5
    assert d["error_rate"] == 0.5
    assert d["total_duration_ms"] == 100.0
    assert d["avg_duration_ms"] == 50.0
    assert d["min_duration_ms"] == 20.0
    assert d["max_duration_ms"] == 80.0
