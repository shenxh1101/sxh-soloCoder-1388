from datetime import datetime, timedelta
from storage import get_outbound_records, get_inbound_records
from config import MATERIAL_CATEGORIES, MATERIAL_UNITS, WEEKLY_REPORT_DIR
import os


def get_week_range(reference_date=None):
    if reference_date is None:
        reference_date = datetime.now()
    else:
        reference_date = datetime.strptime(reference_date, '%Y-%m-%d')

    weekday = reference_date.weekday()
    week_start = reference_date - timedelta(days=weekday)
    week_end = week_start + timedelta(days=6)
    return week_start.strftime('%Y-%m-%d'), week_end.strftime('%Y-%m-%d')


def generate_weekly_report(reference_date=None):
    week_start, week_end = get_week_range(reference_date)
    outbound_records = get_outbound_records()
    inbound_records = get_inbound_records()

    week_outbound = [
        r for r in outbound_records
        if week_start <= r['outbound_date'] <= week_end
    ]

    week_inbound = [
        r for r in inbound_records
        if week_start <= r['inbound_date'] <= week_end
    ]

    material_consumption = {}
    team_consumption = {}

    for mat in MATERIAL_CATEGORIES:
        material_consumption[mat] = {
            'quantity': 0.0,
            'total_cost': 0.0,
            'unit': MATERIAL_UNITS[mat],
        }

    for record in week_outbound:
        mat = record['material']
        if mat in material_consumption:
            material_consumption[mat]['quantity'] += record['quantity']
            material_consumption[mat]['total_cost'] += record['total_cost']

        team = record['team']
        if team not in team_consumption:
            team_consumption[team] = {
                'total_quantity': 0.0,
                'total_cost': 0.0,
                'materials': {},
            }
        team_consumption[team]['total_quantity'] += record['quantity']
        team_consumption[team]['total_cost'] += record['total_cost']
        if mat not in team_consumption[team]['materials']:
            team_consumption[team]['materials'][mat] = 0.0
        team_consumption[team]['materials'][mat] += record['quantity']

    sorted_teams = sorted(
        team_consumption.items(),
        key=lambda x: x[1]['total_cost'],
        reverse=True
    )

    total_inbound_cost = sum(r['total_amount'] for r in week_inbound)
    total_outbound_cost = sum(r['total_cost'] for r in week_outbound)

    report = {
        'week_start': week_start,
        'week_end': week_end,
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'material_consumption': material_consumption,
        'team_ranking': [
            {
                'rank': idx + 1,
                'team': team,
                'total_quantity': round(data['total_quantity'], 4),
                'total_cost': round(data['total_cost'], 2),
                'materials': {k: round(v, 4) for k, v in data['materials'].items()},
            }
            for idx, (team, data) in enumerate(sorted_teams)
        ],
        'summary': {
            'total_inbound_count': len(week_inbound),
            'total_inbound_cost': round(total_inbound_cost, 2),
            'total_outbound_count': len(week_outbound),
            'total_outbound_cost': round(total_outbound_cost, 2),
        },
    }

    return report


def save_weekly_report_text(report):
    filename = f"weekly_report_{report['week_start']}_{report['week_end']}.txt"
    filepath = os.path.join(WEEKLY_REPORT_DIR, filename)

    lines = []
    lines.append("=" * 60)
    lines.append("           工地材料库存周报")
    lines.append("=" * 60)
    lines.append(f"统计周期: {report['week_start']} 至 {report['week_end']}")
    lines.append(f"生成时间: {report['generated_at']}")
    lines.append("-" * 60)
    lines.append("")
    lines.append("一、各类材料消耗统计")
    lines.append("-" * 40)
    for mat, data in report['material_consumption'].items():
        lines.append(
            f"  {mat}: {data['quantity']:.4f} {data['unit']}  "
            f"消耗金额: ¥{data['total_cost']:.2f}"
        )
    lines.append("")
    lines.append("二、班组消耗排行（按消耗金额降序）")
    lines.append("-" * 40)
    if report['team_ranking']:
        for item in report['team_ranking']:
            mat_detail = ", ".join(
                f"{k}:{v:.2f}" for k, v in item['materials'].items()
            )
            lines.append(
                f"  第{item['rank']}名 - {item['team']}班组  "
                f"消耗金额: ¥{item['total_cost']:.2f}  "
                f"[{mat_detail}]"
            )
    else:
        lines.append("  本周暂无出库记录")
    lines.append("")
    lines.append("三、本周出入库汇总")
    lines.append("-" * 40)
    s = report['summary']
    lines.append(f"  入库次数: {s['total_inbound_count']}  入库金额: ¥{s['total_inbound_cost']:.2f}")
    lines.append(f"  出库次数: {s['total_outbound_count']}  出库金额: ¥{s['total_outbound_cost']:.2f}")
    lines.append("")
    lines.append("=" * 60)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    return filepath
