from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import TripRequestSerializer
from .services.geocoding import GeocodingError, geocode
from .services.hos_calculator import plan_hos_schedule, split_into_daily_logs, summarize
from .services.routing import RoutingError, get_route


@api_view(["GET"])
def health_check(request):
    return Response({"status": "ok"})


@api_view(["POST"])
def plan_trip(request):
    serializer = TripRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        current = geocode(data["current_location"])
        pickup = geocode(data["pickup_location"])
        dropoff = geocode(data["dropoff_location"])
    except GeocodingError as exc:
        return Response({"detail": str(exc)}, status=422)

    try:
        leg1 = get_route(current, pickup)
        leg2 = get_route(pickup, dropoff)
    except RoutingError as exc:
        return Response({"detail": str(exc)}, status=422)

    segments, stops = plan_hos_schedule(
        (current["lat"], current["lng"]),
        (pickup["lat"], pickup["lng"]),
        (dropoff["lat"], dropoff["lng"]),
        leg1["distance_miles"],
        leg1["duration_hours"],
        leg2["distance_miles"],
        leg2["duration_hours"],
        data["current_cycle_used"],
    )

    daily_logs = split_into_daily_logs(segments)
    summary = summarize(segments, leg1["distance_miles"], leg2["distance_miles"])

    response_data = {
        "locations": {"current": current, "pickup": pickup, "dropoff": dropoff},
        "route": {
            "geometry": leg1["geometry"] + leg2["geometry"][1:],
            "distance_miles": round(leg1["distance_miles"] + leg2["distance_miles"], 1),
            "duration_hours": round(leg1["duration_hours"] + leg2["duration_hours"], 2),
            "steps": leg1["steps"] + leg2["steps"],
            "legs": [
                {"label": "Current location to pickup", **leg1},
                {"label": "Pickup to drop-off", **leg2},
            ],
        },
        "stops": [
            {
                "type": s.stop_type,
                "label": s.label,
                "lat": s.lat,
                "lng": s.lng,
                "arrival": s.arrival.isoformat(),
                "departure": s.departure.isoformat(),
                "duration_hours": round(s.duration_hours, 2),
            }
            for s in stops
        ],
        "daily_logs": daily_logs,
        "summary": summary,
    }
    return Response(response_data)
