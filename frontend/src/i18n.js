import { reactive, watch } from 'vue'

const en = {
  app: 'Branch Reporting Portal', simulated: 'Simulated data',
  dashboard: 'Dashboard', reports: 'Reports', audit: 'Activity log', signOut: 'Sign out',
  signIn: 'Sign in', username: 'Username', password: 'Password', otherLanguage: '中文', loading: 'Loading…',
  loans: 'Loans', deposits: 'Deposits', loan_to_deposit: 'Loan-to-deposit ratio', npl_ratio: 'NPL ratio',
  overdue_ratio: 'Overdue 30+ days', top10_share: 'Top 10 borrowers', ofLoans: 'of loans',
  approvedOnly: 'Approved months only. Rates on {date}: 1 SGD = {rate} CNY.',
  versus: 'vs {month}', balances: 'Loans and deposits', quality: 'Loan quality, share of loans',
  byIndustry: 'Loans by industry', byGrade: 'Loans by grade', byCurrency: 'By currency', currency: 'Currency',
  showTable: 'Show as table', noMonths: 'No approved month yet.', month: 'Month',
  status: 'Status', updated: 'Last change', issues: 'Issues', open: 'Open', uploadMonth: 'Upload a month',
  draft: 'Draft', submitted: 'Waiting for approval', returned: 'Returned', approved: 'Approved',
  uploadIntro: 'Choose the month and three CSV files. If a file has a mistake, nothing is saved.',
  loansFile: 'Loans file', depositsFile: 'Deposits file', ledgerFile: 'Ledger totals file', columns: 'Columns',
  upload: 'Upload and check', uploading: 'Checking…', mistakes: '{n} mistakes found. Correct the files and upload again.',
  oneMistake: '1 mistake found. Correct the file and upload again.',
  file: 'File', line: 'Line', column: 'Column', problem: 'Problem', value: 'Value',
  ledger: 'Ledger', shownFirst: 'The first {n} are shown.',
  rowsRead: '{loans} loans and {deposits} deposits. Rates on {date}.',
  checks: 'Checks', noIssues: 'The files match the ledger, and no late loan is graded as performing.',
  explainAll: 'Explain each issue before you submit.',
  ledger_break: '{item} in {currency}: the file is {gap} {direction} than the ledger',
  higher: 'higher', lower: 'lower', fileAndLedger: 'File {file}, ledger {ledger}',
  grade_mismatch: 'Loan {loan_id} is {days_past_due} days past due but graded {grade}',
  gradeRule: 'From 90 days, a loan should be graded Substandard or worse.',
  explanation: 'Explanation', save: 'Save', saved: 'Saved', notExplained: 'Not explained yet',
  submit: 'Submit for approval', approve: 'Approve', sendBack: 'Return to maker', comment: 'Comment',
  commentHint: 'Needed if you return the report', replaceFiles: 'Upload new files', excel: 'Download Excel',
  returnedBy: 'Returned by {name}: {comment}', approvedBy: 'Approved by {name}', waitingFor: 'Submitted by {name}',
  uploaded: '{loans} loans, {deposits} deposits', history: 'History', who: 'Who', action: 'Action', detail: 'Detail', when: 'When',
  act_upload: 'Uploaded files', act_explain: 'Explained an issue', act_submit: 'Submitted', act_approve: 'Approved', act_return: 'Returned', act_export: 'Downloaded Excel',
  Pass: 'Pass', 'Special mention': 'Special mention', Substandard: 'Substandard', Doubtful: 'Doubtful', Loss: 'Loss',
  Trade: 'Trade', Manufacturing: 'Manufacturing', 'Real estate': 'Real estate', Transport: 'Transport',
  Construction: 'Construction', 'Financial services': 'Financial services',
  err: {
    wrong_login: 'The username or password is wrong.', not_signed_in: 'Please sign in again.',
    not_allowed: 'Your role cannot do this.', not_found: 'This report was not found.',
    no_connection: 'The server cannot be reached. Try again.', unexpected: 'Something went wrong. Try again.',
    bad_period: 'Choose a month.', month_not_over: 'This month is not over yet.',
    locked: 'This month has been submitted or approved, so it cannot be changed.',
    status_changed: 'Someone else has already changed this report. Reload the page.',
    issues_not_explained: 'Some issues have no explanation yet.', comment_needed: 'Write a comment so the maker knows what to correct.',
    own_report: 'You cannot decide on a report that you submitted.',
    rates_unavailable: 'The exchange rates could not be loaded. Nothing was saved. Try again later.',
    file_too_big: 'A file is larger than 5 MB.',
    missing_column: 'This column is missing', empty: 'Nothing filled in', negative: 'Cannot be below zero',
    not_a_number: 'Not a number', not_a_whole_number: 'Not a whole number', too_many_decimals: 'More than two decimals',
    too_large: 'Too large', too_long: 'Too long', unknown_value: 'Not an allowed value', duplicate: 'Appears twice',
    no_rows: 'The file has no rows', not_utf8: 'Save the file as CSV UTF-8',
  },
}

const zh = {
  app: '分行报表系统', simulated: '模拟数据',
  dashboard: '看板', reports: '报表', audit: '操作记录', signOut: '退出',
  signIn: '登录', username: '用户名', password: '密码', otherLanguage: 'English', loading: '加载中…',
  loans: '贷款', deposits: '存款', loan_to_deposit: '存贷比', npl_ratio: '不良贷款率',
  overdue_ratio: '逾期 30 天以上', top10_share: '前十大客户', ofLoans: '占贷款',
  approvedOnly: '只显示已批准的月份。{date} 汇率：1 新元 = {rate} 人民币。',
  versus: '较{month}', balances: '贷款和存款', quality: '贷款质量（占贷款比例）',
  byIndustry: '贷款按行业', byGrade: '贷款按五级分类', byCurrency: '按币种', currency: '币种',
  showTable: '显示为表格', noMonths: '还没有已批准的月份。', month: '月份',
  status: '状态', updated: '最近更新', issues: '问题', open: '打开', uploadMonth: '上传月度数据',
  draft: '草稿', submitted: '待审批', returned: '已退回', approved: '已批准',
  uploadIntro: '选择月份和三个 CSV 文件。只要有一处错误，就不会保存任何数据。',
  loansFile: '贷款文件', depositsFile: '存款文件', ledgerFile: '总账余额文件', columns: '需要的列',
  upload: '上传并检查', uploading: '检查中…', mistakes: '发现 {n} 处错误。请改正后重新上传。',
  oneMistake: '发现 1 处错误。请改正后重新上传。',
  file: '文件', line: '行', column: '列', problem: '问题', value: '内容',
  ledger: '总账', shownFirst: '只显示前 {n} 处。',
  rowsRead: '{loans} 笔贷款，{deposits} 个存款账户。汇率日期 {date}。',
  checks: '检查结果', noIssues: '明细与总账一致，也没有逾期贷款被错分为正常或关注。',
  explainAll: '提交前，请逐条说明原因。',
  ledger_break: '{item}（{currency}）：明细比总账{direction} {gap}',
  higher: '多', lower: '少', fileAndLedger: '明细 {file}，总账 {ledger}',
  grade_mismatch: '贷款 {loan_id} 已逾期 {days_past_due} 天，但分类为{grade}',
  gradeRule: '逾期 90 天起，应分为次级或更差。',
  explanation: '说明', save: '保存', saved: '已保存', notExplained: '尚未说明',
  submit: '提交审批', approve: '批准', sendBack: '退回', comment: '意见',
  commentHint: '退回时必须填写', replaceFiles: '重新上传文件', excel: '下载 Excel',
  returnedBy: '{name} 退回：{comment}', approvedBy: '{name} 已批准', waitingFor: '{name} 已提交',
  uploaded: '{loans} 笔贷款，{deposits} 个存款账户', history: '历史记录', who: '操作人', action: '操作', detail: '详情', when: '时间',
  act_upload: '上传文件', act_explain: '填写说明', act_submit: '提交', act_approve: '批准', act_return: '退回', act_export: '下载 Excel',
  Pass: '正常', 'Special mention': '关注', Substandard: '次级', Doubtful: '可疑', Loss: '损失',
  Trade: '贸易', Manufacturing: '制造业', 'Real estate': '房地产', Transport: '交通运输',
  Construction: '建筑业', 'Financial services': '金融服务',
  err: {
    wrong_login: '用户名或密码不正确。', not_signed_in: '请重新登录。',
    not_allowed: '你的角色不能进行这个操作。', not_found: '找不到这份报表。',
    no_connection: '无法连接服务器，请重试。', unexpected: '出错了，请重试。',
    bad_period: '请选择月份。', month_not_over: '这个月还没有结束。',
    locked: '这个月已提交或已批准，不能再修改。',
    status_changed: '其他人已经更改了这份报表，请刷新页面。',
    issues_not_explained: '还有问题没有说明原因。', comment_needed: '请填写意见，说明需要改什么。',
    own_report: '不能审批自己提交的报表。',
    rates_unavailable: '无法取得汇率，没有保存任何数据。请稍后再试。',
    file_too_big: '有文件超过 5 MB。',
    missing_column: '缺少这一列', empty: '没有填写', negative: '不能小于零',
    not_a_number: '不是数字', not_a_whole_number: '不是整数', too_many_decimals: '小数超过两位',
    too_large: '数值过大', too_long: '内容过长', unknown_value: '不在允许的范围内', duplicate: '重复',
    no_rows: '文件没有数据', not_utf8: '请把文件另存为 CSV UTF-8 格式',
  },
}

export const messages = { en, zh }

const stored = (key, allowed) => {
  const value = globalThis.localStorage?.getItem(key)
  return allowed.includes(value) ? value : allowed[0]
}
export const prefs = reactive({ lang: stored('lang', ['en', 'zh']), currency: stored('currency', ['SGD', 'CNY']) })
watch(prefs, () => {
  localStorage.setItem('lang', prefs.lang)
  localStorage.setItem('currency', prefs.currency)
})
watch(() => prefs.lang, (lang) => { document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en' }, { immediate: true })

const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, name) => values[name] ?? '')
export const t = (key, values = {}) => fill(messages[prefs.lang][key] ?? key, values)
export const errorText = (code) => messages[prefs.lang].err[code] ?? messages[prefs.lang].err.unexpected
