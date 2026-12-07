import { useState } from 'react'
import type { FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { authRequest, readAccount } from './auth-api'
import type { Account } from './auth-api'

type Props = {
  mode: 'login' | 'register'
  onSuccess: (account: Account) => void
}

export function AuthForm({ mode, onSuccess }: Props) {
  const { t } = useTranslation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<'student' | 'parent'>('student')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const registering = mode === 'register'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setPending(true)
    try {
      const response = await authRequest(mode, registering ? { email, password, role } : { email, password })
      if (!response.ok) {
        if (response.status === 401) setError(t('invalidCredentials'))
        else if (response.status === 409) setError(t('emailInUse'))
        else if (response.status === 422) setError(t('invalidRegistration'))
        else setError(t('authRequestFailed'))
        return
      }
      onSuccess(await readAccount(response))
    } catch {
      setError(t('authRequestFailed'))
    } finally {
      setPending(false)
    }
  }

  return (
    <main>
      <h1>{t(registering ? 'register' : 'login')}</h1>
      <form onSubmit={submit} className="flex max-w-sm flex-col gap-4">
        <label className="flex flex-col gap-1">
          {t('email')}
          <input
            type="email" autoComplete="email" required
            value={email} onChange={(event) => setEmail(event.target.value)}
            className="rounded border p-2"
          />
        </label>
        <label className="flex flex-col gap-1">
          {t('password')}
          <input
            type="password" autoComplete={registering ? 'new-password' : 'current-password'} required
            value={password} onChange={(event) => setPassword(event.target.value)}
            className="rounded border p-2"
          />
        </label>
        {registering && (
          <>
            <p>{t('passwordHint')}</p>
            <label className="flex flex-col gap-1">
              {t('role')}
              <select
                value={role}
                onChange={(event) => setRole(event.target.value === 'parent' ? 'parent' : 'student')}
                className="rounded border p-2"
              >
                <option value="student">{t('student')}</option>
                <option value="parent">{t('parent')}</option>
              </select>
            </label>
          </>
        )}
        {error && <p role="alert">{error}</p>}
        <Button type="submit" disabled={pending}>{t(registering ? 'register' : 'login')}</Button>
      </form>
      <p>
        <Link to={registering ? '/login' : '/register'}>
          {t(registering ? 'alreadyHaveAccount' : 'needAccount')}
        </Link>
      </p>
    </main>
  )
}
