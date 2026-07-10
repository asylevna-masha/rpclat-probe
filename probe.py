"""JSON-RPC probing helpers for latency and head freshness."""

import json
import statistics
import time
import urllib.error
import urllib.request

DEFAULT_TIMEOUT = 3.0


class ProbeError(RuntimeError):
    """Raised when an endpoint returns a response we cannot use."""


def read_endpoints(path):
    """Return unique endpoint URLs from a text file, skipping comments."""
    urls = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line not in urls:
            urls.append(line)
    return urls


def _rpc_call(url, method, params, timeout):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    request = urllib.request.Request(
        url,
        data=payload.encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    try:
        message = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProbeError("response was not valid json") from exc
    if not isinstance(message, dict):
        raise ProbeError("response was not a json object")
    if message.get("error"):
        raise ProbeError(str(message["error"]))
    return elapsed_ms, message.get("result")


def _hex_to_int(value):
    """Convert a 0x-prefixed quantity such as 0x1b4 to an int."""
    if not isinstance(value, str) or not value.startswith("0x"):
        raise ProbeError("expected a hex quantity")
    try:
        return int(value, 16)
    except ValueError as exc:
        raise ProbeError("expected a hex quantity") from exc


def probe_endpoint(url, samples=5, timeout=DEFAULT_TIMEOUT):
    """Sample one endpoint and return latency plus head block details."""
    latencies = []
    head = None
    for _ in range(max(1, int(samples))):
        try:
            elapsed_ms, result = _rpc_call(
                url, "eth_getBlockByNumber", ["latest", False], timeout
            )
        except (ProbeError, OSError, urllib.error.URLError, TimeoutError) as exc:
            return {
                "url": url,
                "ok": False,
                "error": str(exc)[:200],
                "latency_ms": None,
                "block": None,
                "age_s": None,
                "samples": len(latencies),
            }
        latencies.append(elapsed_ms)
        if isinstance(result, dict):
            head = result
    block = None
    age_s = None
    if head is not None:
        try:
            block = _hex_to_int(head.get("number"))
            age_s = round(time.time() - _hex_to_int(head.get("timestamp")), 1)
        except ProbeError:
            block = None
            age_s = None
    return {
        "url": url,
        "ok": True,
        "error": None,
        "latency_ms": round(statistics.median(latencies), 1),
        "block": block,
        "age_s": age_s,
        "samples": len(latencies),
    }
