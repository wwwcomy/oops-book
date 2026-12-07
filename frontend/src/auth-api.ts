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
