import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from storage import get_inbound_records, get_outbound_records, get_inventory
from config import MATERIAL_CATEGORIES, MATERIAL_UNITS, SAFETY_THRESHOLDS, EXCEL_DIR, WEEKLY_REPORT_DIR
from date_utils import get_month_range, parse_date


def generate_monthly_report(year=None, month=None):
    month_start, month_end = get_month_range(year, month)
    inbound_records = get_inbound_records()
    outbound_records = get_outbound_records()
    inventory = get_inventory()

    month_inbound = [
        r for r in inbound_records
        if month_start <= r['inbound_date'] <= month_end
    ]
    month_outbound = [
        r for r in outbound_records
        if month_start <= r['outbound_date'] <= month_end
    ]

    monthly_data = {}
    for mat in MATERIAL_CATEGORIES:
        monthly_data[mat] = {
            'beginning_qty': 0.0,
            'beginning_value': 0.0,
            'inbound_qty': 0.0,
            'inbound_amount': 0.0,
            'outbound_qty': 0.0,
            'outbound_cost': 0.0,
            'ending_qty': 0.0,
            'ending_value': 0.0,
            'unit': MATERIAL_UNITS.get(mat, ''),
        }

    for record in month_inbound:
        mat = record['material']
        if mat in monthly_data:
            monthly_data[mat]['inbound_qty'] += record['quantity']
            monthly_data[mat]['inbound_amount'] += record['total_amount']

    for record in month_outbound:
        mat = record['material']
        if mat in monthly_data:
            monthly_data[mat]['outbound_qty'] += record['quantity']
            monthly_data[mat]['outbound_cost'] += record['total_cost']

    for mat in MATERIAL_CATEGORIES:
        inv = inventory.get(mat, {})
        ending_qty = inv.get('quantity', 0)
        unit_price = inv.get('unit_price', 0)
        ending_value = round(ending_qty * unit_price, 2)

        monthly_data[mat]['ending_qty'] = ending_qty
        monthly_data[mat]['ending_value'] = ending_value

        beginning_qty = ending_qty - monthly_data[mat]['inbound_qty'] + monthly_data[mat]['outbound_qty']
        if beginning_qty < 0:
            beginning_qty = 0
        monthly_data[mat]['beginning_qty'] = round(beginning_qty, 4)
        monthly_data[mat]['beginning_value'] = round(
            monthly_data[mat]['ending_value'] - monthly_data[mat]['inbound_amount'] + monthly_data[mat]['outbound_cost'], 2
        )

    total_inbound_amount = sum(d['inbound_amount'] for d in monthly_data.values())
    total_outbound_cost = sum(d['outbound_cost'] for d in monthly_data.values())
    total_ending_value = sum(d['ending_value'] for d in monthly_data.values())

    team_stats = {}
    location_stats = {}
    for record in month_outbound:
        team = record['team']
        if team not in team_stats:
            team_stats[team] = {'total_cost': 0.0, 'total_qty': 0.0, 'materials': {}}
        team_stats[team]['total_cost'] += record['total_cost']
        team_stats[team]['total_qty'] += record['quantity']
        mat = record['material']
        if mat not in team_stats[team]['materials']:
            team_stats[team]['materials'][mat] = 0.0
        team_stats[team]['materials'][mat] += record['quantity']

        loc = record.get('usage_location', '')
        if loc:
            if loc not in location_stats:
                location_stats[loc] = {'total_cost': 0.0, 'total_qty': 0.0}
            location_stats[loc]['total_cost'] += record['total_cost']
            location_stats[loc]['total_qty'] += record['quantity']

    sorted_teams = sorted(team_stats.items(), key=lambda x: x[1]['total_cost'], reverse=True)

    report = {
        'year': int(month_start[:4]),
        'month': int(month_start[5:7]),
        'month_start': month_start,
        'month_end': month_end,
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'materials': monthly_data,
        'summary': {
            'total_inbound_amount': round(total_inbound_amount, 2),
            'total_outbound_cost': round(total_outbound_cost, 2),
            'total_ending_value': round(total_ending_value, 2),
            'inbound_count': len(month_inbound),
            'outbound_count': len(month_outbound),
        },
        'team_ranking': [
            {
                'rank': idx + 1,
                'team': team,
                'total_cost': round(data['total_cost'], 2),
                'total_qty': round(data['total_qty'], 4),
                'materials': {k: round(v, 4) for k, v in data['materials'].items()},
            }
            for idx, (team, data) in enumerate(sorted_teams)
        ],
    }

    return report


def export_monthly_report_excel(report, filepath=None):
    if filepath is None:
        filename = f"月度汇总报表_{report['year']}年{report['month']:02d}月.xlsx"
        filepath = os.path.join(EXCEL_DIR, filename)

    wb = Workbook()

    ws = wb.active
    ws.title = "月度汇总"

    title_font = Font(bold=True, size=14, color="FFFFFF")
    title_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(bold=True, size=11, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    total_font = Font(bold=True, size=11)
    total_fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
    alert_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    alert_font = Font(color="9C0006", bold=True)
    center_align = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin'),
    )

    ws.merge_cells('A1:I1')
    title_cell = ws['A1']
    title_cell.value = f"工地材料月度汇总报表 - {report['year']}年{report['month']}月"
    title_cell.font = title_font
    title_cell.fill = title_fill
    title_cell.alignment = center_align
    ws.row_dimensions[1].height = 30

    ws['A2'] = f"统计周期: {report['month_start']} 至 {report['month_end']}"
    ws['A2'].font = Font(italic=True, size=10)
    ws.merge_cells('A2:I2')

    headers = ['材料名称', '单位', '月初库存', '月初金额(元)',
               '本月入库量', '本月入库金额(元)',
               '本月出库量', '本月出库金额(元)',
               '月末库存', '月末金额(元)', '安全阈值', '状态']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border

    row = 5
    for mat in MATERIAL_CATEGORIES:
        data = report['materials'][mat]
        threshold = SAFETY_THRESHOLDS.get(mat, 0)
        is_alert = data['ending_qty'] < threshold

        values = [
            mat,
            data['unit'],
            round(data['beginning_qty'], 4),
            round(data['beginning_value'], 2),
            round(data['inbound_qty'], 4),
            round(data['inbound_amount'], 2),
            round(data['outbound_qty'], 4),
            round(data['outbound_cost'], 2),
            round(data['ending_qty'], 4),
            round(data['ending_value'], 2),
            threshold,
            '预警' if is_alert else '正常',
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.border = thin_border
            if col == 1:
                cell.alignment = Alignment(horizontal='left', vertical='center')
            else:
                cell.alignment = center_align
            if is_alert:
                cell.fill = alert_fill
                if col == 12:
                    cell.font = alert_font

        row += 1

    total_row = row
    ws.cell(row=total_row, column=1, value='合计').font = total_font
    ws.cell(row=total_row, column=1).fill = total_fill
    ws.cell(row=total_row, column=1).border = thin_border

    total_cols = [
        (4, sum(d['beginning_value'] for d in report['materials'].values())),
        (6, sum(d['inbound_amount'] for d in report['materials'].values())),
        (8, sum(d['outbound_cost'] for d in report['materials'].values())),
        (10, sum(d['ending_value'] for d in report['materials'].values())),
    ]
    for col, val in total_cols:
        cell = ws.cell(row=total_row, column=col, value=round(val, 2))
        cell.font = total_font
        cell.fill = total_fill
        cell.border = thin_border
        cell.alignment = center_align

    for col in range(2, 13):
        if col not in [4, 6, 8, 10]:
            ws.cell(row=total_row, column=col).fill = total_fill
            ws.cell(row=total_row, column=col).border = thin_border

    col_widths = [12, 8, 12, 14, 12, 16, 12, 16, 12, 14, 10, 8]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws2 = wb.create_sheet("班组消耗排行")
    ws2['A1'] = f"月度班组消耗排行 - {report['year']}年{report['month']}月"
    ws2['A1'].font = title_font
    ws2['A1'].fill = title_fill
    ws2.merge_cells('A1:E1')
    ws2['A1'].alignment = center_align
    ws2.row_dimensions[1].height = 25

    team_headers = ['排名', '班组名称', '消耗总量', '消耗金额(元)', '主要材料']
    for col, header in enumerate(team_headers, 1):
        cell = ws2.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border

    for i, team_data in enumerate(report['team_ranking'], 4):
        mat_detail = ', '.join(f"{k}:{v:.2f}" for k, v in team_data['materials'].items())
        values = [team_data['rank'], team_data['team'], team_data['total_qty'],
                  team_data['total_cost'], mat_detail]
        for col, val in enumerate(values, 1):
            cell = ws2.cell(row=i, column=col, value=val)
            cell.border = thin_border
            cell.alignment = center_align if col != 5 else Alignment(horizontal='left', vertical='center', wrap_text=True)

    for col, w in enumerate([8, 16, 12, 14, 30], 1):
        ws2.column_dimensions[get_column_letter(col)].width = w

    ws3 = wb.create_sheet("出入库汇总")
    ws3['A1'] = "本月出入库汇总"
    ws3['A1'].font = Font(bold=True, size=12)
    ws3.merge_cells('A1:B1')

    summary_items = [
        ('入库次数', report['summary']['inbound_count']),
        ('入库总金额(元)', round(report['summary']['total_inbound_amount'], 2)),
        ('出库次数', report['summary']['outbound_count']),
        ('出库总金额(元)', round(report['summary']['total_outbound_cost'], 2)),
        ('月末库存总金额(元)', round(report['summary']['total_ending_value'], 2)),
        ('生成时间', report['generated_at']),
    ]
    for i, (label, value) in enumerate(summary_items, 3):
        ws3.cell(row=i, column=1, value=label).font = Font(bold=True)
        ws3.cell(row=i, column=2, value=value)

    ws3.column_dimensions['A'].width = 20
    ws3.column_dimensions['B'].width = 25

    os.makedirs(EXCEL_DIR, exist_ok=True)
    wb.save(filepath)
    return filepath


def save_monthly_report_text(report):
    filename = f"monthly_report_{report['year']}_{report['month']:02d}.txt"
    filepath = os.path.join(WEEKLY_REPORT_DIR, filename)

    lines = []
    lines.append("=" * 70)
    lines.append(f"                工地材料月度汇总报表 - {report['year']}年{report['month']}月")
    lines.append("=" * 70)
    lines.append(f"统计周期: {report['month_start']} 至 {report['month_end']}")
    lines.append(f"生成时间: {report['generated_at']}")
    lines.append("-" * 70)
    lines.append("")

    header = f"{'材料名称':<8} {'单位':<6} {'月初库存':<12} {'月初金额':<12} {'本月入库':<12} {'入库金额':<12} {'本月出库':<12} {'出库金额':<12} {'月末库存':<12} {'月末金额':<12} {'状态'}"
    lines.append(header)
    lines.append("-" * 120)

    for mat in MATERIAL_CATEGORIES:
        d = report['materials'][mat]
        threshold = SAFETY_THRESHOLDS.get(mat, 0)
        status = "⚠预警" if d['ending_qty'] < threshold else "正常"
        lines.append(
            f"{mat:<8} {d['unit']:<6} {d['beginning_qty']:<12.4f} {d['beginning_value']:<12.2f} "
            f"{d['inbound_qty']:<12.4f} {d['inbound_amount']:<12.2f} "
            f"{d['outbound_qty']:<12.4f} {d['outbound_cost']:<12.2f} "
            f"{d['ending_qty']:<12.4f} {d['ending_value']:<12.2f} {status}"
        )

    lines.append("")
    s = report['summary']
    lines.append(f"  入库总金额: ¥{s['total_inbound_amount']:.2f}")
    lines.append(f"  出库总金额: ¥{s['total_outbound_cost']:.2f}")
    lines.append(f"  月末库存总金额: ¥{s['total_ending_value']:.2f}")
    lines.append("")

    lines.append("班组消耗排行:")
    lines.append("-" * 40)
    if report['team_ranking']:
        for item in report['team_ranking']:
            mat_detail = ", ".join(f"{k}:{v:.2f}" for k, v in item['materials'].items())
            lines.append(
                f"  第{item['rank']}名 - {item['team']}  ¥{item['total_cost']:.2f}  [{mat_detail}]"
            )
    else:
        lines.append("  本月暂无出库记录")

    lines.append("")
    lines.append("=" * 70)

    os.makedirs(WEEKLY_REPORT_DIR, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    return filepath
