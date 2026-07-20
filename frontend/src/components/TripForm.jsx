import { useState } from 'react'

const initialState = {
  currentLocation: '',
  pickupLocation: '',
  dropoffLocation: '',
  currentCycleUsed: '',
}

function Field({ label, error, children }) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-700">{label}</label>
      <div className="mt-1">{children}</div>
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  )
}

const inputClasses =
  'w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500'

export default function TripForm({ onSubmit, loading }) {
  const [form, setForm] = useState(initialState)
  const [errors, setErrors] = useState({})

  const handleChange = (field) => (e) => {
    setForm((f) => ({ ...f, [field]: e.target.value }))
  }

  const validate = () => {
    const errs = {}
    if (!form.currentLocation.trim()) errs.currentLocation = 'Enter a starting location.'
    if (!form.pickupLocation.trim()) errs.pickupLocation = 'Enter a pickup location.'
    if (!form.dropoffLocation.trim()) errs.dropoffLocation = 'Enter a drop-off location.'

    const cycle = Number(form.currentCycleUsed)
    if (form.currentCycleUsed.trim() === '' || Number.isNaN(cycle) || cycle < 0 || cycle > 70) {
      errs.currentCycleUsed = 'Enter a number of hours between 0 and 70.'
    }

    setErrors(errs)
    return Object.keys(errs).length === 0
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!validate() || loading) return
    onSubmit({
      currentLocation: form.currentLocation.trim(),
      pickupLocation: form.pickupLocation.trim(),
      dropoffLocation: form.dropoffLocation.trim(),
      currentCycleUsed: Number(form.currentCycleUsed),
    })
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      <Field label="Current location" error={errors.currentLocation}>
        <input
          type="text"
          value={form.currentLocation}
          onChange={handleChange('currentLocation')}
          placeholder="e.g. Los Angeles, CA"
          className={inputClasses}
          disabled={loading}
        />
      </Field>

      <Field label="Pickup location" error={errors.pickupLocation}>
        <input
          type="text"
          value={form.pickupLocation}
          onChange={handleChange('pickupLocation')}
          placeholder="e.g. Phoenix, AZ"
          className={inputClasses}
          disabled={loading}
        />
      </Field>

      <Field label="Drop-off location" error={errors.dropoffLocation}>
        <input
          type="text"
          value={form.dropoffLocation}
          onChange={handleChange('dropoffLocation')}
          placeholder="e.g. Denver, CO"
          className={inputClasses}
          disabled={loading}
        />
      </Field>

      <Field label="Current cycle used (hrs)" error={errors.currentCycleUsed}>
        <input
          type="number"
          min="0"
          max="70"
          step="0.25"
          value={form.currentCycleUsed}
          onChange={handleChange('currentCycleUsed')}
          placeholder="0 - 70"
          className={inputClasses}
          disabled={loading}
        />
      </Field>

      <button
        type="submit"
        disabled={loading}
        className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-300"
      >
        {loading ? (
          <>
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
            Planning trip…
          </>
        ) : (
          'Plan trip'
        )}
      </button>
    </form>
  )
}
