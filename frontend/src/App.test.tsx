import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import App from './App'

const account = { id: 1, email: 'user@example.com', role: 'student' }

function mockServer(initiallySignedIn: boolean) {
  let signedIn = initiallySignedIn
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const path = String(input)
    if (path === '/api/health') return new Response('{"status":"ok"}')
    if (path === '/api/auth/session') {
      return signedIn
        ? new Response(JSON.stringify(account))
        : new Response('{"detail":"Not authenticated"}', { status: 401 })
    }
    if (path === '/api/auth/register' || path === '/api/auth/login') {
      signedIn = true
      return new Response(JSON.stringify(account))
    }
    if (path === '/api/auth/logout') {
      signedIn = false
      return new Response('{"status":"signed_out"}')
    }
    return new Response('', { status: 404 })
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function renderAt(path: string) {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
}

it.each(['/practice', '/admin'])('directs unauthenticated %s access to login', async (path) => {
  mockServer(false)
  renderAt(path)
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Practice' })).toBeNull()
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
})

it('registers and automatically enters the practice area', async () => {
  mockServer(false)
  renderAt('/register')
  fireEvent.change(await screen.findByLabelText('Email'), { target: { value: 'user@example.com' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'password123' } })
  fireEvent.click(screen.getByRole('button', { name: 'Create account' }))
  expect(await screen.findByRole('heading', { name: 'Practice' })).toBeTruthy()
})

it.each([
  ['/practice', 'Practice'],
  ['/admin', 'Management'],
])('shows the signed-in %s entry point and health status', async (path, heading) => {
  mockServer(true)
  renderAt(path)
  expect(await screen.findByRole('heading', { name: heading })).toBeTruthy()
  expect(await screen.findByText('Backend service is available.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Log out' })).toBeTruthy()
})

it('restores a session and renews it when navigating between areas', async () => {
  const fetchMock = mockServer(true)
  renderAt('/practice')
  expect(await screen.findByRole('heading', { name: 'Practice' })).toBeTruthy()
  expect(await screen.findByText('Backend service is available.')).toBeTruthy()
  fireEvent.click(screen.getByRole('link', { name: 'Management' }))
  expect(await screen.findByRole('heading', { name: 'Management' })).toBeTruthy()
  await waitFor(() => {
    expect(fetchMock.mock.calls.filter(([url]) => url === '/api/auth/session').length).toBeGreaterThanOrEqual(2)
  })
  expect(screen.getByPlaceholderText('Not available yet')).toHaveProperty('disabled', true)
  fireEvent.click(screen.getByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
})

it('returns to login when a session expires during navigation', async () => {
  let sessionChecks = 0
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
    if (String(input) === '/api/health') return new Response('{"status":"ok"}')
    sessionChecks += 1
    return sessionChecks === 1
      ? new Response(JSON.stringify(account))
      : new Response('{"detail":"Not authenticated"}', { status: 401 })
  }))
  renderAt('/practice')
  fireEvent.click(await screen.findByRole('link', { name: 'Management' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
})

it.each([
  () => Promise.reject(new TypeError('Network error')),
  () => Promise.resolve(new Response('bad response', { status: 401 })),
  () => Promise.resolve(new Response('{"id":1}', { status: 200 })),
  () => Promise.resolve(new Response('', { status: 503 })),
])('shows an error when the session cannot be confirmed', async (response) => {
  vi.stubGlobal('fetch', vi.fn(response))
  renderAt('/admin')
  expect((await screen.findByRole('alert')).textContent).toBe('Your session could not be checked. Please try again.')
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
  expect(screen.queryByRole('heading', { name: 'Log in' })).toBeNull()
})

it('does not claim logout succeeded if the request fails', async () => {
  const server = mockServer(true)
  server.mockImplementation(async (input: RequestInfo | URL) => {
    if (String(input) === '/api/auth/logout') throw new TypeError('Network error')
    if (String(input) === '/api/health') return new Response('{"status":"ok"}')
    return new Response(JSON.stringify(account))
  })
  renderAt('/practice')
  fireEvent.click(await screen.findByRole('button', { name: 'Log out' }))
  expect((await screen.findByRole('alert')).textContent).toBe('Could not log out. Please try again.')
  expect(screen.getByRole('heading', { name: 'Practice' })).toBeTruthy()
})
