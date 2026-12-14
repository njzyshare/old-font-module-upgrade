#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
老旧字体模块升级 — fonts.xml 生成器

把模板 fonts.xml 按指定方案改写成可用版本，并做硬性校验。
这是解决「方案B 缺一步手改」的组件 —— 以前只写文档不给脚本，
导致 B 方案实际无法执行。

用法:
    python build_fonts_xml.py --scheme a -o out.xml
    python build_fonts_xml.py --scheme b -o out.xml
    python build_fonts_xml.py --scheme b -o out.xml --verify-only

校验项（任一不过 → 退出码 1，不要出包）:
    1. XML 可解析
    2. sans-serif 存在 weight=400 style=normal
    3. sans-serif 引用的每个文件都在 --fonts 指定的可用清单里
    4. 静态字体不得带 <axis>；可变字体必须有合法 axis
    5. axis 标签必须是该字体 fvar 里真实存在的轴
"""

import argparse
import re
import sys
import zipfile
import os
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TPL = os.path.join(ROOT, 'assets', 'templates', 'fonts.xml')
REF = os.path.join(ROOT, 'assets', 'fonts-ref.zip')
CORE_REF = os.path.join(ROOT, 'assets', 'fonts-ref-core.zip')

# 方案B 用到的 6 个 en*.ttf（参考包里实际存在的那些）
SCHEME_B_FONTS = [
    (100, 'en100.ttf'),
    (300, 'en300.ttf'),
    (400, 'en400.ttf'),
    (500, 'en500.ttf'),
    (700, 'en700.ttf'),
    (900, 'en900.ttf'),
]


def load_available(zip_path):
    """返回参考字体包里可用的字体文件名集合。"""
    if not os.path.exists(zip_path):
        return set()
    with zipfile.ZipFile(zip_path) as z:
        return {i.filename for i in z.infolist()}


def font_axes(zip_path, name):
    """读字体真实 fvar 轴；读不到返回 None。"""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None
    if not os.path.exists(zip_path):
        return None
    import tempfile
    data = None
    with zipfile.ZipFile(zip_path) as z:
        if name not in z.namelist():
            return None
        data = z.read(name)
    fd, tmp = tempfile.mkstemp(suffix='.ttf')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
        t = TTFont(tmp, lazy=True, fontNumber=0)
        axes = {a.axisTag for a in t['fvar'].axes} if 'fvar' in t.reader.tables else set()
        t.close()
        return axes
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def build_scheme_a(txt):
    """方案A：保持模板原样（可变字体 + axis）。"""
    return txt


def build_scheme_b(txt):
    """方案B：把 sans-serif 换成 en*.ttf，删掉 Roboto 那 9 条 + axis。"""
    m = re.search(r'    <family name="sans-serif">.*?\n    </family>\n', txt, re.S)
    if not m:
        raise RuntimeError('模板里找不到 <family name="sans-serif"> 块')

    lines = ['    <family name="sans-serif">']
    for w, fn in SCHEME_B_FONTS:
        lines.append('        <font weight="%d" style="normal">%s</font>' % (w, fn))
    lines.append('    </family>')
    new_block = '\n'.join(lines) + '\n'

    return txt.replace(m.group(0), new_block, 1)


def verify(path, available, ref_zip):
    """硬性校验，返回 (ok, 问题列表)。

    🔴 2026-12-08 19:40 修漏洞：以前 `if available and name not in available`
    会在 available 为空时**静默跳过**文件存在性校验 —— 而 assets/fonts-ref.zip
    恰好被 .gitignore 忽略，从仓库 clone 的 skill 必然没有这个包，于是
    整个防错机制形同虚设、照样打「✅ 全部通过」。现在改为直接 FAIL。
    """
    problems = []

    # 0. 参考包必须可用，否则后面两项核心校验没有依据
    if not available:
        return False, ['🔴 参考字体包不可用或为空（%s）：无法校验字体文件是否存在，'
                       '拒绝放行。请用 --fonts 指向真实的 fonts-ref.zip' % ref_zip]

    # 1. XML 合法
    try:
        tree = ET.parse(path)
    except Exception as e:
        return False, ['XML 解析失败: %s' % e]

    fams = list(tree.getroot().iter('family'))
    ss = None
    for fam in fams:
        if fam.get('name') == 'sans-serif':
            ss = fam
            break

    if ss is None:
        return False, ['没有 <family name="sans-serif">']

    entries = [f for f in ss if f.tag == 'font']

    # 2. 400 normal 必须存在
    has400 = any(f.get('weight') == '400' and
                 (f.get('style') in (None, 'normal')) for f in entries)
    if not has400:
        problems.append('sans-serif 缺 weight=400 style=normal（系统找不到默认字体）')

    # 3/4/5. 文件存在性 + axis 合法性
    for f in entries:
        name = (f.text or '').strip()
        if not name:
            continue
        w = f.get('weight')

        if name not in available:
            problems.append('sans-serif 引用了包内不存在的文件: %s (weight=%s)' % (name, w))
            continue

        axes_used = {a.get('tag') for a in f if a.get('tag')}
        real = font_axes(ref_zip, name)

        if real is None:
            # 🔴 读不到 fvar 就不能证明 axis 合法 —— 有 axis 时必须拦住
            if axes_used:
                problems.append('%s 的 fvar 读不到（缺 fonttools？），'
                                '无法证明 axis %s 合法，拒绝放行'
                                % (name, sorted(axes_used)))
            continue

        if not real:
            # 静态字体
            if axes_used:
                problems.append('%s 是静态字体（无 fvar），但被加了 axis %s'
                                % (name, sorted(axes_used)))
        else:
            # 可变字体
            bad = axes_used - real
            if bad:
                problems.append('%s 用了不存在的轴 %s（真实轴: %s）'
                                % (name, sorted(bad), sorted(real)))

    return (not problems), problems


def dedupe(problems):
    """同一文件/同一问题会因多个字重重复上报，去重保序。"""
    seen, out = set(), []
    for p in problems:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser(description='按方案生成 fonts.xml 并校验')
    ap.add_argument('--scheme', choices=['a', 'b'], default='a',
                    help='a=可变字体+axis（默认，同 MFGA 官方） b=真静态 en*.ttf')
    ap.add_argument('-o', '--output', required=True, help='输出路径')
    ap.add_argument('--template', default=TPL, help='模板 fonts.xml')
    ap.add_argument('--fonts', default=None,
                    help='参考字体包 zip；默认优先完整模具 fonts-ref.zip，缺失时用 fonts-ref-core.zip')
    ap.add_argument('--verify-only', action='store_true', help='只校验已有文件，不生成')
    args = ap.parse_args()
    if args.fonts is None:
        args.fonts = REF if os.path.exists(REF) else CORE_REF

    if not args.verify_only:
        if not os.path.exists(args.template):
            print('🔴 模板不存在: %s' % args.template)
            return 1
        txt = open(args.template, encoding='utf-8').read()

        if args.scheme == 'a':
            out = build_scheme_a(txt)
            print('方案A：保持模板原样（可变字体 + axis，与 MFGA 官方一致）')
        else:
            out = build_scheme_b(txt)
            print('方案B：sans-serif → en*.ttf（%d 条，已移除 Roboto 与 axis）'
                  % len(SCHEME_B_FONTS))

        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(out)
        print('已写出: %s (%s B)' % (args.output, format(os.path.getsize(args.output), ',')))
    else:
        print('只校验: %s' % args.output)

    # 校验
    available = load_available(args.fonts)
    ok, problems = verify(args.output, available, args.fonts)
    problems = dedupe(problems)

    print()
    print('=' * 62)
    print('硬性校验（不过就不要出包）')
    print('=' * 62)

    # 关键信息回显
    try:
        tree = ET.parse(args.output)
        for fam in tree.getroot().iter('family'):
            if fam.get('name') == 'sans-serif':
                ents = [(f.get('weight'), f.get('style'), (f.text or '').strip())
                        for f in fam if f.tag == 'font']
                print('sans-serif 条目: %d 个' % len(ents))
                for w, s, n in ents:
                    print('    w=%-4s %-7s %s' % (w, s or '', n))
                break
    except Exception:
        pass

    print()
    if ok:
        print('✅ 全部通过 —— 400 正文存在、引用文件齐全、axis 合法')
        return 0

    print('🔴 校验失败 %d 项:' % len(problems))
    for p in problems:
        print('   · %s' % p)
    return 1


if __name__ == '__main__':
    sys.exit(main())
