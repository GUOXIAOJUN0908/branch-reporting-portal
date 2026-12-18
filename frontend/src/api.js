// One place for every call to the server. Errors carry a code, which i18n.js turns into a sentence.

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail.code)
    this.status = status
    this.code = detail.code
    this.detail = detail
  }
}

let onSignedOut = () => {}
export const whenSignedOut = (action) => { onSignedOut = action }

export async function api(method, path, body) {
  const options = { method }
  if (body instanceof FormData) options.body = body
  else if (body !== undefined) {
    options.body = JSON.stringify(body)
    options.headers = { 'Content-Type': 'application/json' }
  }
  let answer
  try {
    answer = await fetch(`/api${path}`, options)
  } catch {
    throw new ApiError(0, { code: 'no_connection' })
  }
  if (answer.status === 204) return null
  const data = await answer.json().catch(() => ({}))
  if (answer.ok) return data
  const detail = data.detail?.code ? data.detail : { code: 'unexpected' }
  if (detail.code === 'not_signed_in') onSignedOut()
  throw new ApiError(answer.status, detail)
}
