import { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'

export function useApi(path) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const reload = useCallback(() => api(path).then(setData).catch((e) => setError(e.message)), [path])
  useEffect(() => { reload() }, [reload])
  return { data, error, reload }
}

export const fmt = (d) => (d ? new Date(d).toLocaleString() : '—')
