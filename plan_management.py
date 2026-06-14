import os
import json
from datetime import datetime
from config import MATERIAL_CATEGORIES, DATA_DIR

PLAN_FILE = os.path.join(DATA_DIR, 'material_plans.json')


def _read_plans():
    if not os.path.exists(PLAN_FILE):
        return {'teams': {}, 'locations': {}}
    try:
        with open(PLAN_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if 'teams' not in data:
                data['teams'] = {}
            if 'locations' not in data:
                data['locations'] = {}
            return data
    except (json.JSONDecodeError, IOError):
        return {'teams': {}, 'locations': {}}


def _write_plans(data):
    os.makedirs(os.path.dirname(PLAN_FILE), exist_ok=True)
    with open(PLAN_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def set_team_plan(team_name, material_plans, period_start=None, period_end=None, description=''):
    if not team_name:
        raise ValueError("班组名称不能为空")

    for mat in material_plans:
        if mat not in MATERIAL_CATEGORIES:
            raise ValueError(f"不支持的材料类别: {mat}")
        qty = material_plans[mat]
        if qty < 0:
            raise ValueError(f"{mat} 的计划数量不能为负数")

    plans = _read_plans()
    plans['teams'][team_name] = {
        'materials': {mat: float(qty) for mat, qty in material_plans.items()},
        'period_start': period_start,
        'period_end': period_end,
        'description': description,
        'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    _write_plans(plans)
    return plans['teams'][team_name]


def set_location_plan(location_name, material_plans, period_start=None, period_end=None, description=''):
    if not location_name:
        raise ValueError("施工部位名称不能为空")

    for mat in material_plans:
        if mat not in MATERIAL_CATEGORIES:
            raise ValueError(f"不支持的材料类别: {mat}")
        qty = material_plans[mat]
        if qty < 0:
            raise ValueError(f"{mat} 的计划数量不能为负数")

    plans = _read_plans()
    plans['locations'][location_name] = {
        'materials': {mat: float(qty) for mat, qty in material_plans.items()},
        'period_start': period_start,
        'period_end': period_end,
        'description': description,
        'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    _write_plans(plans)
    return plans['locations'][location_name]


def get_team_plan(team_name):
    plans = _read_plans()
    return plans['teams'].get(team_name)


def get_location_plan(location_name):
    plans = _read_plans()
    return plans['locations'].get(location_name)


def get_all_team_plans():
    plans = _read_plans()
    return plans['teams']


def get_all_location_plans():
    plans = _read_plans()
    return plans['locations']


def delete_team_plan(team_name):
    plans = _read_plans()
    if team_name in plans['teams']:
        del plans['teams'][team_name]
        _write_plans(plans)
        return True
    return False


def delete_location_plan(location_name):
    plans = _read_plans()
    if location_name in plans['locations']:
        del plans['locations'][location_name]
        _write_plans(plans)
        return True
    return False
