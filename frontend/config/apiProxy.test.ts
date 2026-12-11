import { describe, expect, test } from 'vitest'
import { apiProxyTarget } from './apiProxy.ts'

describe("the dev server's /api proxy target", () => {
  test("defaults to the API on uvicorn's default port", () => {
    expect(apiProxyTarget({})).toBe('http://localhost:8000')
  })

  test('comes from API_PROXY_TARGET when it is set', () => {
    expect(apiProxyTarget({ API_PROXY_TARGET: 'http://127.0.0.1:8020' })).toBe(
      'http://127.0.0.1:8020',
    )
  })

  test('ignores a blank API_PROXY_TARGET', () => {
    expect(apiProxyTarget({ API_PROXY_TARGET: '  ' })).toBe('http://localhost:8000')
  })
})
