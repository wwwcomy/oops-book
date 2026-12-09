import { fireEvent, render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { MistakeList } from './MistakeList'

const summary = {
  id: 1, grade_number: 1, subject_code: 'math', question: '题目',
  question_type: 'short-answer', deleted_at: null,
}
const detail = {
  id: 1, grade_number: 1, subject_code: 'math', question: '题目',
  content: { type: 'short-answer', answer: '参考答案', original_answer: '旧答案' },
  explanation: '解析', source: '试卷',
}
const select = async (action: () => void) => action()
const catalog = { grades: [{ number: 1, subjects: ['math' as const] }] }

it('shows question and type without answers, then detail and back navigation', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo | URL) =>
    new Response(JSON.stringify(String(url).includes('?') ? [summary] : detail))))
  render(<MistakeList catalog={catalog} grade={1} subject="math" onSignedOut={vi.fn()} select={select} onClassificationChange={vi.fn()} />)
  fireEvent.click(await screen.findByRole('button', { name: '题目' }))
  expect(await screen.findByText('Reference answer: 参考答案')).toBeTruthy()
  expect(screen.getByText('Original answer: 旧答案')).toBeTruthy()
  expect(screen.getByText('Explanation: 解析')).toBeTruthy()
  expect(screen.getByText('Source: 试卷')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Back to mistakes' }))
  expect(await screen.findByRole('button', { name: '题目' })).toBeTruthy()
  expect(screen.getByText('Short answer')).toBeTruthy()
  expect(screen.queryByText('Reference answer: 参考答案')).toBeNull()
})

it('shows list and detail errors with retry rather than empty results', async () => {
  let listCalls = 0
  let detailCalls = 0
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo | URL) => {
    if (String(url).includes('?')) return ++listCalls === 1
      ? new Response('', { status: 503 }) : new Response(JSON.stringify([summary]))
    return ++detailCalls === 1
      ? new Response('', { status: 503 }) : new Response(JSON.stringify(detail))
  }))
  render(<MistakeList catalog={catalog} grade={1} subject="math" onSignedOut={vi.fn()} select={select} onClassificationChange={vi.fn()} />)
  expect(await screen.findByRole('alert')).toBeTruthy()
  expect(screen.queryByText('No mistakes in this subject yet.')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
  fireEvent.click(await screen.findByRole('button', { name: '题目' }))
  expect(await screen.findByRole('alert')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByText('Reference answer: 参考答案')).toBeTruthy()
})

it('moves a detail to the recycle bin and reloads the list', async () => {
  let recycled = false
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo | URL) => {
    if (String(url) === '/api/auth/session') {
      return new Response(JSON.stringify({ id: 1, email: 'test@example.com', role: 'parent' }))
    }
    if (String(url).endsWith('/recycle')) {
      recycled = true
      return new Response(null, { status: 204 })
    }
    return new Response(JSON.stringify(String(url).includes('?') ? (recycled ? [] : [summary]) : detail))
  }))
  render(<MistakeList catalog={catalog} grade={1} subject="math" onSignedOut={vi.fn()} select={select} onClassificationChange={vi.fn()} />)
  fireEvent.click(await screen.findByRole('button', { name: '题目' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Move to recycle bin' }))
  expect(await screen.findByText('No mistakes in this subject yet.')).toBeTruthy()
})
