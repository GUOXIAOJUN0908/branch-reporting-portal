// Amounts, ratios, months and changes, in the language on screen.
import { prefs } from './i18n.js'

const number = (digits) => new Intl.NumberFormat('en-SG', { minimumFractionDigits: digits, maximumFractionDigits: digits })

// English reports count in millions, Chinese reports in 亿 (100 million)
export function money(value, currency = prefs.currency, lang = prefs.lang) {
  if (lang === 'zh') return `${number(2).format(value / 1e8)} 亿${currency === 'SGD' ? '新元' : '人民币'}`
  return `${currency === 'SGD' ? 'S$' : 'CNY '}${number(1).format(value / 1e6)}m`
}

export function shortMoney(value, lang = prefs.lang) {
  return lang === 'zh' ? `${+(value / 1e8).toFixed(1)}亿` : `${number(0).format(value / 1e6)}m`
}

export const cents = (value) => number(2).format(value / 100)
export const percent = (value, digits = 2) => (value === null ? '–' : `${(value * 100).toFixed(digits)}%`)

export function month(period, lang = prefs.lang, withYear = true) {
  const [year, m] = period.split('-').map(Number)
  if (lang === 'zh') return withYear ? `${year}年${m}月` : `${m}月`
  const name = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[m - 1]
  return withYear ? `${name} ${year}` : name
}

export const time = (iso, lang = prefs.lang) =>
  new Date(iso).toLocaleString(lang === 'zh' ? 'zh-CN' : 'en-GB', {
    year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false,
  })

// Amounts change in percent. Ratios change in percentage points.
export function change(now, before, isRatio, lang = prefs.lang) {
  if (now === null || before === null || before === undefined || (!isRatio && before === 0)) return null
  const value = isRatio ? (now - before) * 100 : (now / before - 1) * 100
  const digits = isRatio ? 2 : 1
  const rounded = Number(value.toFixed(digits)) || 0
  const unit = isRatio ? (lang === 'zh' ? ' 个百分点' : ' pp') : '%'
  return { direction: Math.sign(rounded), text: `${['−', '', '+'][Math.sign(rounded) + 1]}${Math.abs(rounded).toFixed(digits)}${unit}` }
}

export const toCurrency = (sgd, kpis, currency = prefs.currency) => sgd * kpis.units_per_sgd[currency]
