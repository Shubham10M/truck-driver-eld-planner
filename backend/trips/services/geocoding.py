import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "TruckDriverLogApp/1.0 (assessment project)"
REQUEST_TIMEOUT_SECONDS = 10


class GeocodingError(Exception):
    pass


def geocode(address):
    params = {"q": address, "format": "json", "limit": 1}
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(
            NOMINATIM_URL, params=params, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise GeocodingError(f"Failed to reach the geocoding service: {exc}") from exc

    results = response.json()
    if not results:
        raise GeocodingError(f"Could not find a location for '{address}'")

    result = results[0]
    return {
        "lat": float(result["lat"]),
        "lng": float(result["lon"]),
        "display_name": result.get("display_name", address),
    }
