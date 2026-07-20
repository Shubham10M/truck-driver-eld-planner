const STOP_STYLES = {
  pickup: { dot: 'bg-blue-500' },
  dropoff: { dot: 'bg-emerald-500' },
  rest: { dot: 'bg-purple-500' },
  break: { dot: 'bg-amber-500' },
  fuel: { dot: 'bg-orange-500' },
  restart: { dot: 'bg-red-500' },
}

function formatTime(iso) {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export default function StopsList({ stops }) {
  if (!stops?.length) return null

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-base font-semibold text-slate-900">Stops &amp; Rest Breaks</h2>
      <ol className="space-y-4">
        {stops.map((stop, i) => {
          const style = STOP_STYLES[stop.type] || { dot: 'bg-slate-400' }
          return (
            <li key={i} className="flex items-start gap-3">
              <span className={`mt-1.5 h-2.5 w-2.5 flex-shrink-0 rounded-full ${style.dot}`} />
              <div className="flex-1 text-sm">
                <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                  <span className="font-medium text-slate-900">{stop.label}</span>
                  <span className="text-xs text-slate-500">{stop.duration_hours} hr</span>
                </div>
                <p className="text-xs text-slate-500">
                  {formatTime(stop.arrival)} &rarr; {formatTime(stop.departure)}
                </p>
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
