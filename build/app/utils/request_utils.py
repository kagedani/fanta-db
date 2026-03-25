import logging

import requests
import urllib3

MAX_CONNECT_TIMEOUT = 30
MAX_RESPONSE_TIMEOUT = 30

logger = logging.getLogger(__name__)


def send_request(method: str, url: str, headers: dict, params, payload: str):
    urllib3.disable_warnings()
    response = None
    try:
        if method == "POST":
            response = requests.post(
                url, headers=headers, params=params, data=payload,
                verify=False, timeout=(MAX_CONNECT_TIMEOUT, MAX_RESPONSE_TIMEOUT),
            )
        elif method == "GET":
            response = requests.get(
                url, headers=headers, params=params, data=payload,
                verify=False, timeout=(MAX_CONNECT_TIMEOUT, MAX_RESPONSE_TIMEOUT),
            )
        else:
            raise ValueError(f"HTTP method '{method}' not supported.")
    except requests.exceptions.HTTPError as errh:
        logger.error(f"HTTPError {response.status_code if response else 'N/A'}", extra={"additional_detail": errh})
        raise
    except requests.exceptions.ConnectionError as errc:
        logger.error(f"ConnectionError connecting to {url} (timeout={MAX_CONNECT_TIMEOUT}s)", extra={"additional_detail": errc})
        raise
    except requests.exceptions.RequestException as err:
        logger.error(f"RequestException: {err}")
        raise

    if response.status_code not in (200, 201):
        logger.error(f"Failed request [{response.status_code}]: {response.reason}")
        raise RuntimeError(f"Failed request with status {response.status_code}: {response.reason}.")
    return response


def build_download_endpoint(base_url: str, download_path: str, season_code: str) -> str:
    return f"{base_url}{download_path}".replace("{SEASON}", season_code)
