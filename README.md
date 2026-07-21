# Truck Driver Trip Planner & ELD Log Generator

A full-stack app for property-carrying truck drivers: enter a trip (current
location, pickup, drop-off, and current 70-hr/8-day cycle hours used) and get
back a driving route with rest/fuel stops plus auto-filled daily ELD log
sheets, generated according to FMCSA Hours-of-Service rules.

**Live app:** https://truck-driver-eld-planner.vercel.app/
**Backend API:** https://truck-driver-eld-api-onrender-com.onrender.com/api/

> Note: the backend is hosted on Render's free tier, which sleeps after
> inactivity. The first request after idling can take 30-50 seconds to wake up.

## Stack

- **Backend:** Django + Django REST Framework, deployed on Render
- **Frontend:** React (Vite) + Tailwind CSS + Leaflet, deployed on Vercel
- **Routing:** [OSRM](http://project-osrm.org/) public demo server (free, no API key)
- **Geocoding:** [Nominatim](https://nominatim.org/) (OpenStreetMap, free, no API key)

No paid API keys are required to run this project.

## How it works

1. The frontend collects the 4 trip inputs and posts them to `POST /api/plan-trip/`.
2. The backend geocodes all three locations (Nominatim), then fetches driving
   routes for current→pickup and pickup→drop-off (OSRM).
3. `trips/services/hos_calculator.py` simulates the trip minute-by-minute
   against FMCSA Hours-of-Service rules for a property-carrying driver on the
   70-hrs/8-day cycle, inserting rest breaks, 10-hour resets, 34-hour restarts,
   and fuel stops as needed, then splits the result into calendar-day segments.
4. The frontend renders the route + stops on a Leaflet map and draws one
   SVG log-sheet grid (Off Duty / Sleeper Berth / Driving / On Duty rows) per
   day of the trip.

## Assumptions

- Property-carrying driver, 70-hrs/8-day cycle, no adverse driving conditions.
- 1 hour on-duty (not driving) at pickup and at drop-off.
- A fuel stop (assumed 30 minutes) at least every 1,000 miles, tracked across
  the whole trip (not reset per leg).
- The 70-hour cycle is tracked as a single running total seeded by the
  `current_cycle_used` input, not a full rolling 8-day recap (the form only
  collects a single "hours used" number, not day-by-day history).
- Average speed for a route leg is derived from that leg's own
  distance/duration and assumed constant along it.
- Rest breaks (30-min, 10-hr, 34-hr) are logged as Off Duty; Sleeper Berth is
  supported in the log grid but unused by the simulator (no split-sleeper
  scheduling).

## Local development

### Backend

```bash
cd backend
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash; use venv\Scripts\activate on cmd/PowerShell
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Runs on `http://127.0.0.1:8000`. Run the test suite (mainly the HOS
calculator's rule coverage) with:

```bash
python manage.py test trips
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Runs on `http://localhost:5173` and reads the backend URL from
`VITE_API_BASE_URL` (see `.env.development`, defaults to
`http://127.0.0.1:8000/api`).

## API

`POST /api/plan-trip/`

```json
{
  "current_location": "Los Angeles, CA",
  "pickup_location": "Phoenix, AZ",
  "dropoff_location": "Denver, CO",
  "current_cycle_used": 10
}
```

Returns geocoded locations, the combined route (geometry, distance,
turn-by-turn steps), the list of stops (pickup/drop-off/breaks/rests/fuel),
per-day ELD log data, and a trip summary.

## Deployment

- **Backend (Render):** Web Service, root directory `backend`, build command
  `pip install -r requirements.txt`, start command from the included
  `Procfile` (`gunicorn config.wsgi:application`). Env vars: `SECRET_KEY`,
  `DEBUG=False`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` (set to the deployed
  frontend origin).
- **Frontend (Vercel):** root directory `frontend`, framework preset Vite
  (auto-detected). Env var: `VITE_API_BASE_URL` pointing at the Render
  backend's `/api` path.
