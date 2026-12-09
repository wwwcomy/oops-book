import { Button as AdminButton } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { AuthForm } from './AuthForm'
import { authRequest, readSession } from './auth-api'
import type { Account } from './auth-api'
import { CatalogBrowser } from './CatalogBrowser'
import { HealthStatus } from './HealthStatus'

type SessionState =
  | { status: 'checking' }
  | { status: 'signed-out' }
  | { status: 'signed-in'; account: Account }
  | { status: 'error' }

type AreaProps = {
  onLogout: () => void
  onSignedOut: () => void
  onSessionError: () => void
}

function Practice({ onLogout, onSignedOut, onSessionError, isAdministrator }: AreaProps & { isAdministrator: boolean }) {
  const { t } = useTranslation()

  return (
    <main>
      <h1>{t('practice')}</h1>
      <CatalogBrowser area="practice" onSignedOut={onSignedOut} onSessionError={onSessionError} />
      <HealthStatus />
      {isAdministrator && (
        <Button asChild>
          <Link to="/admin">{t('management')}</Link>
        </Button>
      )}
      <Button onClick={onLogout}>{t('logout')}</Button>
    </main>
  )
}

function Admin({ onLogout, onSignedOut, onSessionError }: AreaProps) {
  const { t } = useTranslation()

  return (
    <main>
      <h1>{t('management')}</h1>
      <CatalogBrowser area="admin" onSignedOut={onSignedOut} onSessionError={onSessionError} />
      <HealthStatus />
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
  const [checkedPath, setCheckedPath] = useState<string | null>(null)
  const [retry, setRetry] = useState(0)
  const [logoutError, setLogoutError] = useState(false)
  const onSignedOut = useCallback(() => setSession({ status: 'signed-out' }), [])
  const onSessionError = useCallback(() => setSession({ status: 'error' }), [])

  useEffect(() => {
    const controller = new AbortController()
    async function checkSession() {
      setSession({ status: 'checking' })
      try {
        const response = await authRequest('session', {}, controller.signal)
        const account = await readSession(response)
        if (!controller.signal.aborted) {
          setSession(account === null ? { status: 'signed-out' } : { status: 'signed-in', account })
          setCheckedPath(location.pathname)
        }
      } catch {
        if (!controller.signal.aborted) {
          setSession({ status: 'error' })
          setCheckedPath(location.pathname)
        }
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

  if (session.status === 'checking' || checkedPath !== location.pathname) {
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
        <Route path="/practice" element={<Practice onLogout={() => void logout()} onSignedOut={onSignedOut} onSessionError={onSessionError} isAdministrator={session.account.role === 'administrator'} />} />
        <Route path="/admin" element={session.account.role === 'administrator'
          ? <Admin onLogout={() => void logout()} onSignedOut={onSignedOut} onSessionError={onSessionError} />
          : <main><p role="alert">{t('accessDenied')}</p><Link to="/practice">{t('practice')}</Link></main>} />
        <Route path="*" element={<Navigate to="/practice" replace />} />
      </Routes>
    </>
  )
}
