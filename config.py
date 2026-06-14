import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
EXCEL_DIR = os.path.join(BASE_DIR, 'excel_files')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(EXCEL_DIR, exist_ok=True)

INVENTORY_FILE = os.path.join(DATA_DIR, 'inventory.json')
INBOUND_FILE = os.path.join(DATA_DIR, 'inbound_records.json')
OUTBOUND_FILE = os.path.join(DATA_DIR, 'outbound_records.json')
COST_FILE = os.path.join(DATA_DIR, 'cost_tracking.json')

MATERIAL_CATEGORIES = ['钢筋', '水泥', '砂石', '砖块', '防水卷材']

SAFETY_THRESHOLDS = {
    '钢筋': 5.0,
    '水泥': 10.0,
    '砂石': 20.0,
    '砖块': 50.0,
    '防水卷材': 30.0,
}

MATERIAL_UNITS = {
    '钢筋': '吨',
    '水泥': '吨',
    '砂石': '立方米',
    '砖块': '千块',
    '防水卷材': '卷',
}

WEEKLY_REPORT_DIR = os.path.join(BASE_DIR, 'reports')
os.makedirs(WEEKLY_REPORT_DIR, exist_ok=True)
