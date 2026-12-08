export type Account = {
  id: number
  email: string
  role: 'parent' | 'student' | 'administrator'
}

export async function authRequest(path: string, body: object, signal?: AbortSignal): Promise<Response> {
  return fetch(`/api/auth/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
}

export async function readAccount(response: Response): Promise<Account> {
  const body: unknown = await response.json()
  if (
    typeof body !== 'object' || body === null ||
    !('id' in body) || typeof body.id !== 'number' ||
    !('email' in body) || typeof body.email !== 'string' ||
    !('role' in body) ||
    (body.role !== 'student' && body.role !== 'parent' && body.role !== 'administrator')
  ) {
    throw new Error('Invalid account response')
  }
  return { id: body.id, email: body.email, role: body.role }
}

export async function isNotAuthenticated(response: Response): Promise<boolean> {
  if (response.status !== 401) return false
  const body: unknown = await response.json()
  if (
    typeof body !== 'object' || body === null ||
    !('detail' in body) || body.detail !== 'Not authenticated'
  ) {
    throw new Error('Unexpected unauthenticated response')
  }
  return true
}

export async function readSession(response: Response): Promise<Account | null> {
  if (await isNotAuthenticated(response)) return null
  if (!response.ok) throw new Error('Session request failed')
  return readAccount(response)
}
