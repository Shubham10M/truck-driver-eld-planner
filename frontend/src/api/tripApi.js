import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api'

export async function planTrip({ currentLocation, pickupLocation, dropoffLocation, currentCycleUsed }) {
  const response = await axios.post(`${API_BASE_URL}/plan-trip/`, {
    current_location: currentLocation,
    pickup_location: pickupLocation,
    dropoff_location: dropoffLocation,
    current_cycle_used: currentCycleUsed,
  })
  return response.data
}

export function extractErrorMessage(error) {
  const data = error?.response?.data
  if (data) {
    if (typeof data.detail === 'string') return data.detail
    const messages = Object.entries(data).flatMap(([field, msgs]) =>
      Array.isArray(msgs) ? msgs.map((m) => `${field}: ${m}`) : [`${field}: ${msgs}`],
    )
    if (messages.length) return messages.join('; ')
  }
  return error?.message || 'Something went wrong. Please try again.'
}
