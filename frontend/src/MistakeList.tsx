import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { isNotAuthenticated } from './auth-api'
import type { Catalog, SubjectCode } from './catalog-api'
import { MistakeForm } from './MistakeForm'
import { mistakeAction, readMistake, readMistakeList } from './mistake-api'
import type { Mistake, MistakeSummary } from './mistake-api'

type Props = {
  grade: number
  subject: SubjectCode
  catalog: Catalog
  onSignedOut: () => void
  select: (action: () => void) => Promise<void>
  onClassificationChange: (grade: number, subject: SubjectCode) => void
}
type ListState = { status: 'loading' } | { status: 'error' } | { status: 'ready'; items: MistakeSummary[] }
type DetailState = { status: 'loading' } | { status: 'error' } | { status: 'ready'; item: Mistake }

export function MistakeList({ grade, subject, catalog, onSignedOut, select, onClassificationChange }: Props) {
  const { t } = useTranslation()
  const [list, setList] = useState<ListState>({ status: 'loading' })
  const [detailId, setDetailId] = useState<number | null>(null)
  const [detail, setDetail] = useState<DetailState>({ status: 'loading' })
  const [retry, setRetry] = useState(0)
  const [detailRetry, setDetailRetry] = useState(0)
  const [form, setForm] = useState<'create' | 'edit' | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setList({ status: 'loading' })
      try {
        const query = new URLSearchParams({ grade_number: String(grade), subject_code: subject })
        const response = await fetch(`/api/mistakes?${query}`, { signal: controller.signal })
        if (await isNotAuthenticated(response)) {
          if (!controller.signal.aborted) onSignedOut()
          return
        }
        if (!response.ok) throw new Error('Mistake list request failed')
        const items = await readMistakeList(response)
        if (!controller.signal.aborted) setList({ status: 'ready', items })
      } catch {
        if (!controller.signal.aborted) setList({ status: 'error' })
      }
    }
    void load()
    return () => controller.abort()
  }, [grade, subject, retry, onSignedOut])

  useEffect(() => {
    if (detailId === null) return
    const controller = new AbortController()
    async function load() {
      setDetail({ status: 'loading' })
      try {
        const response = await fetch(`/api/mistakes/${detailId}`, { signal: controller.signal })
        if (await isNotAuthenticated(response)) {
          if (!controller.signal.aborted) onSignedOut()
          return
        }
        if (!response.ok) throw new Error('Mistake detail request failed')
        const item = await readMistake(response)
        if (!controller.signal.aborted) setDetail({ status: 'ready', item })
      } catch {
        if (!controller.signal.aborted) setDetail({ status: 'error' })
      }
    }
    void load()
    return () => controller.abort()
  }, [detailId, detailRetry, onSignedOut])

  async function recycle() {
    if (detailId === null) return
    setPending(true)
    setActionError(null)
    try {
      const result = await mistakeAction(detailId, 'recycle')
      if (result === 'signed-out') onSignedOut()
      else if (result === 'unavailable') setActionError(t('mistakeUnavailable'))
      else {
        setDetailId(null)
        setRetry((value) => value + 1)
      }
    } catch {
      setActionError(t('mistakeActionError'))
    } finally {
      setPending(false)
    }
  }

  if (form !== null) {
    const initial = form === 'edit' && detail.status === 'ready' ? detail.item : undefined
    return <MistakeForm catalog={catalog} grade={grade} subject={subject} initial={initial}
      onSignedOut={onSignedOut} onCancel={() => setForm(null)} onSaved={(item) => {
        setForm(null)
        setDetailId(null)
        setRetry((value) => value + 1)
        if (item.grade_number !== grade || item.subject_code !== subject) {
          onClassificationChange(item.grade_number, item.subject_code)
        }
      }} />
  }
  if (detailId !== null) {
    return <section>
      <Button variant="outline" onClick={() => void select(() => setDetailId(null))}>{t('backToMistakes')}</Button>
      {detail.status === 'loading' && <p role="status">{t('mistakeLoading')}</p>}
      {detail.status === 'error' && <div>
        <p role="alert">{t('mistakeLoadError')}</p>
        <Button onClick={() => setDetailRetry((value) => value + 1)}>{t('retry')}</Button>
      </div>}
      {detail.status === 'ready' && <>
        <MistakeDetail item={detail.item} />
        {actionError && <p role="alert">{actionError}</p>}
        <Button disabled={pending} onClick={() => void select(() => setForm('edit'))}>{t('editMistake')}</Button>
        <Button variant="outline" disabled={pending} onClick={() => void recycle()}>{t('moveToBin')}</Button>
      </>}
    </section>
  }
  return <section>
    <h3>{t('mistakes')}</h3>
    <Button onClick={() => void select(() => setForm('create'))}>{t('addMistake')}</Button>
    {list.status === 'loading' && <p role="status">{t('mistakeLoading')}</p>}
    {list.status === 'error' && <div>
      <p role="alert">{t('mistakeLoadError')}</p>
      <Button onClick={() => setRetry((value) => value + 1)}>{t('retry')}</Button>
    </div>}
    {list.status === 'ready' && (list.items.length === 0
      ? <p>{t('noMistakes')}</p>
      : <ul>{list.items.map((item) => <li key={item.id}>
        <Button variant="link" onClick={() => void select(() => setDetailId(item.id))}>{item.question}</Button>
        {' '}{t(`questionTypes.${item.question_type}`)}
      </li>)}</ul>)}
  </section>
}

export function MistakeDetail({ item }: { item: Mistake }) {
  const { t } = useTranslation()
  const content = item.content
  return <div>
    <h3>{item.question}</h3>
    <p>{t(`questionTypes.${content.type}`)}</p>
    {(content.type === 'single-choice' || content.type === 'multiple-choice') && <>
      <ul>{content.options.map((option) => <li key={option.id}>
        {option.text}{content.correct_option_ids.includes(option.id) && ` (${t('correct')})`}
      </li>)}</ul>
    </>}
    {content.type === 'fill-blank' && <ol>{content.blanks.map((blank, index) => <li key={index}>
      <p>{t('referenceAnswer')}: {blank.answer}</p>
      {blank.original_answer && <p>{t('originalAnswer')}: {blank.original_answer}</p>}
    </li>)}</ol>}
    {'answer' in content &&
      <p>{t('referenceAnswer')}: {typeof content.answer === 'boolean' ? t(content.answer ? 'trueAnswer' : 'falseAnswer') : content.answer}</p>}
    {content.type !== 'fill-blank' && content.original_answer && <p>{t('originalAnswer')}: {content.original_answer}</p>}
    {item.explanation && <p>{t('explanation')}: {item.explanation}</p>}
    {item.source && <p>{t('source')}: {item.source}</p>}
  </div>
}
