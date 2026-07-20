import requests

OSRM_BASE_URL = "https://router.project-osrm.org/route/v1/driving"
METERS_PER_MILE = 1609.344
REQUEST_TIMEOUT_SECONDS = 15


class RoutingError(Exception):
    pass


def get_route(start, end):
    """start/end: dict with 'lat' and 'lng' keys. Returns distance/duration/geometry/steps."""
    coords = f"{start['lng']},{start['lat']};{end['lng']},{end['lat']}"
    url = f"{OSRM_BASE_URL}/{coords}"
    params = {"overview": "full", "geometries": "geojson", "steps": "true"}

    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RoutingError(f"Failed to reach the routing service: {exc}") from exc

    data = response.json()
    if data.get("code") != "Ok" or not data.get("routes"):
        raise RoutingError("No drivable route could be found between these locations")

    route = data["routes"][0]
    geometry = [[lat, lng] for lng, lat in route["geometry"]["coordinates"]]

    steps = []
    for leg in route.get("legs", []):
        for step in leg.get("steps", []):
            instruction = _format_instruction(step)
            if instruction:
                steps.append(
                    {
                        "instruction": instruction,
                        "distance_miles": round(step["distance"] / METERS_PER_MILE, 2),
                    }
                )

    return {
        "distance_miles": route["distance"] / METERS_PER_MILE,
        "duration_hours": route["duration"] / 3600.0,
        "geometry": geometry,
        "steps": steps,
    }


def _format_instruction(step):
    maneuver = step.get("maneuver", {})
    m_type = maneuver.get("type", "")
    modifier = maneuver.get("modifier", "")
    name = step.get("name", "")

    if m_type == "depart":
        return f"Head out on {name}" if name else "Head out"
    if m_type == "arrive":
        return "Arrive at destination"

    parts = [m_type.replace("_", " ").capitalize()]
    if modifier:
        parts.append(modifier)
    text = " ".join(parts)
    if name:
        text += f" onto {name}"
    return text
