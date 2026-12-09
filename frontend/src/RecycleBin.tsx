import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { isNotAuthenticated } from './auth-api'
import { mistakeAction, readMistakeList } from './mistake-api'
import type { MistakeSummary } from './mistake-api'

type Props = { onSignedOut: () => void }
type State = { status: 'loading' } | { status: 'error' } | { status: 'ready'; items: MistakeSummary[] }

export function RecycleBin({ onSignedOut }: Props) {
  const { t } = useTranslation()
  const [state, setState] = useState<State>({ status: 'loading' })
  const [retry, setRetry] = useState(0)
  const [confirmId, setConfirmId] = useState<number | null>(null)
  const [pending, setPending] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setState({ status: 'loading' })
      try {
        const response = await fetch('/api/mistakes/recycle-bin', { signal: controller.signal })
        if (await isNotAuthenticated(response)) {
          if (!controller.signal.aborted) onSignedOut()
          return
        }
        if (!response.ok) throw new Error('Recycle bin request failed')
        const items = await readMistakeList(response)
        if (!controller.signal.aborted) setState({ status: 'ready', items })
      } catch {
        if (!controller.signal.aborted) setState({ status: 'error' })
      }
    }
    void load()
    return () => controller.abort()
  }, [retry, onSignedOut])

  async function act(id: number, action: 'restore' | 'permanent-delete') {
    setPending(true)
    setActionError(null)
    try {
      const result = await mistakeAction(id, action)
      if (result === 'signed-out') onSignedOut()
      else {
        if (result === 'unavailable') setActionError(t('mistakeUnavailable'))
        setConfirmId(null)
        setRetry((value) => value + 1)
      }
    } catch {
      setActionError(t('mistakeActionError'))
    } finally {
      setPending(false)
    }
  }

  return <section>
    <h3>{t('recycleBin')}</h3>
    <p>{t('recyclePeriod')}</p>
    {actionError && <p role="alert">{actionError}</p>}
    {state.status === 'loading' && <p role="status">{t('mistakeLoading')}</p>}
    {state.status === 'error' && <div>
      <p role="alert">{t('mistakeLoadError')}</p>
      <Button onClick={() => setRetry((value) => value + 1)}>{t('retry')}</Button>
    </div>}
    {state.status === 'ready' && (state.items.length === 0
      ? <p>{t('emptyBin')}</p>
      : <ul>{state.items.map((item) => <li key={item.id}>
        <p>{item.question} — {t(`questionTypes.${item.question_type}`)}</p>
        <p>{t('selectedSubject', { number: item.grade_number, subject: t(`subjectsByCode.${item.subject_code}`) })}</p>
        <Button disabled={pending} onClick={() => void act(item.id, 'restore')}>{t('restoreMistake')}</Button>
        <Button variant="destructive" disabled={pending} onClick={() => setConfirmId(item.id)}>{t('permanentDelete')}</Button>
        {confirmId === item.id && <div role="alert">
          <p>{t('permanentDeleteWarning')}</p>
          <Button variant="destructive" disabled={pending} onClick={() => void act(item.id, 'permanent-delete')}>{t('confirmPermanentDelete')}</Button>
          <Button variant="outline" disabled={pending} onClick={() => setConfirmId(null)}>{t('cancel')}</Button>
        </div>}
      </li>)}</ul>)}
  </section>
}
