import sys
import os

if sys.platform.startswith('win'):
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
    except Exception:
        pass

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

try:
    from colorama import init, Fore, Style, Back
    init(autoreset=True)
    COLOR_AVAILABLE = True
except ImportError:
    COLOR_AVAILABLE = False

    class _DummyFore:
        RED = ''
        GREEN = ''
        YELLOW = ''
        BLUE = ''
        MAGENTA = ''
        CYAN = ''
        WHITE = ''
        LIGHTRED_EX = ''
        LIGHTGREEN_EX = ''
        LIGHTYELLOW_EX = ''
        LIGHTBLUE_EX = ''

    class _DummyStyle:
        BRIGHT = ''
        RESET_ALL = ''
        DIM = ''

    class _DummyBack:
        RED = ''
        GREEN = ''
        YELLOW = ''

    Fore = _DummyFore()
    Style = _DummyStyle()
    Back = _DummyBack()


from inventory import (
    stock_in,
    stock_out,
    query_inventory,
    check_alerts,
    check_material_sufficient,
    initialize_system,
)
from weekly_report import generate_weekly_report, save_weekly_report_text
from excel_io import export_inventory_to_excel, import_initial_inventory, generate_import_template
from config import MATERIAL_CATEGORIES, MATERIAL_UNITS, SAFETY_THRESHOLDS, EXCEL_DIR, WEEKLY_REPORT_DIR
from date_utils import get_week_range, parse_date
from plan_management import (
    set_team_plan,
    set_location_plan,
    get_all_team_plans,
    get_all_location_plans,
    delete_team_plan,
    delete_location_plan,
    get_team_plan,
    get_location_plan,
)
from concrete_mix import list_available_grades, calculate_concrete_materials
from monthly_report import generate_monthly_report, export_monthly_report_excel, save_monthly_report_text


def cprint(text, color=Fore.WHITE, style=Style.BRIGHT, end='\n'):
    if COLOR_AVAILABLE:
        print(f"{style}{color}{text}{Style.RESET_ALL}", end=end)
    else:
        print(text, end=end)


def print_header():
    os.system('cls' if os.name == 'nt' else 'clear')
    if COLOR_AVAILABLE:
        print(Back.CYAN + Fore.WHITE + Style.BRIGHT + "=" * 60 + Style.RESET_ALL)
        print(Back.CYAN + Fore.WHITE + Style.BRIGHT + "           工地材料库存与预警管理系统 v2.0             " + Style.RESET_ALL)
        print(Back.CYAN + Fore.WHITE + Style.BRIGHT + "=" * 60 + Style.RESET_ALL)
    else:
        print("=" * 60)
        print("           工地材料库存与预警管理系统 v2.0             ")
        print("=" * 60)
    print()


def print_menu():
    cprint("【主菜单】", Fore.CYAN)
    print()
    print(f"  {Fore.YELLOW}1.{Style.RESET_ALL} 材料入库")
    print(f"  {Fore.YELLOW}2.{Style.RESET_ALL} 材料出库")
    print(f"  {Fore.YELLOW}3.{Style.RESET_ALL} 查询库存")
    print(f"  {Fore.YELLOW}4.{Style.RESET_ALL} 安全预警检查")
    print(f"  {Fore.YELLOW}5.{Style.RESET_ALL} 生成周报")
    print(f"  {Fore.YELLOW}6.{Style.RESET_ALL} 月度汇总报表")
    print(f"  {Fore.YELLOW}7.{Style.RESET_ALL} 计划领料量管理")
    print(f"  {Fore.YELLOW}8.{Style.RESET_ALL} 缺料提醒（混凝土浇筑测算）")
    print(f"  {Fore.YELLOW}9.{Style.RESET_ALL} 导出库存台账 (Excel)")
    print(f"  {Fore.YELLOW}10.{Style.RESET_ALL} 导入初始库存 (Excel)")
    print(f"  {Fore.YELLOW}11.{Style.RESET_ALL} 生成导入模板")
    print(f"  {Fore.RED}0.{Style.RESET_ALL} 退出系统")
    print()


def pause():
    print()
    if COLOR_AVAILABLE:
        input(f"{Fore.LIGHTBLACK_EX}按回车键继续...{Style.RESET_ALL}")
    else:
        input("按回车键继续...")


def show_alerts_banner():
    alerts = check_alerts()
    if alerts:
        print()
        if COLOR_AVAILABLE:
            print(Back.RED + Fore.WHITE + Style.BRIGHT + "  ⚠ 预警提示 " + Style.RESET_ALL, end=' ')
        else:
            print("  ⚠ 预警提示 ", end=' ')
        cprint(f"有 {len(alerts)} 种材料库存低于安全阈值！", Fore.RED)
        for alert in alerts:
            cprint(
                f"    - {alert['material']}: 当前 {alert['current_quantity']:.4f} {alert['unit']}，"
                f"低于安全阈值 {alert['threshold']} {alert['unit']}，"
                f"缺口 {alert['shortage']:.4f} {alert['unit']}",
                Fore.LIGHTRED_EX
            )
        print()


def do_stock_in():
    print_header()
    cprint("【材料入库】", Fore.CYAN, Style.BRIGHT)
    print()
    print("支持的材料类别:")
    for i, mat in enumerate(MATERIAL_CATEGORIES, 1):
        print(f"  {i}. {mat} ({MATERIAL_UNITS[mat]})")
    print()

    try:
        choice = input("请选择材料编号 (1-5): ").strip()
        if not choice.isdigit() or int(choice) < 1 or int(choice) > 5:
            cprint("无效的选择！", Fore.RED)
            pause()
            return
        material = MATERIAL_CATEGORIES[int(choice) - 1]

        supplier = input("请输入供应商名称: ").strip()
        if not supplier:
            cprint("供应商名称不能为空！", Fore.RED)
            pause()
            return

        batch_no = input("请输入批次号: ").strip()
        if not batch_no:
            cprint("批次号不能为空！", Fore.RED)
            pause()
            return

        quantity_str = input(f"请输入入库数量 ({MATERIAL_UNITS[material]}): ").strip()
        try:
            quantity = float(quantity_str)
        except ValueError:
            cprint("数量格式错误！", Fore.RED)
            pause()
            return

        price_str = input(f"请输入单价 (元/{MATERIAL_UNITS[material]}): ").strip()
        try:
            unit_price = float(price_str)
        except ValueError:
            cprint("单价格式错误！", Fore.RED)
            pause()
            return

        date_str = input("请输入入库日期 (回车默认为今天，支持 2024-2-1、2024/2/1 等格式): ").strip()
        if not date_str:
            date_str = None

        record = stock_in(material, supplier, batch_no, quantity, unit_price, date_str)
        cprint("\n入库成功！", Fore.GREEN)
        print(f"  材料: {record['material']}")
        print(f"  供应商: {record['supplier']}")
        print(f"  批次号: {record['batch_no']}")
        print(f"  数量: {record['quantity']} {MATERIAL_UNITS[material]}")
        print(f"  单价: ¥{record['unit_price']:.2f}")
        print(f"  总金额: ¥{record['total_amount']:.2f}")
        print(f"  入库日期: {record['inbound_date']}")

    except ValueError as e:
        cprint(f"错误: {e}", Fore.RED)

    pause()


def do_stock_out():
    print_header()
    cprint("【材料出库】", Fore.CYAN, Style.BRIGHT)
    print()
    print("支持的材料类别:")
    for i, mat in enumerate(MATERIAL_CATEGORIES, 1):
        inv = query_inventory(mat)
        qty = inv[mat].get('quantity', 0)
        print(f"  {i}. {mat} (库存: {qty:.4f} {MATERIAL_UNITS[mat]})")
    print()

    try:
        choice = input("请选择材料编号 (1-5): ").strip()
        if not choice.isdigit() or int(choice) < 1 or int(choice) > 5:
            cprint("无效的选择！", Fore.RED)
            pause()
            return
        material = MATERIAL_CATEGORIES[int(choice) - 1]

        team = input("请输入领料班组名称: ").strip()
        if not team:
            cprint("班组名称不能为空！", Fore.RED)
            pause()
            return

        usage_location = input("请输入使用部位: ").strip()
        if not usage_location:
            cprint("使用部位不能为空！", Fore.RED)
            pause()
            return

        quantity_str = input(f"请输入出库数量 ({MATERIAL_UNITS[material]}): ").strip()
        try:
            quantity = float(quantity_str)
        except ValueError:
            cprint("数量格式错误！", Fore.RED)
            pause()
            return

        date_str = input("请输入出库日期 (回车默认为今天，支持 2024-2-1、2024/2/1 等格式): ").strip()
        if not date_str:
            date_str = None

        record = stock_out(material, team, usage_location, quantity, date_str)
        cprint("\n出库成功！", Fore.GREEN)
        print(f"  材料: {record['material']}")
        print(f"  领料班组: {record['team']}")
        print(f"  使用部位: {record['usage_location']}")
        print(f"  数量: {record['quantity']} {MATERIAL_UNITS[material]}")
        print(f"  单位成本: ¥{record['unit_cost']:.2f}")
        print(f"  总成本: ¥{record['total_cost']:.2f}")
        print(f"  出库日期: {record['outbound_date']}")

    except ValueError as e:
        cprint(f"错误: {e}", Fore.RED)

    pause()


def do_query_inventory():
    print_header()
    cprint("【库存查询】", Fore.CYAN, Style.BRIGHT)
    print()

    choice = input("查询全部材料(回车) 或 输入材料名称查询: ").strip()
    print()

    try:
        if choice:
            inventory = query_inventory(choice)
        else:
            inventory = query_inventory()
    except ValueError as e:
        cprint(f"错误: {e}", Fore.RED)
        pause()
        return

    alerts = check_alerts()
    alert_materials = [a['material'] for a in alerts]

    cprint(f"{'材料名称':<10} {'当前库存':<15} {'单位':<8} {'单价(元)':<12} {'库存金额(元)':<15} {'状态'}", Fore.YELLOW)
    print("-" * 80)

    for mat in MATERIAL_CATEGORIES:
        if mat not in inventory:
            continue
        data = inventory[mat]
        qty = data.get('quantity', 0)
        unit = MATERIAL_UNITS.get(mat, '')
        price = data.get('unit_price', 0)
        total_value = round(qty * price, 2)
        is_alert = mat in alert_materials

        status_text = "🔴 预警" if is_alert else "🟢 正常"
        status_color = Fore.RED if is_alert else Fore.GREEN

        if is_alert and COLOR_AVAILABLE:
            line = f"{Fore.RED}{mat:<10} {qty:<15.4f} {unit:<8} {price:<12.2f} {total_value:<15.2f} {status_text}{Style.RESET_ALL}"
            print(line)
        else:
            print(f"{mat:<10} {qty:<15.4f} {unit:<8} {price:<12.2f} {total_value:<15.2f} ", end='')
            cprint(status_text, status_color)

    pause()


def do_check_alerts():
    print_header()
    cprint("【安全预警检查】", Fore.CYAN, Style.BRIGHT)
    print()

    alerts = check_alerts()

    if not alerts:
        cprint("✅ 所有材料库存均在安全阈值以上，状态良好！", Fore.GREEN)
        print()
        for mat in MATERIAL_CATEGORIES:
            inv = query_inventory(mat)
            qty = inv[mat].get('quantity', 0)
            threshold = SAFETY_THRESHOLDS.get(mat, 0)
            print(f"  {mat}: {qty:.4f} {MATERIAL_UNITS[mat]} (阈值: {threshold} {MATERIAL_UNITS[mat]})")
    else:
        cprint(f"⚠ 发现 {len(alerts)} 种材料库存低于安全阈值：", Fore.RED)
        print()
        for i, alert in enumerate(alerts, 1):
            print(f"  {i}. {alert['material']}")
            print(f"     当前库存: {alert['current_quantity']:.4f} {alert['unit']}")
            print(f"     安全阈值: {alert['threshold']} {alert['unit']}")
            print(f"     缺口数量: {alert['shortage']:.4f} {alert['unit']}")
            print()

    pause()


def do_weekly_report():
    print_header()
    cprint("【生成周报】", Fore.CYAN, Style.BRIGHT)
    print()

    date_str = input("请输入参考日期 (YYYY-MM-DD，回车默认为本周): ").strip()
    if not date_str:
        date_str = None

    try:
        report = generate_weekly_report(date_str)
    except Exception as e:
        cprint(f"生成周报失败: {e}", Fore.RED)
        pause()
        return

    week_start, week_end = get_week_range(date_str)

    print()
    cprint(f"📅 统计周期: {week_start} 至 {week_end}", Fore.YELLOW)
    print()

    cprint("一、各类材料消耗统计", Fore.CYAN)
    print("-" * 50)
    for mat, data in report['material_consumption'].items():
        print(f"  {mat}: {data['quantity']:.4f} {data['unit']}  "
              f"消耗金额: ¥{data['total_cost']:.2f}")

    print()
    cprint("二、班组消耗排行（按消耗金额降序）", Fore.CYAN)
    print("-" * 50)
    if report['team_ranking']:
        for item in report['team_ranking']:
            mat_detail = ", ".join(f"{k}:{v:.2f}" for k, v in item['materials'].items())
            rank_str = f"第{item['rank']}名"
            if item['rank'] == 1:
                rank_color = Fore.RED
            elif item['rank'] == 2:
                rank_color = Fore.YELLOW
            elif item['rank'] == 3:
                rank_color = Fore.CYAN
            else:
                rank_color = Fore.WHITE

            cprint(f"  {rank_str} - {item['team']}班组", rank_color, end='')
            print(f"  消耗金额: ¥{item['total_cost']:.2f}  [{mat_detail}]")
    else:
        print("  本周暂无出库记录")

    print()
    cprint("三、超计划用量班组统计", Fore.CYAN)
    print("-" * 50)
    if report['team_over_plans']:
        for i, item in enumerate(report['team_over_plans'], 1):
            cprint(f"  {i}. {item['name']}班组  超支金额: ¥{item['total_over_cost']:.2f}", Fore.RED)
            for mat, over_data in item['material_overs'].items():
                print(
                    f"     - {mat}: 计划{over_data['planned']:.2f}{over_data['unit']}，"
                    f"实际{over_data['actual']:.2f}{over_data['unit']}，"
                    f"超{over_data['over_qty']:.2f}{over_data['unit']} "
                    f"(超{over_data['over_rate']:.1f}%) "
                    f"超支¥{over_data['over_cost']:.2f}"
                )
    else:
        print("  暂无超计划班组（或未设置班组计划）")

    print()
    cprint("四、超计划用量施工部位统计", Fore.CYAN)
    print("-" * 50)
    if report['location_over_plans']:
        for i, item in enumerate(report['location_over_plans'], 1):
            cprint(f"  {i}. {item['name']}  超支金额: ¥{item['total_over_cost']:.2f}", Fore.RED)
            for mat, over_data in item['material_overs'].items():
                print(
                    f"     - {mat}: 计划{over_data['planned']:.2f}{over_data['unit']}，"
                    f"实际{over_data['actual']:.2f}{over_data['unit']}，"
                    f"超{over_data['over_qty']:.2f}{over_data['unit']} "
                    f"(超{over_data['over_rate']:.1f}%) "
                    f"超支¥{over_data['over_cost']:.2f}"
                )
    else:
        print("  暂无超计划施工部位（或未设置部位计划）")

    print()
    cprint("五、本周出入库汇总", Fore.CYAN)
    print("-" * 50)
    s = report['summary']
    print(f"  入库次数: {s['total_inbound_count']}  入库金额: ¥{s['total_inbound_cost']:.2f}")
    print(f"  出库次数: {s['total_outbound_count']}  出库金额: ¥{s['total_outbound_cost']:.2f}")

    print()
    save_choice = input("是否保存周报到文件？(y/n): ").strip().lower()
    if save_choice == 'y':
        filepath = save_weekly_report_text(report)
        cprint(f"\n周报已保存至: {filepath}", Fore.GREEN)

    pause()


def do_export_excel():
    print_header()
    cprint("【导出库存台账】", Fore.CYAN, Style.BRIGHT)
    print()

    try:
        filepath = export_inventory_to_excel()
        cprint(f"✅ 导出成功！文件已保存至:", Fore.GREEN)
        print(f"  {filepath}")
    except Exception as e:
        cprint(f"导出失败: {e}", Fore.RED)

    pause()


def do_import_excel():
    print_header()
    cprint("【导入初始库存】", Fore.CYAN, Style.BRIGHT)
    print()
    cprint("提示: 如需要导入模板，请在主菜单选择第9项", Fore.YELLOW)
    print()

    filepath = input("请输入Excel文件路径: ").strip().strip('"')
    if not filepath:
        cprint("未输入文件路径！", Fore.RED)
        pause()
        return

    if not os.path.exists(filepath):
        alt_path = os.path.join(EXCEL_DIR, filepath)
        if os.path.exists(alt_path):
            filepath = alt_path
        else:
            cprint(f"文件不存在: {filepath}", Fore.RED)
            pause()
            return

    try:
        result = import_initial_inventory(filepath)
        cprint(f"\n✅ 导入完成！成功导入 {result['imported_count']} 条记录", Fore.GREEN)
        if result['errors']:
            cprint(f"\n⚠ 以下行出现问题（已跳过）:", Fore.YELLOW)
            for err in result['errors']:
                print(f"  - {err}")
    except Exception as e:
        cprint(f"导入失败: {e}", Fore.RED)

    pause()


def do_shortage_reminder():
    print_header()
    cprint("【缺料提醒 - 混凝土浇筑测算】", Fore.CYAN, Style.BRIGHT)
    print()
    print("请输入混凝土浇筑计划所需的材料量，系统将检查库存是否充足。")
    print()

    materials_needed = {}
    print("按回车跳过不需要的材料")
    print()

    for mat in MATERIAL_CATEGORIES:
        unit = MATERIAL_UNITS[mat]
        qty_str = input(f"需要 {mat} 多少 {unit}？(回车跳过): ").strip()
        if qty_str:
            try:
                qty = float(qty_str)
                if qty > 0:
                    materials_needed[mat] = qty
            except ValueError:
                cprint(f"  数量格式错误，已跳过 {mat}", Fore.YELLOW)

    if not materials_needed:
        cprint("未输入任何材料需求。", Fore.YELLOW)
        pause()
        return

    print()
    cprint("【库存检查结果】", Fore.YELLOW)
    print("-" * 60)

    all_sufficient = True
    total_shortage_cost = 0

    for mat, needed in materials_needed.items():
        result = check_material_sufficient(mat, needed)
        unit = result['unit']

        if result['is_sufficient']:
            status = "✅ 充足"
            color = Fore.GREEN
        else:
            status = "❌ 不足"
            color = Fore.RED
            all_sufficient = False
            total_shortage_cost += result['suggested_purchase_cost']

        cprint(f"\n{mat}", Fore.CYAN)
        print(f"  当前库存: {result['current_quantity']:.4f} {unit}")
        print(f"  需要数量: {result['required_quantity']:.4f} {unit}")
        print(f"  状态: ", end='')
        cprint(status, color)

        if not result['is_sufficient']:
            cprint(f"  缺口数量: {result['shortage']:.4f} {unit}", Fore.LIGHTRED_EX)
            if result['unit_price'] > 0:
                cprint(f"  建议采购金额: ¥{result['suggested_purchase_cost']:.2f} "
                       f"(按当前单价 ¥{result['unit_price']:.2f}/{unit} 估算)", Fore.LIGHTRED_EX)

    print()
    print("-" * 60)
    if all_sufficient:
        cprint("🎉 所有材料库存充足，可以按计划施工！", Fore.GREEN)
    else:
        cprint(f"⚠ 存在材料缺口，建议采购总金额约: ¥{total_shortage_cost:.2f}", Fore.RED)

    pause()


def do_shortage_reminder():
    print_header()
    cprint("【缺料提醒 - 混凝土浇筑测算】", Fore.CYAN, Style.BRIGHT)
    print()
    print(f"  {Fore.YELLOW}1.{Style.RESET_ALL} 手工输入材料数量")
    print(f"  {Fore.YELLOW}2.{Style.RESET_ALL} 按浇筑方量和配比自动换算")
    print()

    mode = input("请选择模式 (1-2，回车=1): ").strip()
    if not mode:
        mode = '1'

    if mode == '2':
        _do_shortage_by_mix_ratio()
    else:
        _do_shortage_manual()

    pause()


def _do_shortage_manual():
    print()
    cprint("模式一：手工输入材料数量", Fore.YELLOW)
    print("-" * 50)

    materials_needed = {}
    print("按回车跳过不需要的材料")
    print()

    for mat in MATERIAL_CATEGORIES:
        unit = MATERIAL_UNITS[mat]
        qty_str = input(f"需要 {mat} 多少 {unit}？(回车跳过): ").strip()
        if qty_str:
            try:
                qty = float(qty_str)
                if qty > 0:
                    materials_needed[mat] = qty
            except ValueError:
                cprint(f"  数量格式错误，已跳过 {mat}", Fore.YELLOW)

    _print_shortage_result(materials_needed)


def _do_shortage_by_mix_ratio():
    print()
    cprint("模式二：按浇筑方量和配比自动换算", Fore.YELLOW)
    print("-" * 50)
    print()

    grades = list_available_grades()
    cprint("可选混凝土强度等级：", Fore.CYAN)
    for i, g in enumerate(grades, 1):
        print(f"  {i}. {g['code']} - {g['name']} ({g['description']})")
    print()

    choice = input("请选择强度等级编号 (1-{}，回车=C30): ".format(len(grades))).strip()
    if not choice or not choice.isdigit() or int(choice) < 1 or int(choice) > len(grades):
        grade_idx = 3
    else:
        grade_idx = int(choice) - 1

    grade_code = grades[grade_idx]['code']

    vol_str = input(f"请输入计划浇筑方量 (立方米): ").strip()
    try:
        volume = float(vol_str)
        if volume <= 0:
            raise ValueError
    except ValueError:
        cprint("方量格式错误！", Fore.RED)
        return

    result = calculate_concrete_materials(grade_code, volume)

    print()
    cprint(f"配比方案: {result['mix_ratio']['name']}", Fore.CYAN)
    print(f"  说明: {result['description']}")
    print(f"  浇筑方量: {volume} 立方米")
    print()

    materials_needed = {}
    cprint("材料需求明细:", Fore.CYAN)
    print("-" * 50)
    for mat, data in result['materials'].items():
        materials_needed[mat] = data['quantity']
        print(f"  {mat}: {data['quantity']:.4f} {data['unit']}")
        if 'sand_qty' in data:
            print(f"    - 砂: {data['sand_qty']:.4f} 立方米")
            print(f"    - 石: {data['stone_qty']:.4f} 立方米")

    print()
    _print_shortage_result(materials_needed)


def _print_shortage_result(materials_needed):
    if not materials_needed:
        cprint("未输入任何材料需求。", Fore.YELLOW)
        return

    print()
    cprint("【库存检查结果】", Fore.YELLOW)
    print("-" * 60)

    all_sufficient = True
    total_shortage_cost = 0

    for mat, needed in materials_needed.items():
        result = check_material_sufficient(mat, needed)
        unit = result['unit']

        if result['is_sufficient']:
            status = "✅ 充足"
            color = Fore.GREEN
        else:
            status = "❌ 不足"
            color = Fore.RED
            all_sufficient = False
            total_shortage_cost += result['suggested_purchase_cost']

        cprint(f"\n{mat}", Fore.CYAN)
        print(f"  当前库存: {result['current_quantity']:.4f} {unit}")
        print(f"  需要数量: {result['required_quantity']:.4f} {unit}")
        print(f"  状态: ", end='')
        cprint(status, color)

        if not result['is_sufficient']:
            cprint(f"  缺口数量: {result['shortage']:.4f} {unit}", Fore.LIGHTRED_EX)
            if result['unit_price'] > 0:
                cprint(f"  建议采购金额: ¥{result['suggested_purchase_cost']:.2f} "
                       f"(按当前单价 ¥{result['unit_price']:.2f}/{unit} 估算)", Fore.LIGHTRED_EX)

    print()
    print("-" * 60)
    if all_sufficient:
        cprint("🎉 所有材料库存充足，可以按计划施工！", Fore.GREEN)
    else:
        cprint(f"⚠ 存在材料缺口，建议采购总金额约: ¥{total_shortage_cost:.2f}", Fore.RED)


def do_monthly_report():
    print_header()
    cprint("【月度汇总报表】", Fore.CYAN, Style.BRIGHT)
    print()

    year_month_str = input("请输入月份 (YYYY-MM，回车默认为本月): ").strip()
    year = None
    month = None
    if year_month_str:
        try:
            parts = year_month_str.replace('/', '-').split('-')
            if len(parts) == 2:
                year = int(parts[0])
                month = int(parts[1])
            else:
                raise ValueError
        except ValueError:
            cprint("月份格式错误，将使用本月。", Fore.YELLOW)
            year = None
            month = None

    try:
        report = generate_monthly_report(year, month)
    except Exception as e:
        cprint(f"生成月报失败: {e}", Fore.RED)
        pause()
        return

    print()
    cprint(f"📅 {report['year']}年{report['month']}月 汇总报表", Fore.YELLOW)
    print(f"统计周期: {report['month_start']} 至 {report['month_end']}")
    print()

    cprint("一、材料收发存汇总", Fore.CYAN)
    print("-" * 100)
    header = f"{'材料':<6} {'单位':<6} {'月初库存':<10} {'月初金额':<12} {'入库量':<10} {'入库金额':<12} {'出库量':<10} {'出库金额':<12} {'月末库存':<10} {'月末金额':<12} {'状态'}"
    cprint(header, Fore.YELLOW)
    print("-" * 100)

    for mat in MATERIAL_CATEGORIES:
        d = report['materials'][mat]
        threshold = SAFETY_THRESHOLDS.get(mat, 0)
        is_alert = d['ending_qty'] < threshold
        status = "🔴预警" if is_alert else "🟢正常"

        line = (f"{mat:<6} {d['unit']:<6} {d['beginning_qty']:<10.4f} {d['beginning_value']:<12.2f} "
                f"{d['inbound_qty']:<10.4f} {d['inbound_amount']:<12.2f} "
                f"{d['outbound_qty']:<10.4f} {d['outbound_cost']:<12.2f} "
                f"{d['ending_qty']:<10.4f} {d['ending_value']:<12.2f} {status}")

        if is_alert and COLOR_AVAILABLE:
            cprint(line, Fore.RED)
        else:
            print(line)

    print()
    cprint("二、班组消耗排行（本月）", Fore.CYAN)
    print("-" * 60)
    if report['team_ranking']:
        for item in report['team_ranking']:
            mat_detail = ", ".join(f"{k}:{v:.2f}" for k, v in item['materials'].items())
            rank_str = f"第{item['rank']}名"
            if item['rank'] <= 3:
                rank_color = Fore.RED if item['rank'] == 1 else Fore.YELLOW if item['rank'] == 2 else Fore.CYAN
            else:
                rank_color = Fore.WHITE
            cprint(f"  {rank_str} - {item['team']}", rank_color, end='')
            print(f"  ¥{item['total_cost']:.2f}  [{mat_detail}]")
    else:
        print("  本月暂无出库记录")

    print()
    cprint("三、金额汇总", Fore.CYAN)
    print("-" * 40)
    s = report['summary']
    print(f"  入库总金额: ¥{s['total_inbound_amount']:.2f}")
    print(f"  出库总金额: ¥{s['total_outbound_cost']:.2f}")
    print(f"  月末库存总金额: ¥{s['total_ending_value']:.2f}")

    print()
    save_choice = input("是否导出为Excel并保存文本？(y/n): ").strip().lower()
    if save_choice == 'y':
        txt_path = save_monthly_report_text(report)
        excel_path = export_monthly_report_excel(report)
        cprint(f"\n✅ 已保存：", Fore.GREEN)
        print(f"  文本: {txt_path}")
        print(f"  Excel: {excel_path}")

    pause()


def do_plan_management():
    while True:
        print_header()
        cprint("【计划领料量管理】", Fore.CYAN, Style.BRIGHT)
        print()
        print(f"  {Fore.YELLOW}1.{Style.RESET_ALL} 设置/修改班组计划")
        print(f"  {Fore.YELLOW}2.{Style.RESET_ALL} 设置/修改施工部位计划")
        print(f"  {Fore.YELLOW}3.{Style.RESET_ALL} 查看所有班组计划")
        print(f"  {Fore.YELLOW}4.{Style.RESET_ALL} 查看所有部位计划")
        print(f"  {Fore.YELLOW}5.{Style.RESET_ALL} 删除班组计划")
        print(f"  {Fore.YELLOW}6.{Style.RESET_ALL} 删除施工部位计划")
        print(f"  {Fore.RED}0.{Style.RESET_ALL} 返回主菜单")
        print()

        choice = input("请选择操作 (0-6): ").strip()

        if choice == '0':
            break
        elif choice == '1':
            _do_set_team_plan()
        elif choice == '2':
            _do_set_location_plan()
        elif choice == '3':
            _do_list_team_plans()
        elif choice == '4':
            _do_list_location_plans()
        elif choice == '5':
            _do_delete_team_plan()
        elif choice == '6':
            _do_delete_location_plan()
        else:
            cprint("无效的选择！", Fore.RED)
            pause()


def _input_material_plans():
    plans = {}
    print()
    cprint("请输入各材料的计划用量（回车跳过该材料）", Fore.YELLOW)
    print()
    for mat in MATERIAL_CATEGORIES:
        unit = MATERIAL_UNITS[mat]
        qty_str = input(f"  {mat} 计划量 ({unit}): ").strip()
        if qty_str:
            try:
                qty = float(qty_str)
                if qty >= 0:
                    plans[mat] = qty
            except ValueError:
                cprint(f"    数量格式错误，跳过 {mat}", Fore.YELLOW)
    return plans


def _do_set_team_plan():
    print_header()
    cprint("【设置班组计划】", Fore.CYAN, Style.BRIGHT)
    print()

    team_name = input("请输入班组名称: ").strip()
    if not team_name:
        cprint("班组名称不能为空！", Fore.RED)
        pause()
        return

    existing = get_team_plan(team_name)
    if existing:
        cprint(f"已存在 '{team_name}' 班组计划，将覆盖原有数据。", Fore.YELLOW)

    plans = _input_material_plans()

    if not plans:
        cprint("未设置任何材料计划。", Fore.YELLOW)
        pause()
        return

    description = input("\n备注说明 (可选): ").strip()

    try:
        result = set_team_plan(team_name, plans, description=description)
        cprint(f"\n✅ 班组 '{team_name}' 计划设置成功！", Fore.GREEN)
        for mat, qty in result['materials'].items():
            print(f"  {mat}: {qty} {MATERIAL_UNITS[mat]}")
    except Exception as e:
        cprint(f"设置失败: {e}", Fore.RED)

    pause()


def _do_set_location_plan():
    print_header()
    cprint("【设置施工部位计划】", Fore.CYAN, Style.BRIGHT)
    print()

    loc_name = input("请输入施工部位名称: ").strip()
    if not loc_name:
        cprint("部位名称不能为空！", Fore.RED)
        pause()
        return

    existing = get_location_plan(loc_name)
    if existing:
        cprint(f"已存在 '{loc_name}' 部位计划，将覆盖原有数据。", Fore.YELLOW)

    plans = _input_material_plans()

    if not plans:
        cprint("未设置任何材料计划。", Fore.YELLOW)
        pause()
        return

    description = input("\n备注说明 (可选): ").strip()

    try:
        result = set_location_plan(loc_name, plans, description=description)
        cprint(f"\n✅ 施工部位 '{loc_name}' 计划设置成功！", Fore.GREEN)
        for mat, qty in result['materials'].items():
            print(f"  {mat}: {qty} {MATERIAL_UNITS[mat]}")
    except Exception as e:
        cprint(f"设置失败: {e}", Fore.RED)

    pause()


def _do_list_team_plans():
    print_header()
    cprint("【所有班组计划】", Fore.CYAN, Style.BRIGHT)
    print()

    plans = get_all_team_plans()
    if not plans:
        print("暂无班组计划。")
    else:
        for team, data in plans.items():
            cprint(f"📋 {team}", Fore.CYAN)
            for mat, qty in data.get('materials', {}).items():
                print(f"  {mat}: {qty} {MATERIAL_UNITS[mat]}")
            if data.get('description'):
                print(f"  备注: {data['description']}")
            print(f"  更新时间: {data['updated_at']}")
            print()

    pause()


def _do_list_location_plans():
    print_header()
    cprint("【所有施工部位计划】", Fore.CYAN, Style.BRIGHT)
    print()

    plans = get_all_location_plans()
    if not plans:
        print("暂无施工部位计划。")
    else:
        for loc, data in plans.items():
            cprint(f"📋 {loc}", Fore.CYAN)
            for mat, qty in data.get('materials', {}).items():
                print(f"  {mat}: {qty} {MATERIAL_UNITS[mat]}")
            if data.get('description'):
                print(f"  备注: {data['description']}")
            print(f"  更新时间: {data['updated_at']}")
            print()

    pause()


def _do_delete_team_plan():
    print_header()
    cprint("【删除班组计划】", Fore.CYAN, Style.BRIGHT)
    print()

    team_name = input("请输入要删除的班组名称: ").strip()
    if not team_name:
        cprint("班组名称不能为空！", Fore.RED)
        pause()
        return

    if not get_team_plan(team_name):
        cprint(f"未找到 '{team_name}' 班组计划。", Fore.YELLOW)
        pause()
        return

    confirm = input(f"确定删除 '{team_name}' 的计划？(y/n): ").strip().lower()
    if confirm == 'y':
        delete_team_plan(team_name)
        cprint(f"✅ 已删除 '{team_name}' 班组计划。", Fore.GREEN)
    else:
        cprint("已取消删除。", Fore.YELLOW)

    pause()


def _do_delete_location_plan():
    print_header()
    cprint("【删除施工部位计划】", Fore.CYAN, Style.BRIGHT)
    print()

    loc_name = input("请输入要删除的施工部位名称: ").strip()
    if not loc_name:
        cprint("部位名称不能为空！", Fore.RED)
        pause()
        return

    if not get_location_plan(loc_name):
        cprint(f"未找到 '{loc_name}' 部位计划。", Fore.YELLOW)
        pause()
        return

    confirm = input(f"确定删除 '{loc_name}' 的计划？(y/n): ").strip().lower()
    if confirm == 'y':
        delete_location_plan(loc_name)
        cprint(f"✅ 已删除 '{loc_name}' 部位计划。", Fore.GREEN)
    else:
        cprint("已取消删除。", Fore.YELLOW)

    pause()


def main():
    initialize_system()

    while True:
        print_header()
        show_alerts_banner()
        print_menu()

        choice = input("请选择操作 (0-11): ").strip()

        if choice == '0':
            print_header()
            cprint("感谢使用工地材料库存与预警管理系统，再见！", Fore.CYAN)
            print()
            sys.exit(0)
        elif choice == '1':
            do_stock_in()
        elif choice == '2':
            do_stock_out()
        elif choice == '3':
            do_query_inventory()
        elif choice == '4':
            do_check_alerts()
        elif choice == '5':
            do_weekly_report()
        elif choice == '6':
            do_monthly_report()
        elif choice == '7':
            do_plan_management()
        elif choice == '8':
            do_shortage_reminder()
        elif choice == '9':
            do_export_excel()
        elif choice == '10':
            do_import_excel()
        elif choice == '11':
            do_generate_template()
        else:
            cprint("无效的选择，请重新输入！", Fore.RED)
            pause()


if __name__ == '__main__':
    main()
