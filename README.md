# tool-call-stats

Per-tool call counts, success/error rates, and latency stats for agent tool calls.

## Install

```bash
pip install tool-call-stats
```

## Usage

```python
from tool_call_stats import ToolCallStats

stats = ToolCallStats()

# Record calls
stats.record("search", success=True, duration_ms=42.0)
stats.record("search", success=False, duration_ms=5.0)
stats.record("read_file", success=True, duration_ms=12.0)

# Per-tool stats
t = stats.for_tool("search")
print(t.calls)           # 2
print(t.successes)       # 1
print(t.errors)          # 1
print(t.success_rate)    # 0.5
print(t.avg_duration_ms) # 23.5
print(t.min_duration_ms) # 5.0
print(t.max_duration_ms) # 42.0

# Totals across all tools
print(stats.total_calls())          # 3
print(stats.overall_success_rate()) # 0.6667
print(stats.all_tools())            # ['read_file', 'search']
```

## Integration with tool-call-middleware

```python
import time
from tool_call_stats import ToolCallStats
from tool_call_middleware import ToolCallMiddleware

stats = ToolCallStats()
mw = ToolCallMiddleware()

@mw.before()
def start_timer(ctx):
    ctx.metadata["_start"] = time.monotonic()

@mw.after()
def record_success(ctx):
    elapsed = (time.monotonic() - ctx.metadata["_start"]) * 1000
    stats.record(ctx.tool_name, success=True, duration_ms=elapsed)

@mw.on_error()
def record_error(ctx):
    elapsed = (time.monotonic() - ctx.metadata.get("_start", time.monotonic())) * 1000
    stats.record(ctx.tool_name, success=False, duration_ms=elapsed)
```

## ToolStats fields

| Field | Type | Description |
|-------|------|-------------|
| `calls` | `int` | Total calls recorded |
| `successes` | `int` | Successful calls |
| `errors` | `int` | Failed calls |
| `success_rate` | `float` | `successes / calls` (0.0 if no calls) |
| `error_rate` | `float` | `errors / calls` (0.0 if no calls) |
| `total_duration_ms` | `float \| None` | Sum of durations provided |
| `avg_duration_ms` | `float \| None` | Average duration (only over calls with duration) |
| `min_duration_ms` | `float \| None` | Minimum duration |
| `max_duration_ms` | `float \| None` | Maximum duration |

## License

MIT
