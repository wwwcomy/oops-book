import { Button as AdminButton, Form, Input } from 'antd'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { AuthForm } from './AuthForm'
import { authRequest, readAccount } from './auth-api'
import type { Account } from './auth-api'
import { HealthStatus } from './HealthStatus'

type SessionState =
  | { status: 'checking' }
  | { status: 'signed-out' }
  | { status: 'signed-in'; account: Account }
  | { status: 'error' }

function Practice({ onLogout }: { onLogout: () => void }) {
  const { t } = useTranslation()

  return (
    <main>
      <h1>{t('practice')}</h1>
      <p>{t('practicePlaceholder')}</p>
      <HealthStatus />
      <Button asChild>
        <Link to="/admin">{t('management')}</Link>
      </Button>
      <Button onClick={onLogout}>{t('logout')}</Button>
    </main>
  )
}

function Admin({ onLogout }: { onLogout: () => void }) {
  const { t } = useTranslation()

  return (
    <main>
      <h1>{t('management')}</h1>
      <p>{t('managementPlaceholder')}</p>
      <HealthStatus />
      <Form layout="vertical">
        <Form.Item label={t('exampleField')}>
          <Input disabled placeholder={t('unavailable')} />
        </Form.Item>
        <AdminButton type="primary" disabled>{t('unavailable')}</AdminButton>
      </Form>
      <Link to="/practice">{t('practice')}</Link>
      <AdminButton onClick={onLogout}>{t('logout')}</AdminButton>
    </main>
  )
}

export default function App() {
  const { t } = useTranslation()
  const location = useLocation()
  const navigate = useNavigate()
  const [session, setSession] = useState<SessionState>({ status: 'checking' })
  const [retry, setRetry] = useState(0)
  const [logoutError, setLogoutError] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    async function checkSession() {
      setSession({ status: 'checking' })
      try {
        const response = await authRequest('session', {}, controller.signal)
        if (response.status === 401) {
          const body: unknown = await response.json()
          if (typeof body !== 'object' || body === null || !('detail' in body) || body.detail !== 'Not authenticated') {
            throw new Error('Unexpected unauthenticated response')
          }
          if (!controller.signal.aborted) setSession({ status: 'signed-out' })
          return
        }
        if (!response.ok) throw new Error('Session request failed')
        const account = await readAccount(response)
        if (!controller.signal.aborted) setSession({ status: 'signed-in', account })
      } catch {
        if (!controller.signal.aborted) setSession({ status: 'error' })
      }
    }
    void checkSession()
    return () => controller.abort()
  }, [location.pathname, retry])

  async function logout() {
    setLogoutError(false)
    try {
      const response = await authRequest('logout', {})
      if (!response.ok) throw new Error('Logout failed')
      const body: unknown = await response.json()
      if (typeof body !== 'object' || body === null || !('status' in body) || body.status !== 'signed_out') {
        throw new Error('Invalid logout response')
      }
      setSession({ status: 'signed-out' })
      navigate('/login', { replace: true })
    } catch {
      setLogoutError(true)
    }
  }

  function signedIn(account: Account) {
    setSession({ status: 'signed-in', account })
    navigate('/practice', { replace: true })
  }

  if (session.status === 'checking') {
    return <main><p role="status">{t('checkingSession')}</p></main>
  }
  if (session.status === 'error') {
    return (
      <main>
        <p role="alert">{t('sessionError')}</p>
        <Button onClick={() => setRetry((value) => value + 1)}>{t('retry')}</Button>
      </main>
    )
  }
  if (session.status === 'signed-out') {
    return (
      <Routes>
        <Route path="/login" element={<AuthForm key="login" mode="login" onSuccess={signedIn} />} />
        <Route path="/register" element={<AuthForm key="register" mode="register" onSuccess={signedIn} />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    )
  }
  return (
    <>
      {logoutError && <p role="alert">{t('logoutError')}</p>}
      <Routes>
        <Route path="/" element={<Navigate to="/practice" replace />} />
        <Route path="/practice" element={<Practice onLogout={() => void logout()} />} />
        <Route path="/admin" element={<Admin onLogout={() => void logout()} />} />
        <Route path="*" element={<Navigate to="/practice" replace />} />
      </Routes>
    </>
  )
}
