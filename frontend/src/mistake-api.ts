import { subjectCodes } from './catalog-api'
import type { SubjectCode } from './catalog-api'
import { authRequest, isNotAuthenticated, readSession } from './auth-api'

export const questionTypes = [
  'single-choice', 'multiple-choice', 'true-false', 'fill-blank',
  'short-answer', 'translation', 'correction',
] as const
export type QuestionType = (typeof questionTypes)[number]
export type ChoiceContent = {
  type: 'single-choice' | 'multiple-choice'
  options: { id: string; text: string }[]
  correct_option_ids: string[]
  original_answer: string | null
}
export type QuestionContent = ChoiceContent
  | { type: 'true-false'; answer: boolean; original_answer: string | null }
  | { type: 'fill-blank'; blanks: { answer: string; original_answer: string | null }[] }
  | { type: 'short-answer' | 'translation' | 'correction'; answer: string; original_answer: string | null }
export type MistakeInput = {
  grade_number: number
  subject_code: SubjectCode
  question: string
  content: QuestionContent
  explanation: string | null
  source: string | null
}
export type Mistake = MistakeInput & { id: number }
export type MistakeSummary = {
  id: number
  grade_number: number
  subject_code: SubjectCode
  question: string
  question_type: QuestionType
  deleted_at: number | null
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isOptionalText(value: unknown): value is string | null {
  return value === null || typeof value === 'string'
}

function isSubject(value: unknown): value is SubjectCode {
  return typeof value === 'string' && subjectCodes.some((code) => code === value)
}

function isQuestionType(value: unknown): value is QuestionType {
  return typeof value === 'string' && questionTypes.some((type) => type === value)
}

function isSummary(value: unknown): value is MistakeSummary {
  return isObject(value) && Number.isInteger(value.id) &&
    Number.isInteger(value.grade_number) && isSubject(value.subject_code) &&
    typeof value.question === 'string' && isQuestionType(value.question_type) &&
    (value.deleted_at === null || typeof value.deleted_at === 'number')
}

function isContent(value: unknown): value is QuestionContent {
  if (!isObject(value)) return false
  if (value.type === 'single-choice' || value.type === 'multiple-choice') {
    return Array.isArray(value.options) &&
      value.options.every((option: unknown) => isObject(option) &&
        typeof option.id === 'string' && typeof option.text === 'string') &&
      Array.isArray(value.correct_option_ids) &&
      value.correct_option_ids.every((id: unknown) => typeof id === 'string') &&
      isOptionalText(value.original_answer)
  }
  if (value.type === 'fill-blank') {
    return Array.isArray(value.blanks) &&
      value.blanks.every((blank: unknown) => isObject(blank) &&
        typeof blank.answer === 'string' && isOptionalText(blank.original_answer))
  }
  if (value.type === 'true-false') {
    return typeof value.answer === 'boolean' && isOptionalText(value.original_answer)
  }
  return (value.type === 'short-answer' || value.type === 'translation' || value.type === 'correction') &&
    typeof value.answer === 'string' && isOptionalText(value.original_answer)
}

export async function readMistakeList(response: Response): Promise<MistakeSummary[]> {
  const body: unknown = await response.json()
  if (!Array.isArray(body) || !body.every(isSummary)) throw new Error('Invalid mistake list')
  return body
}

export async function readMistake(response: Response): Promise<Mistake> {
  const body: unknown = await response.json()
  if (
    !isObject(body) || !Number.isInteger(body.id) || typeof body.id !== 'number' ||
    !Number.isInteger(body.grade_number) || typeof body.grade_number !== 'number' ||
    !isSubject(body.subject_code) || typeof body.question !== 'string' ||
    !isContent(body.content) || !isOptionalText(body.explanation) || !isOptionalText(body.source)
  ) throw new Error('Invalid mistake')
  return {
    id: body.id, grade_number: body.grade_number, subject_code: body.subject_code,
    question: body.question, content: body.content, explanation: body.explanation, source: body.source,
  }
}

export async function mistakeAction(
  id: number, action: 'recycle' | 'restore' | 'permanent-delete',
): Promise<'success' | 'signed-out' | 'unavailable'> {
  if (await readSession(await authRequest('session', {})) === null) return 'signed-out'
  const response = await fetch(`/api/mistakes/${id}/${action}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}',
  })
  if (await isNotAuthenticated(response)) return 'signed-out'
  if (response.status === 404) return 'unavailable'
  if (!response.ok) throw new Error('Mistake action failed')
  return 'success'
}
