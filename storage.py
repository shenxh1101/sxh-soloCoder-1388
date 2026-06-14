import json
import os
from datetime import datetime
from config import (
    INVENTORY_FILE,
    INBOUND_FILE,
    OUTBOUND_FILE,
    COST_FILE,
    MATERIAL_CATEGORIES,
    SAFETY_THRESHOLDS,
)


def _read_json(file_path, default):
    if not os.path.exists(file_path):
        return default
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return default


def _write_json(file_path, data):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init_inventory():
    inventory = _read_json(INVENTORY_FILE, {})
    changed = False
    for mat in MATERIAL_CATEGORIES:
        if mat not in inventory:
            inventory[mat] = {
                'quantity': 0.0,
                'unit_price': 0.0,
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            changed = True
    if changed:
        _write_json(INVENTORY_FILE, inventory)
    return inventory


def get_inventory():
    inventory = _read_json(INVENTORY_FILE, {})
    for mat in MATERIAL_CATEGORIES:
        if mat not in inventory:
            inventory[mat] = {
                'quantity': 0.0,
                'unit_price': 0.0,
                'last_updated': '-',
            }
    return inventory


def save_inventory(inventory):
    _write_json(INVENTORY_FILE, inventory)


def get_inbound_records():
    return _read_json(INBOUND_FILE, [])


def add_inbound_record(record):
    records = get_inbound_records()
    records.append(record)
    _write_json(INBOUND_FILE, records)


def get_outbound_records():
    return _read_json(OUTBOUND_FILE, [])


def add_outbound_record(record):
    records = get_outbound_records()
    records.append(record)
    _write_json(OUTBOUND_FILE, records)


def get_cost_tracking():
    return _read_json(COST_FILE, {})


def save_cost_tracking(cost_data):
    _write_json(COST_FILE, cost_data)
