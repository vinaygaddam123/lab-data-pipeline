"""Extract: call the REST API with authentication, pagination, retries and incremental loads."""
import time

import httpx


def fetch_experiments(base_url: str, token: str, modified_since: str | None = None,
                      client: httpx.Client | None = None, max_retries: int = 4) -> list[dict]:
    client = client or httpx.Client(base_url=base_url, timeout=30)
    headers = {"Authorization": f"Bearer {token}"}
    params, results = {"page_size": 20}, []
    if modified_since:
        params["modified_since"] = modified_since
    while True:
        for attempt in range(max_retries):
            try:
                r = client.get("/api/v2/experiments", headers=headers, params=params)
                if r.status_code in (429, 500, 502, 503):           # rate limit or server error: retry
                    raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                r.raise_for_status()
                break
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                if attempt == max_retries - 1 or (isinstance(exc, httpx.HTTPStatusError)
                                                  and exc.response.status_code not in (429, 500, 502, 503)):
                    raise
                time.sleep(2 ** attempt)                              # exponential backoff: 1 s, 2 s, 4 s
        body = r.json()
        results.extend(body["experiments"])
        if not body.get("nextToken"):
            return results
        params["next_token"] = body["nextToken"]
