import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useLayoutEffect } from 'react'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import App from './App'
import type { Account } from './auth-api'

const account: Account = { id: 1, email: 'user@example.com', role: 'administrator' }

function catalogResponse() {
  const grades = Array.from({ length: 12 }, (_, index) => {
    const number = index + 1
    const subjects = ['chinese', 'english', 'math']
    if (number >= 7) subjects.push('biology', 'geography', 'history')
    if (number >= 8) subjects.push('physics')
    if (number >= 9) subjects.push('chemistry')
    return { number, subjects }
  })
  return new Response(JSON.stringify({ grades }))
}

function mockServer(initiallySignedIn: boolean, role: Account['role'] = account.role) {
  let signedIn = initiallySignedIn
  const fetchMock = vi.fn(async (input: RequestInfo | URL, _options?: RequestInit) => {
    const path = String(input)
    if (path === '/api/health') return new Response('{"status":"ok"}')
    if (path === '/api/catalog') return catalogResponse()
    if (path.startsWith('/api/mistakes?')) return new Response('[]')
    if (path === '/api/auth/session') {
      return signedIn
        ? new Response(JSON.stringify({ ...account, role }))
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

it.each(['parent', 'student'] as const)('denies %s direct access to administration', async (role) => {
  const server = mockServer(true, role)
  renderAt('/admin')
  expect((await screen.findByRole('alert')).textContent).toBe('You do not have permission to access the administration area.')
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
  expect(server.mock.calls.some(([url]) => url === '/api/catalog')).toBe(false)
})

it.each(['parent', 'student', 'administrator'] as const)('shows practice navigation appropriate for %s', async (role) => {
  mockServer(true, role)
  renderAt('/practice')
  expect(await screen.findByRole('heading', { name: 'Practice' })).toBeTruthy()
  expect(await screen.findByRole('button', { name: 'Grade 1' })).toBeTruthy()
  expect(Boolean(screen.queryByRole('link', { name: 'Management' }))).toBe(role === 'administrator')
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
  expect(await screen.findByRole('button', { name: 'Grade 1' })).toBeTruthy()
  expect(screen.getByText('Select a grade to see its subjects.')).toBeTruthy()
  fireEvent.click(screen.getByRole('link', { name: 'Practice' }))
  expect(await screen.findByRole('heading', { name: 'Practice' })).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
})

it('returns to login when a session expires during navigation', async () => {
  let sessionChecks = 0
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
    if (String(input) === '/api/health') return new Response('{"status":"ok"}')
    if (String(input) === '/api/catalog') return catalogResponse()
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

it('does not render administration with a stale role while navigation is being checked', async () => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  let resolveSession: (response: Response) => void = () => { throw new Error('Request not started') }
  const pending = new Promise<Response>((resolve) => { resolveSession = resolve })
  let sessionCalls = 0
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/auth/session' && ++sessionCalls === 2) return pending
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  const snapshots: string[] = []
  function RouteSnapshot() {
    const location = useLocation()
    useLayoutEffect(() => {
      if (location.pathname === '/admin') snapshots.push(document.body.textContent ?? '')
    }, [location.pathname])
    return null
  }
  render(<MemoryRouter initialEntries={['/practice']}><App /><RouteSnapshot /></MemoryRouter>)
  fireEvent.click(await screen.findByRole('link', { name: 'Management' }))
  expect(snapshots).toHaveLength(1)
  expect(snapshots[0]).toContain('Checking your session...')
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
  await act(async () => resolveSession(new Response(JSON.stringify({ ...account, role: 'parent' }))))
  expect((await screen.findByRole('alert')).textContent).toContain('You do not have permission')
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
})

it.each([
  () => Promise.reject(new TypeError('Network error')),
  () => Promise.resolve(new Response('bad response', { status: 401 })),
  () => Promise.resolve(new Response('{"id":1}')),
  () => Promise.resolve(new Response('', { status: 503 })),
])('shows an error instead of administration when navigation session check fails', async (failure) => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  let sessionCalls = 0
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/auth/session' && ++sessionCalls > 1) return failure()
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt('/practice')
  fireEvent.click(await screen.findByRole('link', { name: 'Management' }))
  expect((await screen.findByRole('alert')).textContent).toBe('Your session could not be checked. Please try again.')
  expect(screen.queryByRole('heading', { name: 'Management' })).toBeNull()
  expect(screen.queryByRole('heading', { name: 'Log in' })).toBeNull()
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
    if (String(input) === '/api/catalog') return catalogResponse()
    return new Response(JSON.stringify(account))
  })
  renderAt('/practice')
  fireEvent.click(await screen.findByRole('button', { name: 'Log out' }))
  expect((await screen.findByRole('alert')).textContent).toBe('Could not log out. Please try again.')
  expect(screen.getByRole('heading', { name: 'Practice' })).toBeTruthy()
})

it.each(['/practice', '/admin'])('browses grade subjects in %s', async (path) => {
  const server = mockServer(true)
  renderAt(path)
  const firstGrade = await screen.findByRole('button', { name: 'Grade 1' })
  expect(firstGrade.getAttribute('aria-pressed')).toBe('false')
  expect(screen.queryByRole('heading', { name: 'Subjects' })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Grade 8' }))
  expect(await screen.findByRole('button', { name: 'Physics' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Chemistry' })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Physics' }))
  expect(await screen.findByText('Grade 8: Physics')).toBeTruthy()
  if (path === '/admin') expect(screen.getByText('Question functionality is not available yet.')).toBeTruthy()
  else expect(await screen.findByText('No mistakes in this subject yet.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Grade 1' }))
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Physics' })).toBeNull())
  expect(screen.getByRole('button', { name: 'Mathematics' })).toBeTruthy()
  expect(screen.queryByText('Grade 8: Physics')).toBeNull()
  const sessionCalls = server.mock.calls.filter(([url]) => url === '/api/auth/session')
  expect(sessionCalls.length).toBeGreaterThanOrEqual(4)
  expect(sessionCalls.at(-1)?.[1]).toMatchObject({
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}',
  })
})

it.each(['/practice', '/admin'])('shows exactly the subjects for every grade in %s', async (path) => {
  mockServer(true)
  renderAt(path)
  await screen.findByRole('button', { name: 'Grade 1' })
  const primary = ['Chinese Language', 'English', 'Mathematics']
  const middle = [...primary, 'Biology', 'Geography', 'History']
  for (let grade = 1; grade <= 12; grade += 1) {
    fireEvent.click(screen.getByRole('button', { name: `Grade ${grade}` }))
    await waitFor(() => {
      expect(screen.getByRole('button', { name: `Grade ${grade}` }).getAttribute('aria-pressed')).toBe('true')
    })
    const heading = screen.getByRole('heading', { name: 'Subjects' })
    if (!heading.parentElement) throw new Error('Subjects container missing')
    const actual = within(heading.parentElement).getAllByRole('button').map((button) => button.textContent).sort()
    const expected = grade <= 6 ? primary : grade === 7 ? middle
      : grade === 8 ? [...middle, 'Physics'] : [...middle, 'Physics', 'Chemistry']
    expect(actual).toEqual([...expected].sort())
  }
})

it.each(['/practice', '/admin'])('shows catalog errors and retries in %s', async (path) => {
  const server = mockServer(true)
  let catalogCalls = 0
  const original = server.getMockImplementation()
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/catalog') {
      catalogCalls += 1
      return catalogCalls === 1 ? new Response('invalid') : catalogResponse()
    }
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt(path)
  expect(await screen.findByText('Grades and subjects could not be loaded. Please try again.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByRole('button', { name: 'Grade 1' })).toBeTruthy()
})

it.each([
  () => Promise.reject(new TypeError('Network error')),
  () => Promise.resolve(new Response('', { status: 503 })),
  () => Promise.resolve(new Response('invalid', { status: 401 })),
])('does not treat catalog failures as an empty catalog or logout', async (failure) => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/catalog') return failure()
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt('/practice')
  expect(await screen.findByText('Grades and subjects could not be loaded. Please try again.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Log in' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Grade 1' })).toBeNull()
})

it('returns to login when the catalog request finds a revoked session', async () => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  let revoked = false
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/catalog') {
      revoked = true
      return new Response('{"detail":"Not authenticated"}', { status: 401 })
    }
    if (revoked && String(input) === '/api/auth/session') {
      return new Response('{"detail":"Not authenticated"}', { status: 401 })
    }
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt('/practice')
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Practice' })).toBeNull()
})

it.each([
  ['expired', () => Promise.resolve(new Response('{"detail":"Not authenticated"}', { status: 401 })), true],
  ['invalid response', () => Promise.resolve(new Response('bad', { status: 401 })), false],
  ['network error', () => Promise.reject(new TypeError('Network error')), false],
  ['malformed account', () => Promise.resolve(new Response('{"id":1}')), false],
])('handles %s during grade selection', async (_label, failure, signedOut) => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  let sessionCalls = 0
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/auth/session' && ++sessionCalls > 1) return failure()
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt('/practice')
  fireEvent.click(await screen.findByRole('button', { name: 'Grade 8' }))
  if (signedOut) {
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
  } else {
    expect(await screen.findByText('Your session could not be checked. Please try again.')).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Log in' })).toBeNull()
  }
  expect(screen.queryByRole('button', { name: 'Physics' })).toBeNull()
})

it('requires login if the session is revoked before selecting a subject', async () => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  let sessionCalls = 0
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/auth/session' && ++sessionCalls >= 3) {
      return new Response('{"detail":"Not authenticated"}', { status: 401 })
    }
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt('/admin')
  fireEvent.click(await screen.findByRole('button', { name: 'Grade 8' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Physics' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeTruthy()
  expect(screen.queryByText('Grade 8: Physics')).toBeNull()
})

it('ignores a stale catalog response after leaving an area', async () => {
  const server = mockServer(true)
  const original = server.getMockImplementation()
  let resolveFirst: (response: Response) => void = () => { throw new Error('Request not started') }
  const first = new Promise<Response>((resolve) => { resolveFirst = resolve })
  let catalogCalls = 0
  server.mockImplementation(async (input, options) => {
    if (String(input) === '/api/catalog' && ++catalogCalls === 1) return first
    if (!original) throw new Error('Missing mock implementation')
    return original(input, options)
  })
  renderAt('/practice')
  fireEvent.click(await screen.findByRole('link', { name: 'Management' }))
  expect(await screen.findByRole('button', { name: 'Grade 1' })).toBeTruthy()
  await act(async () => resolveFirst(new Response('{"detail":"Not authenticated"}', { status: 401 })))
  expect(screen.getByRole('heading', { name: 'Management' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Log in' })).toBeNull()
})
