import { useState } from 'react'
import TripForm from './components/TripForm'
import RouteMap from './components/RouteMap'
import StopsList from './components/StopsList'
import ELDLogSheet from './components/ELDLogSheet'
import { planTrip, extractErrorMessage } from './api/tripApi'

function SummaryCard({ summary }) {
  const items = [
    { label: 'Distance', value: `${summary.total_distance_miles.toLocaleString()} mi` },
    { label: 'Driving time', value: `${summary.total_driving_hours} hrs` },
    { label: 'On-duty time', value: `${summary.total_on_duty_hours} hrs` },
    { label: 'Off-duty / rest time', value: `${summary.total_off_duty_hours} hrs` },
    { label: 'Trip length', value: `${summary.estimated_days} day${summary.estimated_days === 1 ? '' : 's'}` },
  ]

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-base font-semibold text-slate-900">Trip Summary</h2>
      <dl className="grid grid-cols-2 gap-4">
        {items.map((item) => (
          <div key={item.label}>
            <dt className="text-xs text-slate-500">{item.label}</dt>
            <dd className="text-lg font-semibold text-slate-900">{item.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

function App() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (formData) => {
    setLoading(true)
    setError(null)
    try {
      const data = await planTrip(formData)
      setResult(data)
    } catch (err) {
      setError(extractErrorMessage(err))
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-5">
          <span className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-blue-600 text-lg text-white">
            🚚
          </span>
          <div>
            <h1 className="text-xl font-semibold">Truck Driver Trip Planner</h1>
            <p className="text-sm text-slate-500">
              Plan a route and auto-generate FMCSA-compliant daily ELD log sheets.
            </p>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[380px_1fr]">
          <div className="space-y-6">
            <TripForm onSubmit={handleSubmit} loading={loading} />
            {result && <SummaryCard summary={result.summary} />}
          </div>

          <div className="space-y-6">
            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </div>
            )}

            {!result && !error && (
              <div className="flex h-full min-h-[300px] items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white text-sm text-slate-400">
                Enter trip details to see the route and daily log sheets.
              </div>
            )}

            {result && (
              <>
                <RouteMap route={result.route} stops={result.stops} locations={result.locations} />
                <StopsList stops={result.stops} />
              </>
            )}
          </div>
        </div>

        {result && (
          <div className="mt-8 space-y-6">
            <h2 className="text-lg font-semibold text-slate-900">Daily Log Sheets</h2>
            {result.daily_logs.map((dayLog, i) => (
              <ELDLogSheet key={dayLog.date} dayLog={dayLog} dayNumber={i + 1} />
            ))}
          </div>
        )}
      </main>

      <footer className="mt-12 border-t border-slate-200 py-6 text-center text-xs text-slate-400">
        Routing by OSRM &middot; Geocoding by Nominatim &middot; Map data &copy; OpenStreetMap contributors
      </footer>
    </div>
  )
}

export default App
