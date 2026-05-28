"""
老旧字体模块升级 - 字体文件提取与分析脚本

用法: python extract_fonts.py <旧模块路径>

功能:
1. 解压旧 Magisk/KSU 字体模块
2. 扫描识别中英文多字重字体
3. 检测斜体变体
4. 生成正确的文件映射表
5. 输出分析和建议
"""

import sys, os, zipfile, re, json
from pathlib import Path

def get_ttf_name_info(filename):
    """从文件名推断字体信息"""
    name = filename.lower()
    info = {
        'filename': filename,
        'ext': os.path.splitext(filename)[1].lower(),
        'weight': None,
        'is_italic': False,
        'language': None,
        'weight_val': None,
    }

    # 检查中文字体特征
    if any(k in name for k in ['notosanssc', 'notosanscjk', 'misans', 'sourcehan',
                                 'noto_sans_sc', 'notosans_sc', 'notosanscjk',
                                 'noto_sans_cjk', 'fangzheng', 'fz', 'siyuan',
                                 'lxgw', 'wenkai']):
        info['language'] = 'chinese'

    # 检查英文字体特征
    if any(k in name for k in ['roboto', 'myriad', 'helvetica', 'arial', 'google',
                                 'opensans', 'inter', 'sfpro', 'sf-pro', 'sans-serif']):
        info['language'] = 'english'

    # 检测斜体
    if 'italic' in name or 'oblique' in name or 'it.' in name:
        info['is_italic'] = True

    # 从文件名提取字重
    weight_map = {
        'thin': 100, 'hairline': 100,
        'extralight': 200, 'ultralight': 200,
        'light': 300,
        'regular': 400, 'normal': 400, 'book': 400,
        'medium': 500,
        'semibold': 600, 'demibold': 600, 'demi': 600,
        'bold': 700,
        'extrabold': 800, 'ultrabold': 800,
        'heavy': 900, 'black': 900,
    }
    name_lower = name.lower()
    for w_name, w_val in sorted(weight_map.items(), key=lambda x: -x[1]):
        if w_name in name_lower:
            info['weight'] = w_name
            info['weight_val'] = w_val
            break

    # 直接从数字检测
    if info['weight_val'] is None:
        nums = re.findall(r'(\d{3})', name)
        for n in sorted(nums, key=int):
            if int(n) in [100, 200, 300, 400, 500, 600, 700, 800, 900]:
                info['weight_val'] = int(n)
                break

    return info


def analyze_module(zip_path):
    with zipfile.ZipFile(zip_path, 'r') as z:
        files = z.namelist()

    font_files = []
    for f in files:
        if any(f.lower().endswith(ext) for ext in ['.ttf', '.otf', '.ttc']):
            path = Path(f)
            if 'fonts' in str(path).lower():
                font_files.append({
                    'path': f,
                    'name': path.name,
                    'info': get_ttf_name_info(path.name),
                    'size': z.getinfo(f).file_size,
                })

    # 分类
    chinese = []
    english = []
    other = []
    for ff in font_files:
        if ff['info']['language'] == 'chinese':
            chinese.append(ff)
        elif ff['info']['language'] == 'english':
            english.append(ff)
        else:
            other.append(ff)

    return font_files, chinese, english, other


def print_analysis(zip_path, font_files, chinese, english, other):
    print(f'\n{"="*60}')
    print(f'分析结果: {os.path.basename(zip_path)}')
    print(f'共 {len(font_files)} 个字体文件')
    print(f'{"="*60}')

    print(f'\n[中文] {len(chinese)} 个文件:')
    print(f'{"文件名":40s} {"字重":>6s} {"大小":>8s}')
    print('-'*56)
    for ff in sorted(chinese, key=lambda x: x['info']['weight_val'] or 999):
        w = ff['info']['weight_val'] or 0
        s = f'{ff["size"]/1024:.0f}K'
        print(f'{ff["name"]:40s} {w:>6d} {s:>8s}')

    print(f'\n[英文] {len(english)} 个文件:')
    print(f'{"文件名":40s} {"字重":>6s} {"斜体":>4s} {"大小":>8s}')
    print('-'*60)
    for ff in sorted(english, key=lambda x: (x['info']['weight_val'] or 999, x['info']['is_italic'])):
        w = ff['info']['weight_val'] or 0
        it = 'Y' if ff['info']['is_italic'] else 'N'
        s = f'{ff["size"]/1024:.0f}K'
        print(f'{ff["name"]:40s} {w:>6d} {it:>4s} {s:>8s}')

    print(f'\n[其他] {len(other)} 个文件:')
    for ff in other:
        print(f'  {ff["name"]} ({ff["size"]/1024:.0f}K)')


def generate_mapping(chinese, english):
    """生成字体文件映射方案"""
    cn_map = {}
    en_map = {}
    en_italic_map = {}

    # 中文：按字重分类
    for ff in chinese:
        w = ff['info']['weight_val']
        if w:
            cn_map[w] = ff['path']

    # 英文：分出常态和斜体
    for ff in english:
        w = ff['info']['weight_val']
        if w:
            if ff['info']['is_italic']:
                en_italic_map[w] = ff['path']
            else:
                en_map[w] = ff['path']

    return cn_map, en_map, en_italic_map


def output_target_mapping(cn_map, en_map, en_italic_map):
    print(f'\n{"="*60}')
    print('推荐文件映射方案')
    print(f'{"="*60}')

    print('\n[中文 → 编号字体]')
    print(f'{"目标文件":20s} {"来源":40s} {"字重":>6s}')
    print('-'*68)
    cn_targets = {100: '100.ttf', 200: '200.ttf', 300: '300.ttf', 400: '400.ttf',
                  500: '500.ttf', 600: '600.ttf', 700: '700.ttf', 800: '800.ttf', 900: '900.ttf'}
    for w in sorted(cn_targets):
        src = cn_map.get(w, cn_map.get(min(cn_map.keys(), key=lambda k: abs(k-w))) if cn_map else None)
        if src:
            print(f'{cn_targets[w]:20s} {os.path.basename(src):40s} {w:>6d} [exact]' if w in cn_map
                  else f'{cn_targets[w]:20s} {os.path.basename(src):40s} {w:>6d} [fallback from {min(cn_map.keys(), key=lambda k: abs(k-w))}]')

    print('\n[英文 → 编号字体]')
    en_targets = {100: 'en100.ttf', 200: 'en200.ttf', 300: 'en300.ttf', 400: 'en400.ttf',
                  500: 'en500.ttf', 600: 'en600.ttf', 700: 'en700.ttf', 800: 'en800.ttf', 900: 'en900.ttf'}
    for w in sorted(en_targets):
        src = en_map.get(w, en_map.get(min(en_map.keys(), key=lambda k: abs(k-w))) if en_map else None)
        if src:
            label = 'exact' if w in en_map else f'fallback from {min(en_map.keys(), key=lambda k: abs(k-w))}'
            print(f'{en_targets[w]:20s} {os.path.basename(src):40s} {w:>6d} [{label}]')

    if en_italic_map:
        print('\n[英文斜体]')
        for w in sorted(en_italic_map):
            src = en_italic_map[w]
            print(f'  weight={w:>3d}: {os.path.basename(src):40s}')

    print()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法: python extract_fonts.py <旧模块zip路径>')
        sys.exit(1)

    zip_path = sys.argv[1]
    if not os.path.exists(zip_path):
        print(f'错误: 文件不存在 - {zip_path}')
        sys.exit(1)

    font_files, chinese, english, other = analyze_module(zip_path)
    print_analysis(zip_path, font_files, chinese, english, other)
    cn_map, en_map, en_italic_map = generate_mapping(chinese, english)
    output_target_mapping(cn_map, en_map, en_italic_map)

    # 输出建议
    print(f'\n建议:')
    print(f'  中文: 检测到 {len([w for w in [100,200,300,400,500,600,700,800,900] if w in cn_map])} 个字重')
    if 400 not in cn_map:
        print('  ⚠️  警告: 缺少 Regular(400) 字重，系统会找不到正文匹配')
    if 700 not in cn_map and 400 in cn_map:
        print('  ⚠️  警告: 缺少 Bold(700) 字重，系统会使用伪粗体（合成加粗）')
        print('         伪粗体可能导致笔画粘连，尤其是在大字号下')
    if cn_map and max(cn_map.keys()) < 700:
        print('  ⚠️  最重字重只有', max(cn_map.keys()), ', 更重的字重将由系统合成')
    if en_map:
        print(f'  英文: 检测到 {len(en_map)} 个字重')
    if en_italic_map:
        print(f'  斜体: 发现 {len(en_italic_map)} 个字重斜体')
    print()
