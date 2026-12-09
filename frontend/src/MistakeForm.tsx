import { useState } from 'react'
import type { FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { authRequest, isNotAuthenticated, readSession } from './auth-api'
import type { Catalog, SubjectCode } from './catalog-api'
import { questionTypes, readMistake } from './mistake-api'
import type { Mistake, MistakeInput, QuestionContent, QuestionType } from './mistake-api'

type Props = {
  catalog: Catalog
  grade: number
  subject: SubjectCode
  initial?: Mistake
  onSaved: (item: Mistake) => void
  onCancel: () => void
  onSignedOut: () => void
}
type Draft = {
  grade: number
  subject: SubjectCode
  question: string
  type: QuestionType
  options: { id: string; text: string }[]
  correct: string[]
  answer: string
  original: string
  blanks: { answer: string; original_answer: string }[]
  explanation: string
  source: string
}

function typeFields(type: QuestionType): Pick<Draft, 'type' | 'options' | 'correct' | 'answer' | 'original' | 'blanks'> {
  return {
    type, options: [{ id: 'option-1', text: '' }, { id: 'option-2', text: '' }],
    correct: [], answer: '', original: '', blanks: [{ answer: '', original_answer: '' }],
  }
}

function changeType(draft: Draft, type: QuestionType): Draft {
  const next = { ...draft, ...typeFields(type) }
  const choices = (value: QuestionType) => value === 'single-choice' || value === 'multiple-choice'
  const text = (value: QuestionType) => value === 'short-answer' || value === 'translation' || value === 'correction'
  if (draft.type !== 'fill-blank' && type !== 'fill-blank') next.original = draft.original
  if (text(draft.type) && text(type)) next.answer = draft.answer
  if (choices(draft.type) && choices(type)) {
    next.options = draft.options
    if (type === 'multiple-choice' || draft.correct.length === 1) next.correct = draft.correct
  }
  return next
}

function initialDraft(grade: number, subject: SubjectCode, initial?: Mistake): Draft {
  const content = initial?.content
  const draft: Draft = {
    grade: initial?.grade_number ?? grade, subject: initial?.subject_code ?? subject,
    question: initial?.question ?? '', ...typeFields(content?.type ?? 'single-choice'),
    explanation: initial?.explanation ?? '', source: initial?.source ?? '',
  }
  if (!content) return draft
  if (content.type === 'single-choice' || content.type === 'multiple-choice') {
    draft.options = content.options
    draft.correct = content.correct_option_ids
  }
  if ('answer' in content) draft.answer = String(content.answer)
  if ('original_answer' in content) draft.original = content.original_answer ?? ''
  if (content.type === 'fill-blank') {
    draft.blanks = content.blanks.map((blank) => ({
      answer: blank.answer, original_answer: blank.original_answer ?? '',
    }))
  }
  return draft
}

function contentFromDraft(draft: Draft): QuestionContent | null {
  const original_answer = draft.original || null
  if (draft.type === 'single-choice' || draft.type === 'multiple-choice') {
    if (draft.options.length < 2 || draft.options.some((option) => !option.text.trim()) ||
      draft.correct.length < 1 || (draft.type === 'single-choice' && draft.correct.length !== 1)) return null
    return { type: draft.type, options: draft.options, correct_option_ids: draft.correct, original_answer }
  }
  if (draft.type === 'fill-blank') {
    if (!draft.blanks.length || draft.blanks.some((blank) => !blank.answer.trim())) return null
    return { type: draft.type, blanks: draft.blanks.map((blank) => ({
      answer: blank.answer, original_answer: blank.original_answer || null,
    })) }
  }
  if (draft.type === 'true-false') {
    if (draft.answer !== 'true' && draft.answer !== 'false') return null
    return { type: draft.type, answer: draft.answer === 'true', original_answer }
  }
  if (!draft.answer.trim()) return null
  return { type: draft.type, answer: draft.answer, original_answer }
}

export function MistakeForm({ catalog, grade, subject, initial, onSaved, onCancel, onSignedOut }: Props) {
  const { t } = useTranslation()
  const [draft, setDraft] = useState(() => initialDraft(grade, subject, initial))
  const [requestedType, setRequestedType] = useState<QuestionType | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const selectedGrade = catalog.grades.find((item) => item.number === draft.grade)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const content = contentFromDraft(draft)
    if (!draft.question.trim() || !content) {
      setError(t('mistakeValidation'))
      return
    }
    const data: MistakeInput = {
      grade_number: draft.grade, subject_code: draft.subject, question: draft.question,
      content, explanation: draft.explanation || null, source: draft.source || null,
    }
    setPending(true)
    setError(null)
    try {
      if (await readSession(await authRequest('session', {})) === null) {
        onSignedOut()
        return
      }
      const response = await fetch(initial ? `/api/mistakes/${initial.id}` : '/api/mistakes', {
        method: initial ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      })
      if (await isNotAuthenticated(response)) {
        onSignedOut()
        return
      }
      if (!response.ok) {
        setError(t(response.status === 422 ? 'mistakeValidation' : 'mistakeSaveError'))
        return
      }
      onSaved(await readMistake(response))
    } catch {
      setError(t('mistakeSaveError'))
    } finally {
      setPending(false)
    }
  }

  return <form onSubmit={(event) => void submit(event)} className="flex max-w-xl flex-col gap-3">
    <h3>{t(initial ? 'editMistake' : 'addMistake')}</h3>
    <label>{t('grades')}
      <select value={draft.grade} onChange={(event) => {
        const next = catalog.grades.find((item) => item.number === Number(event.target.value))
        if (next) setDraft({ ...draft, grade: next.number, subject: next.subjects[0] })
      }} className="rounded border p-2">
        {catalog.grades.map((item) => <option key={item.number} value={item.number}>{t('grade', { number: item.number })}</option>)}
      </select>
    </label>
    <label>{t('subjects')}
      <select value={draft.subject} onChange={(event) => {
        const next = selectedGrade?.subjects.find((code) => code === event.target.value)
        if (next) setDraft({ ...draft, subject: next })
      }} className="rounded border p-2">
        {selectedGrade?.subjects.map((code) => <option key={code} value={code}>{t(`subjectsByCode.${code}`)}</option>)}
      </select>
    </label>
    <label className="flex flex-col">{t('question')}
      <textarea required value={draft.question} onChange={(event) => setDraft({ ...draft, question: event.target.value })} className="rounded border p-2" />
    </label>
    <label>{t('questionType')}
      <select value={draft.type} onChange={(event) => {
        const type = questionTypes.find((item) => item === event.target.value)
        if (type && type !== draft.type) setRequestedType(type)
      }} className="rounded border p-2">
        {questionTypes.map((type) => <option key={type} value={type}>{t(`questionTypes.${type}`)}</option>)}
      </select>
    </label>
    {requestedType && <div role="alert">
      <p>{t('changeTypeWarning')}</p>
      <Button type="button" onClick={() => { setDraft(changeType(draft, requestedType)); setRequestedType(null) }}>{t('confirmTypeChange')}</Button>
      <Button type="button" variant="outline" onClick={() => setRequestedType(null)}>{t('cancel')}</Button>
    </div>}
    {(draft.type === 'single-choice' || draft.type === 'multiple-choice') && <fieldset>
      <legend>{t('choiceOptions')}</legend>
      {draft.options.map((option, index) => <div key={option.id} className="flex gap-2">
        <label>
          <input type={draft.type === 'single-choice' ? 'radio' : 'checkbox'} name="correct-option"
            checked={draft.correct.includes(option.id)} onChange={(event) => setDraft({
              ...draft, correct: draft.type === 'single-choice' ? [option.id]
                : event.target.checked ? [...draft.correct, option.id] : draft.correct.filter((id) => id !== option.id),
            })} />
          {t('correctOption', { number: index + 1 })}
        </label>
        <label>{t('optionText', { number: index + 1 })}
          <input required value={option.text} onChange={(event) => setDraft({
            ...draft, options: draft.options.map((item) => item.id === option.id ? { ...item, text: event.target.value } : item),
          })} className="rounded border p-2" />
        </label>
        <Button type="button" variant="outline" disabled={draft.options.length <= 2} onClick={() => setDraft({
          ...draft, options: draft.options.filter((item) => item.id !== option.id), correct: draft.correct.filter((id) => id !== option.id),
        })}>{t('removeOption', { number: index + 1 })}</Button>
      </div>)}
      <Button type="button" variant="outline" onClick={() => setDraft({
        ...draft, options: [...draft.options, { id: crypto.randomUUID(), text: '' }],
      })}>{t('addOption')}</Button>
    </fieldset>}
    {draft.type === 'fill-blank' && <fieldset>
      <legend>{t('blankInstructions')}</legend>
      {draft.blanks.map((blank, index) => <div key={index} className="flex flex-col gap-1">
        <label>{t('blankAnswer', { number: index + 1 })}
          <input required value={blank.answer} onChange={(event) => setDraft({
            ...draft, blanks: draft.blanks.map((item, i) => i === index ? { ...item, answer: event.target.value } : item),
          })} className="rounded border p-2" />
        </label>
        <label>{t('blankOriginal', { number: index + 1 })}
          <input value={blank.original_answer} onChange={(event) => setDraft({
            ...draft, blanks: draft.blanks.map((item, i) => i === index ? { ...item, original_answer: event.target.value } : item),
          })} className="rounded border p-2" />
        </label>
        <Button type="button" variant="outline" disabled={draft.blanks.length <= 1} onClick={() => setDraft({
          ...draft, blanks: draft.blanks.filter((_, i) => i !== index),
        })}>{t('removeBlank', { number: index + 1 })}</Button>
      </div>)}
      <Button type="button" variant="outline" onClick={() => setDraft({
        ...draft, blanks: [...draft.blanks, { answer: '', original_answer: '' }],
      })}>{t('addBlank')}</Button>
    </fieldset>}
    {draft.type === 'true-false' && <label>{t('referenceAnswer')}
      <select required value={draft.answer} onChange={(event) => setDraft({ ...draft, answer: event.target.value })} className="rounded border p-2">
        <option value="">{t('selectAnswer')}</option>
        <option value="true">{t('trueAnswer')}</option>
        <option value="false">{t('falseAnswer')}</option>
      </select>
    </label>}
    {(draft.type === 'short-answer' || draft.type === 'translation' || draft.type === 'correction') &&
      <label className="flex flex-col">{t(draft.type === 'correction' ? 'correctedAnswer' : 'referenceAnswer')}
        <textarea required value={draft.answer} onChange={(event) => setDraft({ ...draft, answer: event.target.value })} className="rounded border p-2" />
      </label>}
    {draft.type !== 'fill-blank' && <label className="flex flex-col">{t('originalAnswer')}
      <textarea value={draft.original} onChange={(event) => setDraft({ ...draft, original: event.target.value })} className="rounded border p-2" />
    </label>}
    <label className="flex flex-col">{t('explanation')}
      <textarea value={draft.explanation} onChange={(event) => setDraft({ ...draft, explanation: event.target.value })} className="rounded border p-2" />
    </label>
    <label className="flex flex-col">{t('source')}
      <input value={draft.source} onChange={(event) => setDraft({ ...draft, source: event.target.value })} className="rounded border p-2" />
    </label>
    {error && <p role="alert">{error}</p>}
    <div className="flex gap-2">
      <Button type="submit" disabled={pending || requestedType !== null}>{t('save')}</Button>
      <Button type="button" variant="outline" disabled={pending} onClick={onCancel}>{t('cancel')}</Button>
    </div>
  </form>
}
