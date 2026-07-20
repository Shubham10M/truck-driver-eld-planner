const ROWS = [
  { key: 'off_duty', label: '1. Off Duty' },
  { key: 'sleeper_berth', label: '2. Sleeper Berth' },
  { key: 'driving', label: '3. Driving' },
  { key: 'on_duty', label: '4. On Duty (Not Driving)' },
]

const ROW_INDEX = Object.fromEntries(ROWS.map((r, i) => [r.key, i]))

const SVG_WIDTH = 900
const GRID_LEFT = 170
const GRID_RIGHT = 55
const GRID_WIDTH = SVG_WIDTH - GRID_LEFT - GRID_RIGHT
const HOUR_WIDTH = GRID_WIDTH / 24
const ROW_HEIGHT = 34
const GRID_TOP = 26
const GRID_HEIGHT = ROWS.length * ROW_HEIGHT
const SVG_HEIGHT = GRID_TOP + GRID_HEIGHT + 20

function x(hour) {
  return GRID_LEFT + hour * HOUR_WIDTH
}

function bandCenterY(rowIndex) {
  return GRID_TOP + rowIndex * ROW_HEIGHT + ROW_HEIGHT / 2
}

function hourLabel(h) {
  if (h === 0 || h === 24) return 'Mid'
  if (h === 12) return 'Noon'
  const h12 = h % 12
  return String(h12 === 0 ? 12 : h12)
}

function fillDayGaps(segments) {
  const sorted = [...segments].sort((a, b) => a.start_hour - b.start_hour)
  const filled = []
  let cursor = 0
  for (const seg of sorted) {
    if (seg.start_hour > cursor + 1e-6) {
      filled.push({ status: 'off_duty', start_hour: cursor, end_hour: seg.start_hour })
    }
    filled.push(seg)
    cursor = Math.max(cursor, seg.end_hour)
  }
  if (cursor < 24 - 1e-6) {
    filled.push({ status: 'off_duty', start_hour: cursor, end_hour: 24 })
  }
  return filled
}

function buildStepPath(filledSegments) {
  if (!filledSegments.length) return ''
  const first = filledSegments[0]
  let d = `M ${x(first.start_hour)} ${bandCenterY(ROW_INDEX[first.status])} `
  filledSegments.forEach((seg) => {
    const y = bandCenterY(ROW_INDEX[seg.status])
    d += `L ${x(seg.start_hour)} ${y} L ${x(seg.end_hour)} ${y} `
  })
  return d
}

function formatDate(dateStr) {
  return new Date(`${dateStr}T00:00:00`).toLocaleDateString(undefined, {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
}

export default function ELDLogSheet({ dayLog, dayNumber }) {
  const filled = fillDayGaps(dayLog.segments)
  const path = buildStepPath(filled)

  const totals = ROWS.reduce((acc, row) => {
    acc[row.key] = filled
      .filter((s) => s.status === row.key)
      .reduce((sum, s) => sum + (s.end_hour - s.start_hour), 0)
    return acc
  }, {})

  const hourTicks = Array.from({ length: 25 }, (_, i) => i)

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-900">
          Day {dayNumber} &mdash; {formatDate(dayLog.date)}
        </h3>
        <span className="text-xs text-slate-500">
          Driving {totals.driving.toFixed(1)}h &middot; On Duty {totals.on_duty.toFixed(1)}h &middot;
          {' '}Off Duty {(totals.off_duty + totals.sleeper_berth).toFixed(1)}h
        </span>
      </div>

      <p className="mb-2 text-xs text-slate-400 lg:hidden">Scroll sideways to see the full 24-hour grid &rarr;</p>

      <div className="overflow-x-auto">
        <svg
          viewBox={`0 0 ${SVG_WIDTH} ${SVG_HEIGHT}`}
          width="100%"
          role="img"
          aria-label={`Daily log grid for ${dayLog.date}`}
          className="min-w-[720px]"
        >
          {/* Hour tick labels */}
          {hourTicks.map((h) => (
            <text
              key={`label-${h}`}
              x={x(h)}
              y={GRID_TOP - 8}
              fontSize="9"
              textAnchor="middle"
              fill="#64748b"
            >
              {hourLabel(h)}
            </text>
          ))}

          {/* Vertical hour gridlines */}
          {hourTicks.map((h) => (
            <line
              key={`vline-${h}`}
              x1={x(h)}
              y1={GRID_TOP}
              x2={x(h)}
              y2={GRID_TOP + GRID_HEIGHT}
              stroke={h % 6 === 0 ? '#94a3b8' : '#e2e8f0'}
              strokeWidth={h % 6 === 0 ? 1.2 : 1}
            />
          ))}

          {/* Row bands + labels */}
          {ROWS.map((row, i) => (
            <g key={row.key}>
              <rect
                x={GRID_LEFT}
                y={GRID_TOP + i * ROW_HEIGHT}
                width={GRID_WIDTH}
                height={ROW_HEIGHT}
                fill={i % 2 === 0 ? '#f8fafc' : '#ffffff'}
              />
              <line
                x1={GRID_LEFT}
                y1={GRID_TOP + i * ROW_HEIGHT}
                x2={GRID_LEFT + GRID_WIDTH}
                y2={GRID_TOP + i * ROW_HEIGHT}
                stroke="#cbd5e1"
              />
              <text
                x={GRID_LEFT - 10}
                y={bandCenterY(i) + 3}
                fontSize="11"
                textAnchor="end"
                fill="#334155"
              >
                {row.label}
              </text>
              <text
                x={GRID_LEFT + GRID_WIDTH + 10}
                y={bandCenterY(i) + 3}
                fontSize="10"
                fill="#64748b"
              >
                {totals[row.key].toFixed(1)}h
              </text>
            </g>
          ))}

          {/* Outer + bottom border */}
          <rect
            x={GRID_LEFT}
            y={GRID_TOP}
            width={GRID_WIDTH}
            height={GRID_HEIGHT}
            fill="none"
            stroke="#94a3b8"
            strokeWidth="1.5"
          />

          {/* Status step line */}
          <path d={path} fill="none" stroke="#1d4ed8" strokeWidth="2.5" />
        </svg>
      </div>
    </div>
  )
}
