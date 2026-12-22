"""Retry helper for transient network failures when fetching from capitol.texas.gov. Stdlib only."""
import sys, time, socket, http.client, urllib.error, urllib.request

# Attempts and the waits (seconds) before each retry. Reports/RSS: 5 attempts, waits 15+30+60+120 = 225 s max per URL.
REPORT_TRIES = 5
REPORT_DELAYS = (15, 30, 60, 120)
# Once one URL has used up all its attempts on transient errors, later URLs in the same run get this many
# attempts, so a long outage does not multiply the waiting time by the number of feeds.
LATER_TRIES = 2
# Total seconds this process may spend sleeping between retries.
RETRY_BUDGET = 600
RETRY_STATUS = {408, 425, 429, 500, 502, 503, 504}

_state = {"slept": 0.0, "exhausted": False}

def transient(e):
    """True for connection refused/reset, timeouts, dropped connections, DNS hiccups and 5xx/429 responses."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code in RETRY_STATUS or e.code >= 500
    if isinstance(e, urllib.error.URLError):
        r = e.reason
        if isinstance(r, BaseException): return transient(r) or isinstance(r, OSError)
        return True
    return isinstance(e, (OSError, socket.timeout, TimeoutError, ConnectionError, http.client.HTTPException))

def fetch(u, headers, timeout, tries=REPORT_TRIES, delays=REPORT_DELAYS, retry_all=False, label=None):
    """GET u and return the response body bytes. Retries transient failures with backoff, then raises the last error."""
    if _state["exhausted"]: tries = min(tries, LATER_TRIES)
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=headers), timeout=timeout) as r:
                body = r.read()
            _state["exhausted"] = False
            return body
        except Exception as e:
            err = e
            if i == tries - 1 or not (retry_all or transient(e)): break
            delay = delays[min(i, len(delays) - 1)]
            if _state["slept"] + delay > RETRY_BUDGET:
                print(f"RETRY budget of {RETRY_BUDGET}s used up; giving up on {label or u}", file=sys.stderr, flush=True); break
            print(f"RETRY {i+1}/{tries-1} {label or u}: {e}; waiting {delay}s", file=sys.stderr, flush=True)
            time.sleep(delay); _state["slept"] += delay
    if transient(err): _state["exhausted"] = True
    raise err
