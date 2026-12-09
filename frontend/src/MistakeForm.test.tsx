import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { MistakeForm } from './MistakeForm'
import type { Mistake } from './mistake-api'

const catalog = {
  grades: [
    { number: 1, subjects: ['math' as const, 'english' as const] },
    { number: 8, subjects: ['physics' as const] },
  ],
}
const account = { id: 1, email: 'user@example.com', role: 'parent' }

function setup(initial?: Mistake, fail = false) {
  const onSaved = vi.fn()
  const onCancel = vi.fn()
  const server = vi.fn(async (url: RequestInfo | URL, options?: RequestInit) => {
    if (String(url) === '/api/auth/session') return new Response(JSON.stringify(account))
    if (fail) return new Response('', { status: 503 })
    return new Response(JSON.stringify({ id: 1, ...JSON.parse(String(options?.body)) }))
  })
  vi.stubGlobal('fetch', server)
  render(<MistakeForm catalog={catalog} grade={1} subject="math" initial={initial}
    onSaved={onSaved} onCancel={onCancel} onSignedOut={vi.fn()} />)
  return { onSaved, onCancel, server }
}

function changeType(name: string) {
  fireEvent.change(screen.getByLabelText('Question type'), { target: { value: name } })
  fireEvent.click(screen.getByRole('button', { name: 'Change type' }))
}

it.each([
  'single-choice',
  'multiple-choice',
  'true-false',
  'fill-blank',
  'short-answer',
  'translation',
  'correction',
] as const)('saves valid %s input', async (type) => {
  const { onSaved, server } = setup()
  fireEvent.change(screen.getByLabelText('Question'), { target: { value: '中文题目' } })
  if (type !== 'single-choice') changeType(type)
  if (type === 'single-choice' || type === 'multiple-choice') {
    fireEvent.change(screen.getByLabelText('Option 1'), { target: { value: '一' } })
    fireEvent.change(screen.getByLabelText('Option 2'), { target: { value: '二' } })
    fireEvent.click(screen.getByLabelText('Correct option 1'))
    if (type === 'multiple-choice') fireEvent.click(screen.getByLabelText('Correct option 2'))
    fireEvent.click(screen.getByRole('button', { name: 'Add option' }))
    fireEvent.change(screen.getByLabelText('Option 3'), { target: { value: '三' } })
    fireEvent.click(screen.getByRole('button', { name: 'Remove option 3' }))
  } else if (type === 'true-false') {
    fireEvent.change(screen.getByLabelText('Reference answer'), { target: { value: 'false' } })
  } else if (type === 'fill-blank') {
    fireEvent.change(screen.getByLabelText('Blank 1 reference answer'), { target: { value: '第一' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add blank' }))
    fireEvent.change(screen.getByLabelText('Blank 2 reference answer'), { target: { value: '第二' } })
    fireEvent.change(screen.getByLabelText('Blank 2 original answer'), { target: { value: '错误' } })
  } else {
    fireEvent.change(screen.getByLabelText(type === 'correction' ? 'Complete corrected text' : 'Reference answer'), { target: { value: '答案' } })
  }
  fireEvent.change(screen.getByLabelText('Explanation'), { target: { value: '解析' } })
  fireEvent.change(screen.getByLabelText('Grades'), { target: { value: '8' } })
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(onSaved).toHaveBeenCalledOnce())
  const body = JSON.parse(String(server.mock.calls.at(-1)?.[1]?.body))
  expect(body.question).toBe('中文题目')
  expect(body.content.type).toBe(type)
  expect(body.grade_number).toBe(8)
  expect(body.subject_code).toBe('physics')
  expect(body.explanation).toBe('解析')
  if (type === 'fill-blank') expect(body.content.blanks).toEqual([
    { answer: '第一', original_answer: null }, { answer: '第二', original_answer: '错误' },
  ])
})

it('validates missing choice answers and retains input after a failed save', async () => {
  const { server } = setup(undefined, true)
  fireEvent.change(screen.getByLabelText('Question'), { target: { value: '中文题目' } })
  fireEvent.change(screen.getByLabelText('Option 1'), { target: { value: '甲' } })
  fireEvent.change(screen.getByLabelText('Option 2'), { target: { value: '乙' } })
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  expect(await screen.findByText('Check the question, answers, and classification.')).toBeTruthy()
  expect(server).not.toHaveBeenCalled()
  fireEvent.click(screen.getByLabelText('Correct option 1'))
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  expect(await screen.findByText('The mistake could not be saved. Your input has been kept.')).toBeTruthy()
  expect((screen.getByLabelText('Question') as HTMLTextAreaElement).value).toBe('中文题目')
  expect((screen.getByLabelText('Option 1') as HTMLInputElement).value).toBe('甲')
  expect((screen.getByLabelText('Correct option 1') as HTMLInputElement).checked).toBe(true)
})

it('cancels a type change or edit without saving, and clears incompatible fields only on confirmation', () => {
  const initial: Mistake = {
    id: 7, grade_number: 1, subject_code: 'math', question: '原题',
    content: { type: 'short-answer', answer: '答案', original_answer: '旧答案' },
    explanation: '解析', source: null,
  }
  const { onCancel, server } = setup(initial)
  fireEvent.change(screen.getByLabelText('Question type'), { target: { value: 'fill-blank' } })
  fireEvent.click(screen.getAllByRole('button', { name: 'Cancel' })[0])
  expect((screen.getByLabelText('Reference answer') as HTMLTextAreaElement).value).toBe('答案')
  changeType('fill-blank')
  expect((screen.getByLabelText('Blank 1 reference answer') as HTMLInputElement).value).toBe('')
  expect((screen.getByLabelText('Question') as HTMLTextAreaElement).value).toBe('原题')
  expect((screen.getByLabelText('Explanation') as HTMLTextAreaElement).value).toBe('解析')
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  expect(onCancel).toHaveBeenCalledOnce()
  expect(server).not.toHaveBeenCalled()
})

it('saves a confirmed type change while preserving compatible text answers', async () => {
  const initial: Mistake = {
    id: 7, grade_number: 1, subject_code: 'math', question: '原题',
    content: { type: 'short-answer', answer: '答案', original_answer: '旧答案' },
    explanation: null, source: null,
  }
  const { onSaved, server } = setup(initial)
  changeType('translation')
  expect((screen.getByLabelText('Reference answer') as HTMLTextAreaElement).value).toBe('答案')
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(onSaved).toHaveBeenCalledOnce())
  expect(server.mock.calls.at(-1)?.[0]).toBe('/api/mistakes/7')
  expect(server.mock.calls.at(-1)?.[1]?.method).toBe('PUT')
  expect(JSON.parse(String(server.mock.calls.at(-1)?.[1]?.body)).content).toEqual({
    type: 'translation', answer: '答案', original_answer: '旧答案',
  })
})
