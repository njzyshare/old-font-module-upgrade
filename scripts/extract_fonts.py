"""
老旧字体模块升级 - 字体文件提取与分析脚本

用法: python extract_fonts.py <旧模块路径>
      python extract_fonts.py <旧模块路径> --check-shell   # 只做空壳检测

功能:
1. 解压旧 Magisk/KSU 字体模块
2. 扫描识别中英文多字重字体
3. 检测斜体变体
4. 🔴 检测可变字体（fvar 轴）与空壳字体（字形数）
5. 生成正确的文件映射表
6. 输出分析和建议

依赖: pip install fonttools
"""

import sys, os, zipfile, re, tempfile, shutil
from pathlib import Path

# ──────────────────────────────────────────────────────────────
# 空壳字体判据（2026-12-08 新增）
#   3,200 B 的 Roboto-*.ttf 只有 3 个字形，是纯度量占位符，
#   不是真字体。用它会导致小米澎湃 OS 天气 App 排版错乱。
# ──────────────────────────────────────────────────────────────
SHELL_SIZE_THRESHOLD = 20 * 1024      # < 20 KB 一律视为可疑
SHELL_GLYPH_THRESHOLD = 100          # < 100 字形视为空壳（正常拉丁字体 ≥ 200）

# 🔴 2026-12-08：这些是「合法的少量字形」文件，不是空壳
#   MFGA.ttf   = 模块图标字体（3 字形，正常）
#   TempSeal   = 印章字体
SHELL_WHITELIST = {'MFGA.ttf', 'TempSeal.ttf'}


def inspect_font(path, orig_name=None):
    """检查字体真身：是否可变、轴、字形数

    参数:
        path      : 临时文件路径（可能带序号前缀）
        orig_name : 包内原始文件名（用于白名单判断，不传则用 basename）

    返回 dict:
        ok        : 是否成功解析
        is_var    : 是否可变字体（含 fvar 表）
        axes      : [(tag, min, default, max), ...]
        glyphs    : 字形数
        weight    : OS/2 usWeightClass
        family    : name[1]
        subfamily : name[2]
        is_shell  : 是否空壳（字形极少 / 体积极小）
        error     : 解析失败原因
    """
    check_name = orig_name or os.path.basename(path)
    result = {
        'ok': False, 'is_var': False, 'axes': [], 'glyphs': -1,
        'weight': None, 'family': None, 'subfamily': None,
        'is_shell': False, 'is_metric_only': False,
        'cmap_entries': -1, 'latin_hits': -1, 'latin_total': 0, 'latin_ok': False,
        'error': None,
    }

    size = os.path.getsize(path)
    if size < SHELL_SIZE_THRESHOLD and check_name not in SHELL_WHITELIST:
        result['is_shell'] = True

    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        result['error'] = 'fontTools 未安装（pip install fonttools）'
        return result

    try:
        t = TTFont(path, lazy=True, fontNumber=0)
        tables = t.reader.tables

        # 可变字体
        if 'fvar' in tables:
            result['is_var'] = True
            try:
                for a in t['fvar'].axes:
                    result['axes'].append((a.axisTag, a.minValue, a.defaultValue, a.maxValue))
            except Exception as e:
                result['error'] = 'fvar 解析失败: %s' % e

        # 字形数
        if 'glyf' in tables:
            result['glyphs'] = len(t['glyf'].glyphs)
        elif 'CFF ' in tables:
            try:
                result['glyphs'] = len(t['CFF '].cff.topDictIndex[0].charset)
            except Exception:
                pass

        # 字重 / 名称
        try:
            if 'OS/2' in tables:
                result['weight'] = t['OS/2'].usWeightClass
            result['family'] = t['name'].getDebugName(1)
            result['subfamily'] = t['name'].getDebugName(2)
        except Exception:
            pass

        # 🔴 2026-12-08 新增：cmap 拉丁覆盖率 —— 唯一能区分
        #    「真字体」与「有字形但字符入口被裁掉」的判据
        #    MFGA 的 Roboto-Regular.ttf 有 3409 字形却把 cmap 清到只剩
        #    U+0000，正是它必须靠中文回退渲染英文的原因。
        try:
            best = t.getBestCmap() or {}
            sample = ('ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                      'abcdefghijklmnopqrstuvwxyz'
                      '0123456789')
            hit = sum(1 for c in sample if ord(c) in best)
            result['cmap_entries'] = len(best)
            result['latin_hits'] = hit
            result['latin_total'] = len(sample)
            result['latin_ok'] = (hit == len(sample))
        except Exception:
            pass

        t.close()
        result['ok'] = True

        # 空壳判据：字形太少（白名单除外）
        if 0 <= result['glyphs'] < SHELL_GLYPH_THRESHOLD and check_name not in SHELL_WHITELIST:
            result['is_shell'] = True

        # 🔴 有大量字形但 cmap 里查不到拉丁 ⇒ 这是「度量尺」，
        #    不是字体。英文必然回退到别的字体渲染。
        if (result['glyphs'] >= SHELL_GLYPH_THRESHOLD
                and result.get('latin_total')
                and result.get('latin_hits', 0) == 0
                and check_name not in SHELL_WHITELIST):
            result['is_metric_only'] = True
        else:
            result['is_metric_only'] = False

    except Exception as e:
        result['error'] = str(e)

    return result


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
    # 2026-12-08 补充：SysSans-En / SysFont / RobotoFlex 也要认
    if any(k in name for k in ['roboto', 'myriad', 'helvetica', 'arial', 'google',
                                 'opensans', 'inter', 'sfpro', 'sf-pro', 'sans-serif',
                                 'syssans', 'sysfont', 'sys-sans', 'googlesans']):
        info['language'] = 'english'

    # 🔴 2026-12-08：en100.ttf / en400.ttf 这类命名也要认作英文，
    #    否则方案B 的候选文件会被漏掉（此前就漏了）
    if re.match(r'en\d{3}\.ttf$', name):
        info['language'] = 'english'

    # 🔴🔴 2026-12-08 21:00 新增：100.ttf / 400.ttf / 700.ttf 这类「纯数字」
    #    是 MFGA 的中文正文（挂在 <family lang="zh-Hans"> 与 serif 上），
    #    不是「其他」。此前不认，导致：
    #      · 「[中文] 0 个文件」 → 误判「缺 Regular(400) 字重」
    #      · 100~900.ttf 全被扔进「其他」，新 AI 看不出它们是正文
    #    实测 400.ttf：46,101 字形 / cmap 45,925 / 中文 500/500 / 拉丁 62/62
    if re.match(r'^\d{3}\.ttf$', name):
        info['language'] = 'chinese'

    # 检测斜体
    if 'italic' in name or 'oblique' in name or 'it.' in name:
        info['is_italic'] = True

    # 从文件名提取字重
    weight_map = {
        'thin': 100, 'hairline': 100,
        'extralight': 200, 'ultralight': 200,
        'light': 300,
        'regular': 400, 'normal': 400, 'book': 400,
        'nomal': 400,          # 2026-12-08: MFGA 17 的拼写错误，一并认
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
    font_files = []
    tmpdir = tempfile.mkdtemp(prefix='fontcheck_')

    # 🔴 2026-12-08 修复：整个循环必须在 with 块内，
    #    否则 z.read() / z.getinfo() 会因 zip 已关闭而抛
    #    "Attempt to use ZIP archive that was already closed"
    try:
        with zipfile.ZipFile(zip_path, 'r') as z:
            files = z.namelist()

            for f in files:
                if any(f.lower().endswith(ext) for ext in ['.ttf', '.otf', '.ttc']):
                    path = Path(f)
                    if 'fonts' in str(path).lower() or path.suffix.lower() in ('.ttf', '.otf', '.ttc'):
                        # 🔴 包内可能有同名文件（如 system/fonts/400.ttf 与
                        #    product/fonts/400.ttf），用序号前缀防覆盖
                        safe_name = str(len(font_files)) + '_' + path.name.replace('/', '_')
                        entry = {
                            'path': f,
                            'name': path.name,
                            'info': get_ttf_name_info(path.name),
                            'size': z.getinfo(f).file_size,
                            'inspect': None,
                        }
                        # 解出来做真身检查
                        try:
                            data = z.read(f)
                            tmpf = os.path.join(tmpdir, safe_name)
                            with open(tmpf, 'wb') as out:
                                out.write(data)
                            entry['inspect'] = inspect_font(tmpf, path.name)
                        except Exception as e:
                            entry['inspect'] = {'ok': False, 'error': str(e), 'is_shell': False}
                        font_files.append(entry)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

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


def shell_mark(ff):
    """空壳标记"""
    ins = ff.get('inspect') or {}
    return '🔴空壳' if ins.get('is_shell') else ''


def var_mark(ff):
    """可变字体标记"""
    ins = ff.get('inspect') or {}
    if ins.get('is_var'):
        return '可变(%d轴)' % len(ins.get('axes') or [])
    return ''


def print_analysis(zip_path, font_files, chinese, english, other):
    print(f'\n{"="*72}')
    print(f'分析结果: {os.path.basename(zip_path)}')
    print(f'共 {len(font_files)} 个字体文件')
    print(f'{"="*72}')

    print(f'\n[中文] {len(chinese)} 个文件:')
    print(f'{"文件名":38s} {"字重":>5s} {"大小":>10s} {"字形":>7s}  备注')
    print('-'*72)
    for ff in sorted(chinese, key=lambda x: x['info']['weight_val'] or 999):
        w = ff['info']['weight_val'] or 0
        ins = ff.get('inspect') or {}
        g = ins.get('glyphs', -1)
        print(f'{ff["name"]:38s} {w:>5d} {ff["size"]:>10,d} {g:>7d}  {shell_mark(ff)} {var_mark(ff)}')

    print(f'\n[英文] {len(english)} 个文件:')
    print(f'{"文件名":38s} {"字重":>5s} {"斜体":>4s} {"大小":>10s} {"字形":>7s}  备注')
    print('-'*76)
    for ff in sorted(english, key=lambda x: (x['info']['weight_val'] or 999, x['info']['is_italic'])):
        w = ff['info']['weight_val'] or 0
        it = 'Y' if ff['info']['is_italic'] else 'N'
        ins = ff.get('inspect') or {}
        g = ins.get('glyphs', -1)
        print(f'{ff["name"]:38s} {w:>5d} {it:>4s} {ff["size"]:>10,d} {g:>7d}  {shell_mark(ff)} {var_mark(ff)}')

    if other:
        print(f'\n[其他] {len(other)} 个文件:')
        for ff in other:
            ins = ff.get('inspect') or {}
            g = ins.get('glyphs', -1)
            print(f'  {ff["name"]:50s} {ff["size"]:>10,d} 字形={g} {shell_mark(ff)} {var_mark(ff)}')


def print_shell_report(font_files):
    """🔴 空壳字体专项报告（2026-12-08 新增）"""
    shells = [ff for ff in font_files if (ff.get('inspect') or {}).get('is_shell')]
    if not shells:
        print(f'\n✅ 未发现空壳字体（所有字体字形数 ≥ {SHELL_GLYPH_THRESHOLD}）')
        return

    print(f'\n{"🔴"*3} 发现 {len(shells)} 个空壳字体 {"🔴"*3}')
    print('-'*72)
    print('空壳字体 = 只有度量数据、没有完整字形。用它会导致：')
    print('  · 英文渲染时回退到中文字体的拉丁字形 → 度量不一致')
    print('  · 小米澎湃 OS 天气 App 界面排版错乱')
    print()
    print(f'{"文件名":40s} {"大小":>10s} {"字形":>6s}  家族名')
    print('-'*72)
    for ff in shells:
        ins = ff.get('inspect') or {}
        print(f'{ff["name"]:40s} {ff["size"]:>10,d} {ins.get("glyphs", -1):>6d}  {ins.get("family") or "?"}')
    print()
    print('🔴 处置建议：')
    print('   1. 若是 Roboto-<字重>.ttf → 用真可变字体 Roboto-Regular.ttf 替代')
    print('      并在 fonts.xml 里用 <axis tag="wght" stylevalue="N" /> 生成字重')
    print('   2. 若是 SysSans-En-Regular.ttf → 换成 374,104 B 的真字体')
    print('   3. 参考 MFGA 17.0.1 的做法（单可变字体 + axis）')


def print_var_report(font_files):
    """可变字体报告（2026-12-08 新增）"""
    vars_ = [ff for ff in font_files if (ff.get('inspect') or {}).get('is_var')]
    if not vars_:
        print('\n⚠️  未发现可变字体。若 fonts.xml 用了 <axis> 标签，会全部失效。')
        return

    print(f'\n✅ 发现 {len(vars_)} 个可变字体:')
    print('-'*72)
    for ff in vars_:
        ins = ff.get('inspect') or {}
        print(f'  {ff["name"]}  ({ff["size"]:,} B)')
        for tag, mn, df, mx in (ins.get('axes') or []):
            print(f'      {tag:6s} {mn:8.1f} ~ {mx:8.1f}   default {df:.1f}')


def generate_mapping(chinese, english):
    """生成字体文件映射方案

    🔴🔴 2026-12-08 21:00 修正（这是最危险的一处）：
       旧版把 english 里**所有**有字重的文件都塞进 en_map，于是官方包里
       `en100~en900.ttf ← SysSans-En-Regular.ttf` 会被印成推荐映射。
       但 SysSans-En-Regular.ttf 的 cmap 拉丁命中是 **0/62**（度量尺），
       照它复制出来的 en*.ttf 英文字符全命中不了 ⇒ 显示空白/方块。
       ⇒ en_map 必须只收「cmap 真能命中拉丁」的字体，度量尺一律剔除。
    """
    cn_map = {}
    en_map = {}
    en_italic_map = {}
    dropped = []          # cmap 命中不了拉丁 → 不能当来源
    non_en = []           # 拉丁没问题，但不是 en*.ttf → 不能当 en*.ttf 的来源

    for ff in chinese:
        w = ff['info']['weight_val']
        if w:
            cn_map[w] = ff['path']

    for ff in english:
        w = ff['info']['weight_val']
        if not w:
            continue
        ins = ff.get('inspect') or {}
        # 🔴 只有当 cmap 真能查到拉丁时，这个文件才有资格当英文来源
        if not ins.get('latin_ok'):
            dropped.append((ff['name'], ins.get('latin_hits', 0),
                            ins.get('latin_total', 62)))
            continue
        # 🔴🔴 2026-12-08 19:45 补：能命中拉丁还不够，必须真是 en*.ttf。
        #    SysFont-Regular.ttf 拉丁 62/62 合格，但它是 SysFont 家族用的，
        #    算不上「en100.ttf 的来源」—— 混进来会让方案B 的候选判断走偏。
        if not re.match(r'en\d{3}\.ttf$', ff['name'], re.I):
            non_en.append(ff['name'])
            continue
        if ff['info']['is_italic']:
            en_italic_map[w] = ff['path']
        else:
            en_map[w] = ff['path']

    if dropped:
        print(f'\n{"="*72}')
        print('ℹ️  以下英文字体不作为 en*.ttf 的来源（cmap 命中不了拉丁）')
        print(f'{"="*72}')
        for name, hit, tot in dropped:
            print(f'  ⚠️  {name:<28} 拉丁={hit}/{tot}  ← 度量尺，复制成 en*.ttf 会导致英文空白')
        print('  ⇒ 它们只提供行高/字宽，拉丁字形实际由中文 100-900.ttf 渲染')
        # 🔴 2026-12-08 19:45：这句话原来固定写「要出方案B请另找 en*.ttf」，
        #    但包内如果本来就有真 en*.ttf，这句话就是错的、会误导人。
        #    改成按实际情况说。
        if en_map:
            print(f'  ⇒ 但包内已有 {len(en_map)} 个真 en*.ttf，方案B 照常可做，'
                  f'上面这些只是别拿它们当英文来源')
        else:
            print('  ⇒ 包内没有真 en*.ttf，要出方案B 请另找 cmap 完整的英文字体')

    if non_en:
        print(f'\n{"="*72}')
        print('ℹ️  以下是真字体但【不是 en*.ttf】，不参与 en100~en900 的映射')
        print(f'{"="*72}')
        for name in non_en:
            print(f'  · {name}')
        print('  ⇒ 它们属于 SysFont / Roboto 等系统 family，方案B 的 sans-serif 用不上')
        print('  ⇒ 但方案A 可能正好用它们当度量尺，别当成废物删掉')

    return cn_map, en_map, en_italic_map


def suggest_scheme(font_files, cn_map, en_map):
    """🔴 方案推荐（2026-12-08 重写）

    判据从「有没有 fvar」改为「英文到底由谁渲染」：
      · 有 cmap 可命中的真英文（en*.ttf / 完整 Roboto）→ 方案B（能修天气排版）
      · 只有度量尺（cmap 被清空）或空壳        → 方案A/C（英文回退中文，不修天气）

    MFGA 17.0.1 官方包走的是方案A：Roboto-Regular.ttf 有 3409 字形，
    但 cmap 只剩 U+0000，英文字符命中不了，最终由 100-900.ttf 的
    Noto Sans SC 拉丁字形渲染。这是「中英公用」路线。
    """
    print(f'\n{"="*72}')
    print('方案推荐（按「英文由谁渲染」判定）')
    print(f'{"="*72}')

    def latin_ok(ff):
        return bool((ff.get('inspect') or {}).get('latin_ok'))

    def is_metric_only(ff):
        return bool((ff.get('inspect') or {}).get('is_metric_only'))

    # 能真正渲染拉丁的英文文件
    real_latin = [ff for ff in font_files
                  if latin_ok(ff) and ff['info'].get('language') == 'english'
                  and not (ff.get('inspect') or {}).get('is_shell')]

    # 只能当度量尺的
    metric_only = [ff for ff in font_files if is_metric_only(ff)]

    # en*.ttf 真字体（只有 en*.ttf 才是方案B 的候选；
    # SysFont / SysSans-En / RobotoFlex 是系统级 family 用的，
    # 不在 fonts.xml 的 sans-serif 段，不能当方案B 的替代）
    real_en = [ff for ff in real_latin if re.match(r'en\d{3}\.ttf', ff['name'], re.I)]

    print()
    if real_en:
        print(f'  ✅ 方案B：真静态 en*.ttf（{len(real_en)} 个，cmap 可命中拉丁）')
        for ff in sorted(real_en, key=lambda x: x['name']):
            ins = ff['inspect']
            print(f'       {ff["name"]:<14} {ff["size"]:>10,} B  字形={ins["glyphs"]:<6} 拉丁={ins["latin_hits"]}/{ins["latin_total"]}')
        print(f'     ⇒ 英文由 Roboto 自己渲染（度量与 Roboto 同源）')
        print(f'     ⇒ 🔴 这才是修小米澎湃OS天气 App 排版错乱的方案')
        print(f'     ⇒ 🔴 必须手改 fonts.xml：删掉 sans-serif 里的 Roboto 条目')
    else:
        print(f'  ⚠️  方案A：无可用真英文字体 ⇒ 英文将回退到中文字体渲染')
        # 只列 sans-serif 相关候选，符号字体（盲文/楔形文字等）本无拉丁，不算问题
        suspect = [ff for ff in metric_only
                   if re.search(r'roboto|syssans|sys-sans|sysfont|en\d{3}\.ttf',
                                ff['name'], re.I)]
        for ff in suspect:
            print(f'       度量尺: {ff["name"]} ({ff["size"]:,} B, {ff["inspect"]["glyphs"]} 字形但 cmap 命中 0)')
        if not suspect:
            print(f'       未检出 Roboto / SysSans 一类度量尺')
        print(f'     ⇒ 这些文件只提供行高与字宽，拉丁字形来自 100-900.ttf')
        print(f'     ⇒ 🔴 两套度量不一致，**不解决**天气 App 排版错乱')
        print(f'     ⇒ 若要修天气问题，请提供真 en*.ttf 或 cmap 完整的 Roboto')
        if real_latin:
            print(f'\n     ℹ️  包内另有 cmap 完整的字体（非 en*.ttf，不参与 sans-serif）：')
            for ff in real_latin[:6]:
                ins = ff['inspect']
                print(f'       {ff["name"]:<26} 拉丁={ins["latin_hits"]}/{ins["latin_total"]}')

    # 提示空壳
    shells = [ff for ff in font_files if (ff.get('inspect') or {}).get('is_shell')]
    if shells:
        print(f'\n  🔴 另有 {len(shells)} 个空壳（3,200 B 级别），方案C 已废弃，不要用')

    if not real_en and not real_latin:
        print(f'\n  🔴 结论：只能出「能显示但天气可能错乱」的包，先补真英文字体再构建')


def output_target_mapping(cn_map, en_map, en_italic_map):
    print(f'\n{"="*72}')
    print('推荐文件映射方案')
    print(f'{"="*72}')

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
        print('用法: python extract_fonts.py <旧模块zip路径> [--check-shell]')
        sys.exit(1)

    zip_path = sys.argv[1]
    only_shell = '--check-shell' in sys.argv
    if not os.path.exists(zip_path):
        print(f'错误: 文件不存在 - {zip_path}')
        sys.exit(1)

    font_files, chinese, english, other = analyze_module(zip_path)
    print_analysis(zip_path, font_files, chinese, english, other)
    print_shell_report(font_files)
    print_var_report(font_files)

    if only_shell:
        sys.exit(0)

    cn_map, en_map, en_italic_map = generate_mapping(chinese, english)
    output_target_mapping(cn_map, en_map, en_italic_map)
    suggest_scheme(font_files, cn_map, en_map)

    # 输出建议
    print(f'\n{"="*72}')
    print('字重完整性检查')
    print(f'{"="*72}')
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
