import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { ticks } from '../src/chart.js'
import { change, money, month, percent, shortMoney, toCurrency } from '../src/format.js'
import { messages } from '../src/i18n.js'

describe('amounts, ratios and months', () => {
  it('counts in millions in English and in 亿 in Chinese', () => {
    expect(money(1_245_300_000, 'SGD', 'en')).toBe('S$1,245.3m')
    expect(money(1_245_300_000, 'SGD', 'zh')).toBe('12.45 亿新元')
    expect(money(6_480_500_000, 'CNY', 'zh')).toBe('64.81 亿人民币')
    expect(shortMoney(1_200_000_000, 'zh')).toBe('12亿')
  })
  it('converts with the rate of the month', () => {
    expect(toCurrency(100, { units_per_sgd: { SGD: 1, CNY: 5.15 } }, 'CNY')).toBeCloseTo(515)
  })
  it('shows a dash when a ratio cannot be calculated', () => expect(percent(null)).toBe('–'))
  it('names months', () => {
    expect(month('2026-01', 'en')).toBe('Jan 2026')
    expect(month('2026-11', 'zh')).toBe('2026年11月')
  })
})

describe('change from the month before', () => {
  it('uses percent for amounts and percentage points for ratios', () => {
    expect(change(110, 100, false, 'en')).toEqual({ direction: 1, text: '+10.0%' })
    expect(change(0.0281, 0.0284, true, 'en')).toEqual({ direction: -1, text: '−0.03 pp' })
  })
  it('has no direction when the change rounds to zero', () => {
    expect(change(100.001, 100, false, 'en')).toEqual({ direction: 0, text: '0.0%' })
  })
  it('is empty without a month to compare with', () => {
    expect(change(1, undefined, true)).toBeNull()
    expect(change(1, 0, false)).toBeNull()
  })
})

describe('chart axis', () => {
  it('uses round steps that cover the data', () => {
    expect(ticks(1104, 1655)).toEqual([1000, 1200, 1400, 1600, 1800])
    expect(ticks(0, 0.0586)).toEqual([0, 0.02, 0.04, 0.06])
  })
  it('works when every value is the same', () => {
    const t = ticks(5, 5)
    expect(t[0]).toBeLessThan(5)
    expect(t.at(-1)).toBeGreaterThan(5)
  })
})

describe('translations', () => {
  const backend = join(import.meta.dirname, '../../backend/app')
  const python = readdirSync(backend).filter((f) => f.endsWith('.py')).map((f) => readFileSync(join(backend, f), 'utf8')).join('\n')

  it('has the same texts in both languages', () => {
    expect(Object.keys(messages.zh).sort()).toEqual(Object.keys(messages.en).sort())
    expect(Object.keys(messages.zh.err).sort()).toEqual(Object.keys(messages.en.err).sort())
  })
  it('uses the same placeholders in both languages', () => {
    const names = (text) => (text.match(/\{\w+\}/g) ?? []).sort()
    for (const key in messages.en) if (key !== 'err') expect(names(messages.zh[key]), key).toEqual(names(messages.en[key]))
  })
  it('has a sentence for every error code of the server', () => {
    const codes = [...python.matchAll(/(?:Problem\(\d+, |"code": |ValueError\(|error\([^()]*?, )"([a-z][a-z0-9_]+)"/g)].map((m) => m[1])
    expect(new Set(codes).size).toBeGreaterThan(20)
    // file_errors has its own texts, which also say how many mistakes there are
    for (const code of new Set(codes)) if (code !== 'file_errors') expect(messages.en.err, code).toHaveProperty(code)
  })
})
