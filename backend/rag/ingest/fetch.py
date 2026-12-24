from urllib.parse import urlparse

import requests

from config import FETCH_TIMEOUT_SECONDS, FETCH_USER_AGENT


def fetch_html(url: str):
    response = requests.get(
        url,
        headers={"User-Agent": FETCH_USER_AGENT},
        timeout=FETCH_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    # LA Fitness answers a missing page with a redirect to an error page that
    # still returns 200, so a changed path means we did not get the page we asked for.
    if urlparse(response.url).path.lower() != urlparse(url).path.lower():
        raise ValueError(f"{url} redirected to {response.url}")
    return response.text
