import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import { AuthForm } from './AuthForm'

const account = { id: 1, email: 'user@example.com', role: 'parent' }

function renderForm(mode: 'login' | 'register', onSuccess = vi.fn()) {
  render(<MemoryRouter><AuthForm mode={mode} onSuccess={onSuccess} /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'user@example.com' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'password123' } })
  return onSuccess
}

it('registers the selected role and signs in', async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(account), { status: 201 }))
  vi.stubGlobal('fetch', fetchMock)
  const onSuccess = renderForm('register')
  fireEvent.change(screen.getByLabelText('Role'), { target: { value: 'parent' } })
  fireEvent.click(screen.getByRole('button', { name: 'Create account' }))
  await waitFor(() => expect(onSuccess).toHaveBeenCalledWith(account))
  expect(fetchMock).toHaveBeenCalledWith('/api/auth/register', expect.objectContaining({
    method: 'POST',
    body: JSON.stringify({ email: 'user@example.com', password: 'password123', role: 'parent' }),
  }))
})

it('logs in with email and password', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(account))))
  const onSuccess = renderForm('login')
  fireEvent.click(screen.getByRole('button', { name: 'Log in' }))
  await waitFor(() => expect(onSuccess).toHaveBeenCalledWith(account))
})

it.each([
  ['login', 401, 'Invalid email or password.'],
  ['register', 409, 'This email is already registered.'],
  ['register', 422, 'Check the email, password, and role.'],
] as const)('shows server validation errors for %s', async (mode, status, message) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status })))
  const onSuccess = renderForm(mode)
  fireEvent.click(screen.getByRole('button', { name: mode === 'login' ? 'Log in' : 'Create account' }))
  expect((await screen.findByRole('alert')).textContent).toBe(message)
  expect(onSuccess).not.toHaveBeenCalled()
})

it.each([
  () => Promise.reject(new TypeError('Network error')),
  () => Promise.resolve(new Response('{"role":"invalid"}')),
])('does not report success for a failed or malformed response', async (response) => {
  vi.stubGlobal('fetch', vi.fn(response))
  const onSuccess = renderForm('login')
  fireEvent.click(screen.getByRole('button', { name: 'Log in' }))
  expect((await screen.findByRole('alert')).textContent).toBe('The request could not be completed. Please try again.')
  expect(onSuccess).not.toHaveBeenCalled()
})
