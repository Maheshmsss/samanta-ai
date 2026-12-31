"""Small in-process operational counters (no document content)."""
from threading import Lock
from typing import Dict


class Metrics:
    def __init__(self) -> None:
        self._lock = Lock()
        self._counters: Dict[str, int] = {}
        self._latency_totals_ms: Dict[str, int] = {}
        self._latency_counts: Dict[str, int] = {}

    def increment(self, key: str, amount: int = 1) -> None:
        with self._lock:
            self._counters[key] = self._counters.get(key, 0) + amount

    def observe_latency(self, key: str, ms: int) -> None:
        with self._lock:
            self._latency_totals_ms[key] = self._latency_totals_ms.get(key, 0) + int(ms)
            self._latency_counts[key] = self._latency_counts.get(key, 0) + 1

    def snapshot(self) -> Dict[str, object]:
        with self._lock:
            latencies = {
                key: {
                    "count": self._latency_counts[key],
                    "avg_ms": round(self._latency_totals_ms[key] / self._latency_counts[key], 1),
                }
                for key in self._latency_counts
            }
            return {"counters": dict(self._counters), "latency": latencies}

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._latency_totals_ms.clear()
            self._latency_counts.clear()


metrics = Metrics()
