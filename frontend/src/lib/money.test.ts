import { describe, expect, test } from 'vitest'
import { rupeesToPaise } from './money'

describe('rupeesToPaise', () => {
  test.each([
    ['1500', 150000],
    ['1500.5', 150050],
    ['1500.55', 150055],
    ['0.01', 1],
    ['0', 0],
    [' 25 ', 2500],
    ['100000', 10000000],
    ['.5', 50],
    ['19.99', 1999],
  ])('reads %j as %i paise, exactly', (text, paise) => {
    expect(rupeesToPaise(text)).toBe(paise)
  })

  test.each(['', '  ', 'abc', '1.234', '-5', '1e3', '12.'])('refuses %j', (text) => {
    expect(rupeesToPaise(text)).toBeNull()
  })
})
