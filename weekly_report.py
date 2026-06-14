from datetime import datetime
from storage import get_outbound_records, get_inbound_records
from config import MATERIAL_CATEGORIES, MATERIAL_UNITS, WEEKLY_REPORT_DIR
from date_utils import get_week_range, parse_date
from plan_management import get_all_team_plans, get_all_location_plans
import os


def _calculate_over_plans(consumption_dict, plans_dict, consumption_key='team'):
    over_list = []
    for name, consume_data in consumption_dict.items():
        plan = plans_dict.get(name)
        if not plan:
            continue
        plan_materials = plan.get('materials', {})
        material_overs = {}
        has_over = False
        total_over_qty = 0.0
        total_over_cost = 0.0

        for mat in MATERIAL_CATEGORIES:
            actual_qty = consume_data.get('materials', {}).get(mat, 0)
            planned_qty = plan_materials.get(mat, 0)
            if planned_qty <= 0:
                continue
            over_qty = max(0, actual_qty - planned_qty)
            if over_qty > 0:
                has_over = True
                unit_cost = consume_data.get('materials_unit_cost', {}).get(mat, 0)
                over_cost = over_qty * unit_cost
                material_overs[mat] = {
                    'planned': planned_qty,
                    'actual': actual_qty,
                    'over_qty': round(over_qty, 4),
                    'over_cost': round(over_cost, 2),
                    'over_rate': round((over_qty / planned_qty) * 100, 2) if planned_qty > 0 else 0,
                    'unit': MATERIAL_UNITS.get(mat, ''),
                }
                total_over_qty += over_qty
                total_over_cost += over_cost

        if has_over:
            over_list.append({
                'name': name,
                'total_over_qty': round(total_over_qty, 4),
                'total_over_cost': round(total_over_cost, 2),
                'material_overs': material_overs,
            })

    over_list.sort(key=lambda x: x['total_over_cost'], reverse=True)
    return over_list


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
    location_consumption = {}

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
                'materials_unit_cost': {},
            }
        team_consumption[team]['total_quantity'] += record['quantity']
        team_consumption[team]['total_cost'] += record['total_cost']
        if mat not in team_consumption[team]['materials']:
            team_consumption[team]['materials'][mat] = 0.0
        team_consumption[team]['materials'][mat] += record['quantity']
        team_consumption[team]['materials_unit_cost'][mat] = record.get('unit_cost', 0)

        location = record.get('usage_location', '')
        if location:
            if location not in location_consumption:
                location_consumption[location] = {
                    'total_quantity': 0.0,
                    'total_cost': 0.0,
                    'materials': {},
                    'materials_unit_cost': {},
                }
            location_consumption[location]['total_quantity'] += record['quantity']
            location_consumption[location]['total_cost'] += record['total_cost']
            if mat not in location_consumption[location]['materials']:
                location_consumption[location]['materials'][mat] = 0.0
            location_consumption[location]['materials'][mat] += record['quantity']
            location_consumption[location]['materials_unit_cost'][mat] = record.get('unit_cost', 0)

    sorted_teams = sorted(
        team_consumption.items(),
        key=lambda x: x[1]['total_cost'],
        reverse=True
    )

    total_inbound_cost = sum(r['total_amount'] for r in week_inbound)
    total_outbound_cost = sum(r['total_cost'] for r in week_outbound)

    team_plans = get_all_team_plans()
    location_plans = get_all_location_plans()
    team_overs = _calculate_over_plans(team_consumption, team_plans, 'team')
    location_overs = _calculate_over_plans(location_consumption, location_plans, 'location')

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
        'team_over_plans': team_overs,
        'location_over_plans': location_overs,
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

    lines.append("三、超计划用量班组统计")
    lines.append("-" * 40)
    if report['team_over_plans']:
        for i, item in enumerate(report['team_over_plans'], 1):
            lines.append(f"  {i}. {item['name']}班组  超支金额: ¥{item['total_over_cost']:.2f}")
            for mat, over_data in item['material_overs'].items():
                lines.append(
                    f"     - {mat}: 计划 {over_data['planned']:.2f}{over_data['unit']}，"
                    f"实际 {over_data['actual']:.2f}{over_data['unit']}，"
                    f"超量 {over_data['over_qty']:.2f}{over_data['unit']} "
                    f"(超{over_data['over_rate']:.1f}%) "
                    f"超支 ¥{over_data['over_cost']:.2f}"
                )
    else:
        lines.append("  暂无超计划班组（或未设置班组计划）")
    lines.append("")

    lines.append("四、超计划用量施工部位统计")
    lines.append("-" * 40)
    if report['location_over_plans']:
        for i, item in enumerate(report['location_over_plans'], 1):
            lines.append(f"  {i}. {item['name']}  超支金额: ¥{item['total_over_cost']:.2f}")
            for mat, over_data in item['material_overs'].items():
                lines.append(
                    f"     - {mat}: 计划 {over_data['planned']:.2f}{over_data['unit']}，"
                    f"实际 {over_data['actual']:.2f}{over_data['unit']}，"
                    f"超量 {over_data['over_qty']:.2f}{over_data['unit']} "
                    f"(超{over_data['over_rate']:.1f}%) "
                    f"超支 ¥{over_data['over_cost']:.2f}"
                )
    else:
        lines.append("  暂无超计划施工部位（或未设置部位计划）")
    lines.append("")

    lines.append("五、本周出入库汇总")
    lines.append("-" * 40)
    s = report['summary']
    lines.append(f"  入库次数: {s['total_inbound_count']}  入库金额: ¥{s['total_inbound_cost']:.2f}")
    lines.append(f"  出库次数: {s['total_outbound_count']}  出库金额: ¥{s['total_outbound_cost']:.2f}")
    lines.append("")
    lines.append("=" * 60)

    os.makedirs(WEEKLY_REPORT_DIR, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    return filepath
