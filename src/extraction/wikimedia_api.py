"""
Reusable MediaWiki API client.

Handles request pacing, pagination, connection failures,
server congestion, and rate limiting.
"""

import os
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests
from dotenv import load_dotenv


load_dotenv()

API_URL = "https://en.wikipedia.org/w/api.php"

MAX_RETRIES = 6
REQUEST_DELAY = 1.0


# Determine the retry delay while respecting Retry-After.
def retry_delay(response, attempt):
    default_delay = min(120, 2 ** (attempt + 1))

    retry_after = response.headers.get("Retry-After")

    if not retry_after:
        return default_delay

    try:
        return max(default_delay, float(retry_after))
    except ValueError:
        try:
            retry_time = parsedate_to_datetime(retry_after)
            seconds = (
                retry_time - datetime.now(timezone.utc)
            ).total_seconds()

            return max(default_delay, seconds)
        except (ValueError, TypeError):
            return default_delay


class WikimediaAPI:

    # Initialize a session with an identifiable User-Agent.
    def __init__(self):
        contact = os.getenv("WIKIMEDIA_CONTACT", "").strip()

        if not contact:
            raise ValueError(
                "Set the WIKIMEDIA_CONTACT environment variable."
            )

        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": (
                f"DigitalProductGrowthResearch/1.0 ({contact})"
            )
        })

        self.request_count = 0

    # Execute an API request with bounded retry handling.
    def get(self, params):
        request_params = {
            "action": "query",
            "format": "json",
            "maxlag": 5,
            **params,
        }

        for attempt in range(MAX_RETRIES):

            time.sleep(REQUEST_DELAY)

            self.request_count += 1

            try:
                response = self.session.get(
                    API_URL,
                    params=request_params,
                    timeout=(10, 60),
                )

            except (
                requests.ConnectionError,
                requests.Timeout,
            ):
                wait = min(120, 2 ** (attempt + 1))
                print(f"Connection issue. Retrying in {wait}s.")
                time.sleep(wait)
                continue

            if response.status_code in (
                429, 500, 502, 503, 504
            ):
                wait = retry_delay(response, attempt)

                print(
                    f"HTTP {response.status_code}. "
                    f"Retrying in {wait:.0f}s."
                )

                time.sleep(wait)
                continue

            response.raise_for_status()

            data = response.json()

            if "error" in data:
                error = data["error"]
                code = error.get("code")

                if code in ("maxlag", "ratelimited"):
                    wait = max(
                        5, retry_delay(response, attempt)
                    )

                    print(
                        f"API {code}. "
                        f"Retrying in {wait:.0f}s."
                    )

                    time.sleep(wait)
                    continue

                raise RuntimeError(f"MediaWiki error: {error}")

            return data

        raise RuntimeError(
            "MediaWiki request failed after maximum retries."
        )

    # Retrieve every result page using API continuation.
    def paginate(self, params, result_key):
        query_params = params.copy()

        while True:
            data = self.get(query_params)

            if "query" not in data:
                raise RuntimeError(
                    f"Missing query results: {data}"
                )

            if result_key not in data["query"]:
                raise RuntimeError(
                    f"Missing result key: {result_key}"
                )

            yield from data["query"][result_key]

            if "continue" not in data:
                break

            query_params.update(data["continue"])

    # Close the HTTP session after extraction.
    def close(self):
        self.session.close()