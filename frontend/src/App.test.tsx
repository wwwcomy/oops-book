import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import App from './App'

it('opens practice from the root and navigates to management', async () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>(() => {})))
  render(<MemoryRouter initialEntries={['/']}><App /></MemoryRouter>)

  expect(await screen.findByRole('heading', { name: 'Practice' })).toBeTruthy()
  fireEvent.click(screen.getByRole('link', { name: 'Management' }))
  expect(await screen.findByRole('heading', { name: 'Management' })).toBeTruthy()
})
