import type { Meeting, Summary } from '../types/meeting'

async function request<T>(
  path: string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(`/api${path}`, { signal })

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }

  return response.json() as Promise<T>
}

export function getMeetings(signal?: AbortSignal) {
  return request<Meeting[]>('/meetings', signal)
}

export function getSummary(signal?: AbortSignal) {
  return request<Summary>('/summary', signal)
}