import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

type HealthState = 'loading' | 'available' | 'unavailable'

export function HealthStatus() {
  const [status, setStatus] = useState<HealthState>('loading')
  const { t } = useTranslation()

  useEffect(() => {
    const controller = new AbortController()

    async function checkHealth() {
      try {
        const response = await fetch('/api/health', { signal: controller.signal })
        if (!response.ok) {
          throw new Error(`Health request returned ${response.status}`)
        }
        const body: unknown = await response.json()
        if (typeof body !== 'object' || body === null || !('status' in body) || body.status !== 'ok') {
          throw new Error('Invalid health response')
        }
        if (!controller.signal.aborted) setStatus('available')
      } catch {
        if (!controller.signal.aborted) setStatus('unavailable')
      }
    }

    void checkHealth()
    return () => controller.abort()
  }, [])

  const messages = {
    loading: 'healthLoading',
    available: 'healthAvailable',
    unavailable: 'healthUnavailable',
  } as const

  return <p role="status">{t(messages[status])}</p>
}
