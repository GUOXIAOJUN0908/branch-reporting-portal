# Specification

## Roles

| | Maker | Checker | Viewer (head office) |
|---|---|---|---|
| Upload files, explain issues, submit | Yes | | |
| Approve or return | | Yes | |
| See months that are not approved | Yes | Yes | |
| See approved months, download Excel | Yes | Yes | Yes |
| See the activity log of all months | Yes | Yes | |

## Workflow

```
draft ──submit──▶ submitted ──approve──▶ approved
  ▲                   │
  │                   └──return──▶ returned ──submit──▶ submitted
  └────── new upload ─────────────────┘
```

- A month can be uploaded again while it is a draft or returned. It is locked once it is submitted or approved.
- An explanation is kept after a new upload if exactly the same issue is still there.
- Submitting needs an explanation for every issue. Returning needs a comment.

## Files

CSV with a header row, in UTF-8, up to 5 MB each. Extra columns are ignored.

| File | Column | Rule | Stored in |
|---|---|---|---|
| loans | `loan_id` | Unique, up to 20 characters | `loans.loan_id` |
| | `customer` | Up to 120 characters | `loans.customer` |
| | `industry` | Trade, Manufacturing, Real estate, Transport, Construction, Financial services | `loans.industry` |
| | `currency` | SGD, USD, CNY, HKD, EUR | `loans.currency` |
| | `balance` | Zero or more, up to two decimals | `loans.balance_cents` |
| | `days_past_due` | Whole number | `loans.days_past_due` |
| | `grade` | Pass, Special mention, Substandard, Doubtful, Loss | `loans.grade` |
| deposits | `account_id` | Unique, up to 20 characters | `deposits.account_id` |
| | `customer`, `currency`, `balance` | Same as for loans | `deposits` |
| | `type` | Current, Savings, Fixed | `deposits.type` |
| ledger | `item` | loans or deposits, once for each currency | `ledger_totals.item` |
| | `currency`, `balance` | Same as for loans | `ledger_totals` |

## Checks

| Issue | Rule |
|---|---|
| `ledger_break` | The total of the file is not equal to the ledger, for one item and one currency |
| `grade_mismatch` | A loan is 90 or more days past due and graded Pass or Special mention |

## Figures

Each currency is added up in SQL, then converted to SGD at the month-end rate of the report.

| Figure | Definition |
|---|---|
| Loan-to-deposit ratio | Loans ÷ deposits |
| NPL ratio | Loans graded Substandard, Doubtful or Loss ÷ all loans |
| Overdue 30+ days | Loans 30 or more days past due ÷ all loans |
| Top 10 borrowers | Loans of the ten largest customers ÷ all loans |

On screen, amounts are compared with the last approved month in percent and ratios in percentage points. Amounts in CNY
use the rate of each month, so a change in CNY includes the movement of the exchange rate.

**Exchange rates** come from `data/fx_month_end.csv` if the month is there, otherwise from
`https://api.frankfurter.dev/v1`. If the last day of the month has no rate, the last business day before it is used, and
its date is shown. If no rate can be found, the upload is refused.

## API

All addresses start with `/api`. The session is a cookie that scripts on the page cannot read. It ends after 8 hours.

| Method and address | Role | Purpose |
|---|---|---|
| `POST /login`, `POST /logout`, `GET /me` | | Session |
| `GET /reports` | All | List of months |
| `POST /reports` | Maker | Upload `period`, `loans`, `deposits`, `ledger` as a form |
| `GET /reports/{id}` | All | Status, issues, figures, last approved month, history |
| `PUT /reports/{id}/issues/{issue_id}` | Maker | `{"note": "..."}` |
| `POST /reports/{id}/submit` | Maker | Send for approval |
| `POST /reports/{id}/approve` | Checker | `{"submission": 1, "comment": ""}` |
| `POST /reports/{id}/return` | Checker | `{"submission": 1, "comment": "..."}` |
| `GET /reports/{id}/export.xlsx` | All | Excel file, marked DRAFT until the month is approved |
| `GET /dashboard` | All | Figures of the last 12 approved months |
| `GET /audit` | Maker, checker | The last 200 entries of the activity log |
| `GET /health` | | `{"ok": true}` if the database answers |

`submission` is the number from `GET /reports/{id}`. If it is no longer the latest one, the answer is
409 `status_changed`.

Errors look like `{"detail": {"code": "issues_not_explained"}}`. `file_errors` also has a list of
`{file, line, column, code, value}`, with the first 200 mistakes, and their total number.

The server also publishes interactive API pages at `/docs`.
