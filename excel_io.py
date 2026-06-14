import os
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from storage import get_inventory, get_inbound_records, get_outbound_records, save_inventory, add_inbound_record
from config import MATERIAL_CATEGORIES, MATERIAL_UNITS, SAFETY_THRESHOLDS, EXCEL_DIR


def export_inventory_to_excel(filepath=None):
    if filepath is None:
        filename = f"库存台账_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(EXCEL_DIR, filename)

    wb = Workbook()

    ws1 = wb.active
    ws1.title = "当前库存"

    headers = ["材料名称", "当前库存", "单位", "单价(元)", "库存金额(元)", "安全阈值", "状态"]
    for col, header in enumerate(headers, 1):
        cell = ws1.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, size=11)
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.font = Font(bold=True, size=11, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    inventory = get_inventory()
    row = 2
    for mat in MATERIAL_CATEGORIES:
        data = inventory.get(mat, {})
        qty = data.get('quantity', 0)
        unit_price = data.get('unit_price', 0)
        threshold = SAFETY_THRESHOLDS.get(mat, 0)
        unit = MATERIAL_UNITS.get(mat, '')
        status = "正常" if qty >= threshold else "预警"
        total_value = round(qty * unit_price, 2)

        ws1.cell(row=row, column=1, value=mat)
        ws1.cell(row=row, column=2, value=qty)
        ws1.cell(row=row, column=3, value=unit)
        ws1.cell(row=row, column=4, value=unit_price)
        ws1.cell(row=row, column=5, value=total_value)
        ws1.cell(row=row, column=6, value=threshold)
        status_cell = ws1.cell(row=row, column=7, value=status)

        if status == "预警":
            red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            red_font = Font(color="9C0006", bold=True)
            for col in range(1, 8):
                ws1.cell(row=row, column=col).fill = red_fill
            status_cell.font = red_font

        row += 1

    for col in range(1, len(headers) + 1):
        ws1.column_dimensions[chr(64 + col)].width = 15

    ws2 = wb.create_sheet("入库记录")
    inbound_headers = ["记录ID", "材料名称", "供应商", "批次号", "数量", "单位", "单价(元)", "总金额(元)", "入库日期", "创建时间"]
    for col, header in enumerate(inbound_headers, 1):
        cell = ws2.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, size=11, color="FFFFFF")
        cell.fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    inbound_records = get_inbound_records()
    for i, record in enumerate(inbound_records, 2):
        ws2.cell(row=i, column=1, value=record.get('id', ''))
        ws2.cell(row=i, column=2, value=record.get('material', ''))
        ws2.cell(row=i, column=3, value=record.get('supplier', ''))
        ws2.cell(row=i, column=4, value=record.get('batch_no', ''))
        ws2.cell(row=i, column=5, value=record.get('quantity', ''))
        ws2.cell(row=i, column=6, value=MATERIAL_UNITS.get(record.get('material', ''), ''))
        ws2.cell(row=i, column=7, value=record.get('unit_price', ''))
        ws2.cell(row=i, column=8, value=record.get('total_amount', ''))
        ws2.cell(row=i, column=9, value=record.get('inbound_date', ''))
        ws2.cell(row=i, column=10, value=record.get('created_at', ''))

    for col in range(1, len(inbound_headers) + 1):
        ws2.column_dimensions[chr(64 + col)].width = 16

    ws3 = wb.create_sheet("出库记录")
    outbound_headers = ["记录ID", "材料名称", "领料班组", "使用部位", "数量", "单位", "单位成本(元)", "总成本(元)", "出库日期", "创建时间"]
    for col, header in enumerate(outbound_headers, 1):
        cell = ws3.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, size=11, color="FFFFFF")
        cell.fill = PatternFill(start_color="ED7D31", end_color="ED7D31", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    outbound_records = get_outbound_records()
    for i, record in enumerate(outbound_records, 2):
        ws3.cell(row=i, column=1, value=record.get('id', ''))
        ws3.cell(row=i, column=2, value=record.get('material', ''))
        ws3.cell(row=i, column=3, value=record.get('team', ''))
        ws3.cell(row=i, column=4, value=record.get('usage_location', ''))
        ws3.cell(row=i, column=5, value=record.get('quantity', ''))
        ws3.cell(row=i, column=6, value=MATERIAL_UNITS.get(record.get('material', ''), ''))
        ws3.cell(row=i, column=7, value=record.get('unit_cost', ''))
        ws3.cell(row=i, column=8, value=record.get('total_cost', ''))
        ws3.cell(row=i, column=9, value=record.get('outbound_date', ''))
        ws3.cell(row=i, column=10, value=record.get('created_at', ''))

    for col in range(1, len(outbound_headers) + 1):
        ws3.column_dimensions[chr(64 + col)].width = 16

    wb.save(filepath)
    return filepath


def import_initial_inventory(filepath):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"文件不存在: {filepath}")

    wb = load_workbook(filepath)
    ws = wb.active

    header_row = None
    for row_idx in range(1, min(ws.max_row + 1, 10)):
        row_values = [str(cell.value).strip() if cell.value is not None else '' for cell in ws[row_idx]]
        if '材料名称' in row_values or '材料' in row_values:
            header_row = row_idx
            break

    if header_row is None:
        raise ValueError("Excel中未找到'材料名称'表头，请检查文件格式")

    headers = [str(cell.value).strip() if cell.value is not None else '' for cell in ws[header_row]]

    def find_col(name_list):
        for name in name_list:
            if name in headers:
                return headers.index(name)
        return -1

    mat_col = find_col(['材料名称', '材料', '名称'])
    qty_col = find_col(['当前库存', '数量', '库存', '库存量'])
    price_col = find_col(['单价', '单价(元)', '单位价格'])

    if mat_col == -1 or qty_col == -1:
        raise ValueError("Excel必须包含'材料名称'和'数量'列")

    inventory = get_inventory()
    imported_count = 0
    errors = []

    for row_idx in range(header_row + 1, ws.max_row + 1):
        row = ws[row_idx]
        material = str(row[mat_col].value).strip() if row[mat_col].value else ''

        if not material or material not in MATERIAL_CATEGORIES:
            if material:
                errors.append(f"第{row_idx}行: 不支持的材料类别 '{material}'，已跳过")
            continue

        try:
            quantity = float(row[qty_col].value) if row[qty_col].value else 0.0
        except (ValueError, TypeError):
            errors.append(f"第{row_idx}行: 数量格式错误，已跳过")
            continue

        unit_price = 0.0
        if price_col >= 0:
            try:
                unit_price = float(row[price_col].value) if row[price_col].value else 0.0
            except (ValueError, TypeError):
                pass

        if quantity <= 0:
            continue

        current = inventory.get(material, {'quantity': 0.0, 'unit_price': 0.0})
        old_qty = current['quantity']
        old_price = current['unit_price']
        new_qty = old_qty + quantity

        if old_qty > 0 and unit_price > 0:
            new_price = (old_qty * old_price + quantity * unit_price) / new_qty
        elif unit_price > 0:
            new_price = unit_price
        else:
            new_price = old_price

        current['quantity'] = round(new_qty, 4)
        current['unit_price'] = round(new_price, 2)
        current['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        inventory[material] = current
        imported_count += 1

        if unit_price > 0:
            record = {
                'id': len(get_inbound_records()) + imported_count,
                'material': material,
                'supplier': '初始库存导入',
                'batch_no': f'INIT-{datetime.now().strftime("%Y%m%d")}',
                'quantity': quantity,
                'unit_price': unit_price,
                'total_amount': round(quantity * unit_price, 2),
                'inbound_date': datetime.now().strftime('%Y-%m-%d'),
                'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            add_inbound_record(record)

    save_inventory(inventory)
    return {
        'imported_count': imported_count,
        'errors': errors,
    }


def generate_import_template(filepath=None):
    if filepath is None:
        filename = "初始库存导入模板.xlsx"
        filepath = os.path.join(EXCEL_DIR, filename)

    wb = Workbook()
    ws = wb.active
    ws.title = "初始库存"

    headers = ["材料名称", "数量", "单位", "单价(元)", "备注"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, size=11, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    sample_data = [
        ["钢筋", 10.5, "吨", 4500.0, "示例数据，请删除后填写真实数据"],
        ["水泥", 15.0, "吨", 420.0, "示例数据，请删除后填写真实数据"],
    ]
    for i, row_data in enumerate(sample_data, 2):
        for j, val in enumerate(row_data, 1):
            ws.cell(row=i, column=j, value=val)

    ws2 = wb.create_sheet("材料类别说明")
    ws2.cell(row=1, column=1, value="支持的材料类别").font = Font(bold=True)
    ws2.cell(row=1, column=2, value="单位").font = Font(bold=True)
    ws2.cell(row=1, column=3, value="安全阈值").font = Font(bold=True)

    for i, mat in enumerate(MATERIAL_CATEGORIES, 2):
        ws2.cell(row=i, column=1, value=mat)
        ws2.cell(row=i, column=2, value=MATERIAL_UNITS.get(mat, ''))
        ws2.cell(row=i, column=3, value=SAFETY_THRESHOLDS.get(mat, 0))

    for col in range(1, 4):
        ws.column_dimensions[chr(64 + col)].width = 18
        ws2.column_dimensions[chr(64 + col)].width = 18

    wb.save(filepath)
    return filepath
