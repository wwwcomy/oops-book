import { Button as AdminButton } from 'antd'
import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { authRequest, isNotAuthenticated, readSession } from './auth-api'
import { readCatalog } from './catalog-api'
import type { Catalog, SubjectCode } from './catalog-api'
import { MistakeList } from './MistakeList'
import { RecycleBin } from './RecycleBin'

type Props = {
  area: 'practice' | 'admin'
  onSignedOut: () => void
  onSessionError: () => void
}

type CatalogState =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'ready'; catalog: Catalog }

function Choice({
  area, selected, disabled, onClick, children,
}: {
  area: Props['area']
  selected: boolean
  disabled: boolean
  onClick: () => void
  children: ReactNode
}) {
  return area === 'admin' ? (
    <AdminButton type={selected ? 'primary' : 'default'} aria-pressed={selected} disabled={disabled} onClick={onClick}>
      {children}
    </AdminButton>
  ) : (
    <Button variant={selected ? 'default' : 'outline'} aria-pressed={selected} disabled={disabled} onClick={onClick}>
      {children}
    </Button>
  )
}

export function CatalogBrowser({ area, onSignedOut, onSessionError }: Props) {
  const { t } = useTranslation()
  const [state, setState] = useState<CatalogState>({ status: 'loading' })
  const [retry, setRetry] = useState(0)
  const [grade, setGrade] = useState<number | null>(null)
  const [subject, setSubject] = useState<SubjectCode | null>(null)
  const [pending, setPending] = useState(false)
  const [binOpen, setBinOpen] = useState(false)
  const selectionRequest = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    async function loadCatalog() {
      setState({ status: 'loading' })
      try {
        const response = await fetch('/api/catalog', { signal: controller.signal })
        if (await isNotAuthenticated(response)) {
          if (!controller.signal.aborted) onSignedOut()
          return
        }
        if (!response.ok) throw new Error('Catalog request failed')
        const catalog = await readCatalog(response)
        if (!controller.signal.aborted) setState({ status: 'ready', catalog })
      } catch {
        if (!controller.signal.aborted) setState({ status: 'error' })
      }
    }
    void loadCatalog()
    return () => controller.abort()
  }, [retry, onSignedOut])

  useEffect(() => () => selectionRequest.current?.abort(), [])

  async function select(apply: () => void) {
    if (selectionRequest.current) return
    const controller = new AbortController()
    selectionRequest.current = controller
    setPending(true)
    try {
      const account = await readSession(await authRequest('session', {}, controller.signal))
      if (controller.signal.aborted) return
      if (account === null) onSignedOut()
      else apply()
    } catch {
      if (!controller.signal.aborted) onSessionError()
    } finally {
      if (!controller.signal.aborted) {
        selectionRequest.current = null
        setPending(false)
      }
    }
  }

  if (state.status === 'loading') return <p role="status">{t('catalogLoading')}</p>
  if (state.status === 'error') {
    return (
      <div>
        <p role="alert">{t('catalogError')}</p>
        <Choice area={area} selected={false} disabled={false} onClick={() => setRetry((value) => value + 1)}>
          {t('retry')}
        </Choice>
      </div>
    )
  }

  const selectedGrade = state.catalog.grades.find((item) => item.number === grade)
  const choicesStyle = { display: 'flex', flexWrap: 'wrap' as const, gap: '0.5rem' }
  return (
    <section aria-label={t('grades')}>
      {area === 'practice' && <Button variant="outline" disabled={pending} onClick={() => void select(() => setBinOpen(!binOpen))}>
        {t(binOpen ? 'backToCatalog' : 'recycleBin')}
      </Button>}
      {binOpen ? <RecycleBin onSignedOut={onSignedOut} /> : <>
      <h2>{t('grades')}</h2>
      <div style={choicesStyle}>
        {state.catalog.grades.map((item) => (
          <Choice
            key={item.number} area={area} selected={grade === item.number} disabled={pending}
            onClick={() => void select(() => { setGrade(item.number); setSubject(null) })}
          >
            {t('grade', { number: item.number })}
          </Choice>
        ))}
      </div>
      {selectedGrade ? (
        <div>
          <h2>{t('subjects')}</h2>
          <div style={choicesStyle}>
            {selectedGrade.subjects.map((code) => (
              <Choice
                key={code} area={area} selected={subject === code} disabled={pending}
                onClick={() => void select(() => setSubject(code))}
              >
                {t(`subjectsByCode.${code}`)}
              </Choice>
            ))}
          </div>
        </div>
      ) : <p>{t('selectGrade')}</p>}
      {selectedGrade && subject && (
        <div>
          <p>{t('selectedSubject', { number: selectedGrade.number, subject: t(`subjectsByCode.${subject}`) })}</p>
          {area === 'admin'
            ? <p>{t('questionsUnavailable')}</p>
            : <MistakeList key={`${selectedGrade.number}-${subject}`} catalog={state.catalog} grade={selectedGrade.number} subject={subject} onSignedOut={onSignedOut} select={select} onClassificationChange={(number, code) => { setGrade(number); setSubject(code) }} />}
        </div>
      )}
      </>}
    </section>
  )
}
