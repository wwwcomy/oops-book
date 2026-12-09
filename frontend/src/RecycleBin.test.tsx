import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { RecycleBin } from './RecycleBin'

const item = {
  id: 1, grade_number: 8, subject_code: 'physics', question: '题目',
  question_type: 'short-answer', deleted_at: 1700000000,
}
const account = { id: 1, email: 'user@example.com', role: 'parent' }

it('shows classification, cancels and confirms deletion, and refreshes the bin', async () => {
  let items = [item]
  const fetchMock = vi.fn(async (url: RequestInfo | URL) => {
    if (String(url) === '/api/auth/session') return new Response(JSON.stringify(account))
    if (String(url) === '/api/mistakes/recycle-bin') return new Response(JSON.stringify(items))
    items = []
    return new Response(null, { status: 204 })
  })
  vi.stubGlobal('fetch', fetchMock)
  render(<RecycleBin onSignedOut={vi.fn()} />)
  expect(await screen.findByText('Grade 8: Physics')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Delete permanently' }))
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  expect(screen.getByText('题目 — Short answer')).toBeTruthy()
  expect(fetchMock.mock.calls.some(([url]) => String(url).includes('permanent-delete'))).toBe(false)
  fireEvent.click(screen.getByRole('button', { name: 'Delete permanently' }))
  fireEvent.click(screen.getByRole('button', { name: 'Confirm permanent deletion' }))
  expect(await screen.findByText('The recycle bin is empty.')).toBeTruthy()
  expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/1/permanent-delete'))).toBe(true)
})

it('restores a mistake and handles expiry without claiming success', async () => {
  let calls = 0
  const fetchMock = vi.fn(async (url: RequestInfo | URL) => {
    if (String(url) === '/api/auth/session') return new Response(JSON.stringify(account))
    if (String(url) === '/api/mistakes/recycle-bin') return new Response(JSON.stringify(++calls === 1 ? [item] : []))
    return new Response('', { status: 404 })
  })
  vi.stubGlobal('fetch', fetchMock)
  render(<RecycleBin onSignedOut={vi.fn()} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Restore' }))
  expect(await screen.findByText('This mistake is no longer available. The list has been refreshed where possible.')).toBeTruthy()
  expect(await screen.findByText('The recycle bin is empty.')).toBeTruthy()
  expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/1/restore'))).toBe(true)
})

it('reports failed operations and allows retry without removing the mistake', async () => {
  let fail = true
  vi.stubGlobal('fetch', vi.fn(async (url: RequestInfo | URL) => {
    if (String(url) === '/api/auth/session') return new Response(JSON.stringify(account))
    if (String(url) === '/api/mistakes/recycle-bin') return new Response(JSON.stringify(fail ? [item] : []))
    if (fail) return new Response('', { status: 503 })
    return new Response(null, { status: 204 })
  }))
  render(<RecycleBin onSignedOut={vi.fn()} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Restore' }))
  expect(await screen.findByText('The operation could not be completed. Please try again.')).toBeTruthy()
  expect(screen.getByText('题目 — Short answer')).toBeTruthy()
  fail = false
  fireEvent.click(screen.getByRole('button', { name: 'Restore' }))
  await waitFor(() => expect(screen.getByText('The recycle bin is empty.')).toBeTruthy())
})
