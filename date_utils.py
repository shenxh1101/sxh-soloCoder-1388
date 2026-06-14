import re
from datetime import datetime, date


def parse_date(date_str):
    if date_str is None:
        return None

    date_str = str(date_str).strip()
    if not date_str:
        return None

    formats = [
        '%Y-%m-%d',
        '%Y/%m/%d',
        '%Y年%m月%d日',
        '%Y.%m.%d',
        '%y-%m-%d',
        '%y/%m/%d',
        '%m-%d-%Y',
        '%m/%d/%Y',
        '%d-%m-%Y',
        '%d/%m/%Y',
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            continue

    m = re.match(r'^(\d{4})[-/年.](\d{1,2})[-/月.](\d{1,2})日?$', date_str)
    if m:
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            dt = date(year, month, day)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            pass

    m = re.match(r'^(\d{1,2})[-/月.](\d{1,2})[日号]?$', date_str)
    if m:
        today = date.today()
        month, day = int(m.group(1)), int(m.group(2))
        try:
            dt = date(today.year, month, day)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            pass

    raise ValueError(f"无法识别的日期格式: {date_str}。支持的格式如：2024-02-01、2024/2/1、2024年2月1日、2024.02.01")


def parse_date_to_datetime(date_str):
    date_str = parse_date(date_str)
    return datetime.strptime(date_str, '%Y-%m-%d')


def is_valid_date(date_str):
    try:
        parse_date(date_str)
        return True
    except (ValueError, TypeError):
        return False


def get_week_range(reference_date=None):
    if reference_date is None:
        ref = date.today()
    else:
        ref = parse_date_to_datetime(reference_date).date()

    weekday = ref.weekday()
    week_start = ref - __import__('datetime').timedelta(days=weekday)
    week_end = week_start + __import__('datetime').timedelta(days=6)
    return week_start.strftime('%Y-%m-%d'), week_end.strftime('%Y-%m-%d')


def get_month_range(year=None, month=None):
    if year is None or month is None:
        today = date.today()
        year = year or today.year
        month = month or today.month

    import calendar
    _, last_day = calendar.monthrange(year, month)
    month_start = date(year, month, 1).strftime('%Y-%m-%d')
    month_end = date(year, month, last_day).strftime('%Y-%m-%d')
    return month_start, month_end


def today_str():
    return date.today().strftime('%Y-%m-%d')
