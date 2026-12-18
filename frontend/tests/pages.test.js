import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ActivityTable from '../src/components/ActivityTable.vue'
import IssueList from '../src/components/IssueList.vue'
import KpiTiles from '../src/components/KpiTiles.vue'
import { prefs } from '../src/i18n.js'
import ReportPage from '../src/pages/ReportPage.vue'
import UploadPage from '../src/pages/UploadPage.vue'
import { guard } from '../src/router.js'
import { session } from '../src/session.js'

vi.mock('vue-router', async (original) => ({
  ...(await original()), useRoute: () => ({ query: {} }), useRouter: () => ({ push: vi.fn() }),
}))

const kpis = {
  loans: 2e9, deposits: 4e9, loan_to_deposit: 0.5, npl_ratio: 0.02, overdue_ratio: 0.04, top10_share: 0.4,
  top10: [{ customer: 'Customer 001', loans: 2e9 }],
  by_industry: [{ name: 'Trade', loans: 2e9 }], by_grade: [{ name: 'Pass', loans: 2e9 }],
  by_currency: [{ name: 'SGD', loans: 2e9, deposits: 4e9 }], units_per_sgd: { SGD: 1, CNY: 5 },
}
const issue = { id: 7, kind: 'ledger_break', item: 'loans', currency: 'USD', file_cents: 100050, ledger_cents: 100000, note: '' }
const report = (status, more = {}) => ({
  id: 1, period: '2026-11', status, submission: 2, comment: null, submitted_by: 'Mei', decided_by: null, fx_date: '2026-11-30',
  rows: { loans: 1, deposits: 1 }, issues: [], kpis, previous: null, history: [], ...more,
})

function answerWith(status, body) {
  globalThis.fetch = vi.fn(async () => new Response(status === 204 ? null : JSON.stringify(body), { status }))
}
async function open(role, data) {
  session.user = { name: role, role }
  answerWith(200, data)
  const page = mount(ReportPage, { props: { id: '1' }, global: { stubs: { RouterLink: RouterLinkStub } } })
  await flushPromises()
  return page
}
const button = (page, text) => page.findAll('button').find((b) => b.text() === text)

beforeEach(() => { prefs.lang = 'en'; prefs.currency = 'SGD' })

describe('report page', () => {
  it('lets the checker approve, and return only with a comment', async () => {
    const page = await open('checker', report('submitted'))
    expect(button(page, 'Return to maker').attributes()).toHaveProperty('disabled')
    await page.find('input').setValue('Check USD')
    expect(button(page, 'Return to maker').attributes()).not.toHaveProperty('disabled')
    await button(page, 'Approve').trigger('click')
    expect(fetch).toHaveBeenCalledWith('/api/reports/1/approve', expect.objectContaining({ method: 'POST', body: '{"submission":2,"comment":"Check USD"}' }))
  })
  it('does not offer a decision to the maker or the viewer', async () => {
    for (const role of ['maker', 'viewer']) expect(button(await open(role, report('submitted')), 'Approve')).toBeUndefined()
  })
  it('blocks submitting until every issue is explained', async () => {
    const before = await open('maker', report('draft', { issues: [issue] }))
    expect(button(before, 'Submit for approval').attributes()).toHaveProperty('disabled')
    const after = await open('maker', report('draft', { issues: [{ ...issue, note: 'Booked late' }] }))
    expect(button(after, 'Submit for approval').attributes()).not.toHaveProperty('disabled')
  })
  it('shows a message when the server refuses', async () => {
    const page = await open('checker', report('submitted'))
    answerWith(409, { detail: { code: 'status_changed' } })
    await button(page, 'Approve').trigger('click')
    await flushPromises()
    expect(page.find('[role=alert]').text()).toContain('Someone else has already changed this report')
  })
})

describe('history', () => {
  it('shows each step in the language on screen', () => {
    prefs.lang = 'zh'
    const rows = [{ at: '2026-12-03T02:10:00+00:00', user: 'Mei', action: 'upload', detail: '180 loans, 280 deposits' }]
    expect(mount(ActivityTable, { props: { rows } }).find('tbody').text()).toContain('180 笔贷款，280 个存款账户')
  })
})

describe('issues', () => {
  const show = (data) => mount(IssueList, { props: { reportId: 1, issues: [data], editable: true } })
  it('says how far the file is from the ledger', async () => {
    expect(show(issue).text()).toContain('Loans in USD: the file is 0.50 higher than the ledger')
    prefs.lang = 'zh'
    expect(show(issue).text()).toContain('贷款（USD）：明细比总账多 0.50')
  })
  it('shows customer text as text, never as HTML', () => {
    const note = '<img src=x onerror=alert(1)>'
    const list = mount(IssueList, { props: { reportId: 1, issues: [{ ...issue, note }] } })
    expect(list.find('img').exists()).toBe(false)
    expect(list.text()).toContain(note)
  })
})

describe('figures', () => {
  it('compares with the month before and marks a higher NPL ratio as bad', () => {
    const previous = { period: '2026-10', kpis: { ...kpis, loans: 1.6e9, npl_ratio: 0.015 } }
    const tiles = mount(KpiTiles, { props: { kpis, previous } }).findAll('.tile')
    expect(tiles[0].text()).toMatch(/S\$2,000\.0m.*\+25\.0% vs Oct/)
    expect(tiles[3].find('.bad').text()).toContain('+0.50 pp')
  })
  it('changes to CNY', () => {
    prefs.currency = 'CNY'
    expect(mount(KpiTiles, { props: { kpis } }).find('.value').text()).toBe('CNY 10,000.0m')
  })
})

describe('upload page', () => {
  it('lists each mistake with its line', async () => {
    const page = mount(UploadPage)
    answerWith(422, { detail: { code: 'file_errors', total: 1, errors: [{ file: 'loans', line: 4, column: 'balance', code: 'negative', value: '-5' }] } })
    await page.find('form').trigger('submit')
    await flushPromises()
    expect(page.find('.error').text()).toBe('1 mistake found. Correct the file and upload again.')
    expect(page.find('tbody').text()).toContain('Cannot be below zero')
  })
})

describe('which page opens', () => {
  const to = (path, roles) => ({ path, fullPath: path, meta: roles ? { roles } : {} })
  it('depends on being signed in and on the role', async () => {
    session.loaded = true
    session.user = null
    expect(await guard(to('/reports'))).toEqual({ path: '/login', query: { next: '/reports' } })
    expect(await guard(to('/login'))).toBe(true)
    session.user = { role: 'viewer' }
    expect(await guard(to('/audit', ['maker', 'checker']))).toBe('/')
    expect(await guard(to('/login'))).toBe('/')
    session.user = { role: 'maker' }
    expect(await guard(to('/reports/new', ['maker']))).toBe(true)
  })
})
