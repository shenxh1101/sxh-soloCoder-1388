CONCRETE_MIX_RATIOS = {
    'C15': {
        'name': 'C15 混凝土',
        'cement_per_cubic': 0.284,
        'sand_per_cubic': 0.714,
        'stone_per_cubic': 1.160,
        'water_per_cubic': 0.180,
        'description': '一般垫层、基础垫层用',
    },
    'C20': {
        'name': 'C20 混凝土',
        'cement_per_cubic': 0.330,
        'sand_per_cubic': 0.678,
        'stone_per_cubic': 1.221,
        'water_per_cubic': 0.175,
        'description': '普通结构、地坪用',
    },
    'C25': {
        'name': 'C25 混凝土',
        'cement_per_cubic': 0.372,
        'sand_per_cubic': 0.638,
        'stone_per_cubic': 1.243,
        'water_per_cubic': 0.175,
        'description': '框架结构、梁板柱常用',
    },
    'C30': {
        'name': 'C30 混凝土',
        'cement_per_cubic': 0.409,
        'sand_per_cubic': 0.605,
        'stone_per_cubic': 1.264,
        'water_per_cubic': 0.170,
        'description': '高层结构、承重构件用',
    },
    'C35': {
        'name': 'C35 混凝土',
        'cement_per_cubic': 0.447,
        'sand_per_cubic': 0.575,
        'stone_per_cubic': 1.275,
        'water_per_cubic': 0.168,
        'description': '高强结构、大跨度用',
    },
    'C40': {
        'name': 'C40 混凝土',
        'cement_per_cubic': 0.488,
        'sand_per_cubic': 0.542,
        'stone_per_cubic': 1.287,
        'water_per_cubic': 0.165,
        'description': '预应力、高强度构件用',
    },
}


def get_mix_ratio(strength_grade):
    ratio = CONCRETE_MIX_RATIOS.get(strength_grade.upper())
    if not ratio:
        raise ValueError(f"不支持的混凝土强度等级: {strength_grade}，支持的等级: {', '.join(CONCRETE_MIX_RATIOS.keys())}")
    return ratio


def calculate_concrete_materials(strength_grade, cubic_volume):
    ratio = get_mix_ratio(strength_grade)

    if cubic_volume <= 0:
        raise ValueError("浇筑方量必须大于0")

    cement = round(ratio['cement_per_cubic'] * cubic_volume, 4)
    sand = round(ratio['sand_per_cubic'] * cubic_volume, 4)
    stone = round(ratio['stone_per_cubic'] * cubic_volume, 4)

    materials = {
        '水泥': {
            'quantity': cement,
            'unit': '吨',
            'per_cubic': ratio['cement_per_cubic'],
        },
        '砂石': {
            'quantity': round(sand + stone, 4),
            'unit': '立方米',
            'per_cubic_sand': ratio['sand_per_cubic'],
            'per_cubic_stone': ratio['stone_per_cubic'],
            'sand_qty': sand,
            'stone_qty': stone,
        },
    }

    return {
        'strength_grade': strength_grade,
        'cubic_volume': cubic_volume,
        'description': ratio['description'],
        'materials': materials,
        'mix_ratio': ratio,
    }


def list_available_grades():
    grades = []
    for code, data in CONCRETE_MIX_RATIOS.items():
        grades.append({
            'code': code,
            'name': data['name'],
            'description': data['description'],
            'cement_per_cubic': data['cement_per_cubic'],
        })
    return grades
