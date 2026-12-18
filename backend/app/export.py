"""Excel report for head office, with English and Chinese labels and amounts in SGD and CNY."""
import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

HEAD = PatternFill("solid", fgColor="1F3A5F")
MONEY, PERCENT = "#,##0", "0.00%"
INDUSTRY_ZH = {"Trade": "贸易", "Manufacturing": "制造业", "Real estate": "房地产", "Transport": "交通运输",
               "Construction": "建筑业", "Financial services": "金融服务"}
GRADE_ZH = {"Pass": "正常", "Special mention": "关注", "Substandard": "次级", "Doubtful": "可疑", "Loss": "损失"}
STATUS_ZH = {"draft": "草稿", "submitted": "待审批", "returned": "已退回", "approved": "已批准"}
ITEM_ZH = {"loans": "贷款", "deposits": "存款"}


def _write(sheet, row, values, number_format=None, bold=False, head=False):
    for column, value in enumerate(values, 1):
        cell = sheet.cell(row=row, column=column, value=value)
        if isinstance(value, str):
            cell.data_type = "s"  # text from users stays text, even if it starts with "="
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        elif number_format:
            cell.number_format = number_format
        if head:
            cell.font, cell.fill = Font(bold=True, color="FFFFFF"), HEAD
        elif bold:
            cell.font = Font(bold=True)


def workbook(report, kpis: dict, issues) -> bytes:
    cny = kpis["units_per_sgd"]["CNY"]
    book = Workbook()

    s = book.active
    s.title = "Summary 汇总"
    _write(s, 1, [f"Branch management report 分行管理报表  {report.period}"], bold=True)
    _write(s, 2, [f"Status 状态: {report.status} {STATUS_ZH[report.status]}"])
    _write(s, 3, [f"Rates 汇率: {report.fx_date}, 1 SGD = {cny} CNY. Simulated data 模拟数据"])
    _write(s, 5, ["Item 项目", "SGD 新元", "CNY 人民币"], head=True)
    row = 6
    for label, key in (("Total loans 贷款总额", "loans"), ("Total deposits 存款总额", "deposits"),
                       ("Non-performing loans 不良贷款", "npl"), ("Overdue 30 days or more 逾期 30 天以上", "overdue")):
        _write(s, row, [label, kpis[key], kpis[key] * cny], MONEY)
        row += 1
    row += 1
    _write(s, row, ["Ratio 比率", "Value 数值"], head=True)
    for label, key in (("Loan-to-deposit 存贷比", "loan_to_deposit"), ("NPL ratio 不良贷款率", "npl_ratio"),
                       ("Overdue ratio 逾期率", "overdue_ratio"), ("Top 10 borrowers 前十大客户占比", "top10_share")):
        row += 1
        _write(s, row, [label, kpis[key]], PERCENT)

    s = book.create_sheet("Breakdown 明细")
    row = 1
    for title, items, zh in (("Loans by industry 按行业", kpis["by_industry"], INDUSTRY_ZH),
                             ("Loans by grade 按五级分类", kpis["by_grade"], GRADE_ZH)):
        _write(s, row, [title, "SGD 新元", "CNY 人民币"], head=True)
        for i in items:
            row += 1
            _write(s, row, [f"{i['name']} {zh[i['name']]}", i["loans"], i["loans"] * cny], MONEY)
        row += 2
    _write(s, row, ["By currency, in SGD 按币种（折新元）", "Loans 贷款", "Deposits 存款"], head=True)
    for i in kpis["by_currency"]:
        row += 1
        _write(s, row, [i["name"], i["loans"], i["deposits"]], MONEY)

    s = book.create_sheet("Checks 检查")
    _write(s, 1, ["Issue 问题", "Explanation 说明"], head=True)
    for row, i in enumerate(issues, 2):
        d = i.data
        if i.kind == "ledger_break":
            gap = (d["file_cents"] - d["ledger_cents"]) / 100
            text = (f"{d['item']} {ITEM_ZH[d['item']]} {d['currency']}: file minus ledger 明细减总账 {gap:,.2f}")
        else:
            text = (f"{d['loan_id']}: {d['days_past_due']} days past due 逾期天数, "
                    f"graded 分类为 {d['grade']} {GRADE_ZH[d['grade']]}")
        _write(s, row, [text, i.note])
    if not issues:
        _write(s, 2, ["None 无", ""])

    for s in book.worksheets:
        s.column_dimensions["A"].width = 46
        for column in "BC":
            s.column_dimensions[column].width = 40 if s.title.startswith("Checks") else 20
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()
