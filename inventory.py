from datetime import datetime
from storage import (
    get_inventory,
    save_inventory,
    add_inbound_record,
    add_outbound_record,
    get_inbound_records,
    get_outbound_records,
    init_inventory,
)
from config import SAFETY_THRESHOLDS, MATERIAL_UNITS, MATERIAL_CATEGORIES
from date_utils import parse_date, today_str


def stock_in(material_name, supplier, batch_no, quantity, unit_price, inbound_date=None):
    if material_name not in MATERIAL_CATEGORIES:
        raise ValueError(f"不支持的材料类别: {material_name}")
    if quantity <= 0:
        raise ValueError("入库数量必须大于0")
    if unit_price <= 0:
        raise ValueError("单价必须大于0")

    if inbound_date is None:
        inbound_date = today_str()
    else:
        inbound_date = parse_date(inbound_date)

    inventory = get_inventory()
    current = inventory.get(material_name, {'quantity': 0.0, 'unit_price': 0.0})

    old_qty = current['quantity']
    old_price = current['unit_price']
    new_qty = old_qty + quantity

    if old_qty > 0:
        new_price = (old_qty * old_price + quantity * unit_price) / new_qty
    else:
        new_price = unit_price

    current['quantity'] = round(new_qty, 4)
    current['unit_price'] = round(new_price, 2)
    current['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    inventory[material_name] = current
    save_inventory(inventory)

    record = {
        'id': len(get_inbound_records()) + 1,
        'material': material_name,
        'supplier': supplier,
        'batch_no': batch_no,
        'quantity': quantity,
        'unit_price': unit_price,
        'total_amount': round(quantity * unit_price, 2),
        'inbound_date': inbound_date,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    add_inbound_record(record)
    return record


def stock_out(material_name, team, usage_location, quantity, outbound_date=None):
    if material_name not in MATERIAL_CATEGORIES:
        raise ValueError(f"不支持的材料类别: {material_name}")
    if quantity <= 0:
        raise ValueError("出库数量必须大于0")

    inventory = get_inventory()
    current = inventory.get(material_name, {'quantity': 0.0, 'unit_price': 0.0})

    if current['quantity'] < quantity:
        raise ValueError(
            f"库存不足！当前{material_name}库存: {current['quantity']} {MATERIAL_UNITS[material_name]}，"
            f"无法出库 {quantity} {MATERIAL_UNITS[material_name]}"
        )

    if outbound_date is None:
        outbound_date = today_str()
    else:
        outbound_date = parse_date(outbound_date)

    unit_price = current['unit_price']
    total_cost = round(quantity * unit_price, 2)

    current['quantity'] = round(current['quantity'] - quantity, 4)
    current['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    inventory[material_name] = current
    save_inventory(inventory)

    record = {
        'id': len(get_outbound_records()) + 1,
        'material': material_name,
        'team': team,
        'usage_location': usage_location,
        'quantity': quantity,
        'unit_cost': unit_price,
        'total_cost': total_cost,
        'outbound_date': outbound_date,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    add_outbound_record(record)
    return record


def query_inventory(material_name=None):
    inventory = get_inventory()
    if material_name:
        if material_name not in MATERIAL_CATEGORIES:
            raise ValueError(f"不支持的材料类别: {material_name}")
        return {material_name: inventory.get(material_name, {})}
    return inventory


def check_alerts():
    inventory = get_inventory()
    alerts = []
    for mat in MATERIAL_CATEGORIES:
        qty = inventory.get(mat, {}).get('quantity', 0)
        threshold = SAFETY_THRESHOLDS.get(mat, 0)
        if qty < threshold:
            alerts.append({
                'material': mat,
                'current_quantity': qty,
                'threshold': threshold,
                'shortage': round(threshold - qty, 4),
                'unit': MATERIAL_UNITS[mat],
            })
    return alerts


def check_material_sufficient(material_name, required_quantity):
    if material_name not in MATERIAL_CATEGORIES:
        raise ValueError(f"不支持的材料类别: {material_name}")
    inventory = get_inventory()
    current_qty = inventory.get(material_name, {}).get('quantity', 0)
    unit = MATERIAL_UNITS[material_name]
    is_sufficient = current_qty >= required_quantity
    shortage = max(0, round(required_quantity - current_qty, 4))
    unit_price = inventory.get(material_name, {}).get('unit_price', 0)
    suggested_purchase_cost = round(shortage * unit_price, 2) if unit_price > 0 else 0

    return {
        'material': material_name,
        'current_quantity': current_qty,
        'required_quantity': required_quantity,
        'unit': unit,
        'is_sufficient': is_sufficient,
        'shortage': shortage,
        'unit_price': unit_price,
        'suggested_purchase_cost': suggested_purchase_cost,
    }


def initialize_system():
    init_inventory()
