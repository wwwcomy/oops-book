import { render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { HealthStatus } from './HealthStatus'

it('shows loading while the health request is pending', () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>(() => {})))
  render(<HealthStatus />)

  expect(screen.getByRole('status').textContent).toBe('Checking backend service...')
})

it('shows availability for the expected response', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
    new Response(JSON.stringify({ status: 'ok' }), { status: 200 }),
  ))
  render(<HealthStatus />)

  expect(await screen.findByText('Backend service is available.')).toBeTruthy()
  expect(fetch).toHaveBeenCalledWith('/api/health', expect.objectContaining({ signal: expect.any(AbortSignal) }))
})

it.each([
  ['network error', () => Promise.reject(new TypeError('Network error'))],
  ['HTTP error', () => Promise.resolve(new Response('error', { status: 503 }))],
  ['unexpected JSON', () => Promise.resolve(new Response('{"status":"error"}', { status: 200 }))],
  ['invalid JSON', () => Promise.resolve(new Response('not json', { status: 200 }))],
])('does not report success for %s', async (_case, response) => {
  vi.stubGlobal('fetch', vi.fn(response))
  render(<HealthStatus />)

  expect(await screen.findByText('Backend service status could not be confirmed.')).toBeTruthy()
})
