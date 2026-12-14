---
name: 老旧字体模块升级
description: 将老旧Magisk/KSU字体模块升级为基于MFGA 17.1.1+OverlayFS方案的模块。通用流程只有一套：从旧模块取出中英文字体→按官方 MFGA 结构重打包；A/B 唯一差异在 sans-serif 英文字体的调用方式（A=回退中文自带英文、无需单独英文字体；B=指定多字重 en*.ttf 自渲染英文）。自带 fonts.xml 生成器与硬性校验，防出错包。可用于KernelSU Next + meta-overlayfs。
agent_created: true
---

# 老旧字体模块升级

把旧版 Magisk / KernelSU 字体模块升级成 **MFGA 17.1.1.12-09-alpha（versionCode 1717180005）** 方案模块，在 KernelSU Next + meta-overlayfs 下工作。

> **模板版本**：MFGA `17.1.1.12-09-alpha`（versionCode `1717180005`，2026-12-09 发布）
> **`fonts.xml` 基于官方包原样**（79,785 B），结构、family、font 节点不动
> **7 个安装脚本**：`action.sh` / `customize.sh` / `search_dirs.sh` / `service.sh` / `unicode_filter.sh` / `post-fs-data.sh` / `uninstall.sh`，与官方包字节一致
> **保留定制**：`module.prop` 的 `author=宁静之雨` 与安装/开机通知里的「宁静之雨」署名必须逐字保留；开机通知原文的「基于咿云冷雨的 MFGA 项目实现」按新版本改成「基于咿云冷雨 MFGA 17.1.1」措辞，署名部分不动。

## 常规指令

```
/老旧字体模块升级 <旧模块路径>              # 快速升级（默认方案A）
/老旧字体模块升级 <旧模块路径> --scheme a    # 方案A（英文回退中文自带英文字体）
/老旧字体模块升级 <旧模块路径> --scheme b    # 方案B（指定 en*.ttf 多字重英文自渲染）
/老旧字体模块升级 <旧模块路径> --check-shell # 只做空壳/度量尺检测
```

> ⚠️ `--scheme c` 已取消：空壳方案被方案A 取代。

或直接描述：`帮我把这个旧字体模块升级一下`

## 资源说明

| 资源 | 说明 |
|---|---|
| `assets/templates/` | MFGA 17.1.1 基础设施（fonts.xml / customize.sh / search_dirs.sh / lang / webroot / zygisk 等） |
| `assets/fonts-ref.zip` | 参考字体包（220 MB）。方案B 的 `en100~en900.ttf` 从这里取；方案A 不需要额外英文字体 |
| `scripts/extract_fonts.py` | 旧模块分析（真身检测：fvar 轴 / 字形数 / **cmap 拉丁命中** / 空壳 / 度量尺） |
| `scripts/build_fonts_xml.py` | **按方案生成 fonts.xml + 硬性校验**（A/B 都走它，别手写） |
| `samples/old-module/` | 旧模块样例（脱敏），含 fonts.xml / config.sh / module.prop 参考 |

## 通用流程（A/B 完全共用，只做一遍）

1. **分析旧模块** → `python scripts/extract_fonts.py <旧模块路径>`
   - 输出每个字体的真身：可变轴 / 字形数 / cmap 拉丁命中数 / 是否度量尺
2. **验字体真身** → 同一个文件名可能是完全不同的东西，构建前必须确认

   | 类型 | 判据 | 典型大小 | 字形数 | cmap | 后果 |
   |---|---|---|---|---|---|
   | 真可变字体 | 有 `fvar` + `gvar` + `avar` 表 | 2.3 MB | 3,409 | 🔴 被清空 | 可生成全部字重，但字符命中不了 |
   | 真静态字体 ⭐ | 无 `fvar`，字形完整 | 340 KB ~ 14 MB | ≥ 200 | ✅ 齐全 | 英文能真由自己渲染 |
   | 空壳占位 🔴 | 无 `fvar`，字形极少 | 3,200 B | 3 | 2 条 | 纯度量占位，英文回退中文拉丁字形 |

   cmap 里查得到 `A` 才是真字体。实测：官方 `Roboto-Regular.ttf` 2,339,068 B / 3409 字形 / cmap 仅 U+0000；`Roboto-Bold.ttf` 3,200 B / 3 字形 / name[1]=MiSans；`en400.ttf` 376,344 B / 2956 字形 / cmap 2954 / name=Roboto。
3. **取出中英文字体** → 从旧模块分离中文字体（如 `100-900.ttf` / `NotoSansCJK` 系列）和英文字体（若有），A/B 共用此步。
4. **身份确认** → 问 ID / 名称 / 简介；**`author=宁静之雨` 与通知署名必须保留**
5. **方案确认** → 看旧模块有没有可用英文字体：有指定多字重英文 ⇒ B；没有 ⇒ A
6. **Fallback** → 问非标准条目是否保留
7. 🔴 **生成 fonts.xml（必跑，不要手写）**

   ```bash
   python scripts/build_fonts_xml.py --scheme a -o fonts.xml   # 方案A
   python scripts/build_fonts_xml.py --scheme b -o fonts.xml   # 方案B
   ```

   脚本内置硬性校验，不过就退出码 1，**不要出包**：
   - `sans-serif` 必须有 `weight=400 style=normal`
   - 引用的文件必须真实存在（**参考包缺失直接 FAIL，不静默跳过**）
   - 静态字体不得带 `<axis>`
   - `<axis tag>` 必须是该字体 `fvar` 里真实存在的轴（读不到 fvar 也 FAIL）
8. **module.prop** → 模板填入身份信息，`author=宁静之雨` 原样保留
9. **通知文本** → 开机通知署名原样保留，只把「基于…MFGA 项目实现」更新为 17.1.1 措辞
10. **输出命名** → `{名称去符号}-{ID}-NJZY-MFGA.zip`
11. **出包前自检** → 见下「出包检查清单」

## A/B 唯一差异：`sans-serif` 段的英文字体处理

**其余全部一样。A/B 只决定 `sans-serif` 段指向什么，别的地方没有任何分支。**

### 方案A — 回退到中文字体自带的英文（默认，无单独英文字体）

旧模块里**没有可用英文字体文件**时走这条。`sans-serif` 段保留官方 MFGA 写法：单个真可变 `Roboto-Regular.ttf` 靠 `<axis tag="wght">` 出 9 个字重，它的 cmap 被清空，英文实际**回退到中文 `100-900.ttf` 里的拉丁字形**。

```xml
<family name="sans-serif">
    <font weight="100" style="normal">Roboto-Regular.ttf
        <axis tag="ital" stylevalue="0" /><axis tag="wdth" stylevalue="100" /><axis tag="wght" stylevalue="100" />
    </font>
    ... 9 个字重全指向同一个 Roboto-Regular.ttf ...
</family>
```

| 项 | 说明 |
|---|---|
| 前提 | `Roboto-Regular.ttf` 是真可变（fvar 含 wght 轴） |
| 英文来源 | **中文自带拉丁字形**（Roboto cmap 被清空，任何字符都命中不了） |
| 体积 | 1 个文件（~2.3 MB） |
| 天气 App | A/B 现在都不再导致天气 App 错乱：HyperOS4 已修复，或系统自适配；不必再靠 B 来规避旧版的排版问题 |
| 适用 | 旧模块没有单独英文字体；本次「霞鹜文楷」只有中文字体，走这条 |

> 这是 MFGA 官方做法（中英公用），作为默认。A/B 的差别只在英文调用方式，不再有「哪个能修天气」之分。

### 方案B — 指定多字重 `en*.ttf` 自渲染英文

旧模块里**有指定多字重英文字体**时走这条。`sans-serif` 段改成直接映射英文字体，英文由 `en*.ttf` 自己渲染，不再借中文的拉丁字形。

```xml
<family name="sans-serif">
    <font weight="100" style="normal">en100.ttf</font>
    <font weight="300" style="normal">en300.ttf</font>
    <font weight="400" style="normal">en400.ttf</font>
    <font weight="500" style="normal">en500.ttf</font>
    <font weight="700" style="normal">en700.ttf</font>
    <font weight="900" style="normal">en900.ttf</font>
</family>
```

| 项 | 说明 |
|---|---|
| 前提 | `en*.ttf` 是真静态字体（字形 ≥ 200、cmap 有拉丁），且真实打进模块 |
| 关键 | 替换 `sans-serif` 段时**必须删掉 Roboto 那 9 条**，否则它先命中当度量尺、英文照样查不到 |
| 硬约束 | 必须有 `weight=400 style=normal`；引用的文件必须真实存在；**不加 `<axis>`**（静态字体无 fvar） |
| 缺字重 | 缺 200/600/800 ⇒ 系统按就近取，**这是安全的**，不需要补文件 |
| 体积 | 6 个文件（~2.3 MB） |
| 适用 | 旧模块里有指定多字重英文字体，或希望英文由独立英文字体渲染 |

> A/B 现已无天气排版优劣之分（HyperOS4 上 A 也不会错乱），选择只看有没有单独英文字体、想要哪种英文调用方式。

## 🔴 会不会开不了机

**两个方案都不会。** 挂载是**目录叠加**，`search_dirs.sh` 只 `cp -f` 自己声明的文件到 `$MODPATH/system/...`，不是整目录替换。官方包本身只带 28 个字体却引用 196 个唯一字体名（覆盖率 12%），缺的由系统 ROM 补，照样正常开机。

真正会让字体出问题的只有三种情况，脚本已全部拦住：

| 错误 | 后果 | 谁拦 |
|---|---|---|
| `sans-serif` 没有 400 normal | 系统找不到默认正文 | `build_fonts_xml.py` |
| 引用了不存在的字体文件 | 该字重无字形（方块/空白） | `build_fonts_xml.py` |
| 静态字体硬加 `<axis>` | 解析异常 | `build_fonts_xml.py` |

**出包前必须跑一遍 `build_fonts_xml.py`，看到 `✅ 全部通过` 再打包。**

### 🔴🔴 校验器本身出过漏洞（已修，务必知悉）

`assets/fonts-ref.zip` 被 `.gitignore` 忽略（220 MB，走 Release 下载）。旧版校验逻辑 `if available and name not in available` 在 `available` 为空时整句短路 ⇒ clone 出来的 skill（必然没这个包）会跳过文件存在性校验，把错误 XML 判为 PASS。**防错机制在最需要它时失效。**

同一类漏洞还有 `font_axes()` 读不到 `fvar` 时旧版直接 `continue`，带非法 axis 的 XML 同样 PASS。现在两条都改成硬失败：

| 情况 | 旧行为 | 现行为 |
|---|---|---|
| 参考包不存在 / 为空 | 静默跳过 → PASS | ❌ 直接 FAIL，提示用 `--fonts` 指向真实包 |
| 有 `<axis>` 但读不到 `fvar` | 静默跳过 → PASS | ❌ FAIL（无法证明轴合法，拒绝放行） |

> ⚠️ **出包前先确认 `assets/fonts-ref.zip` 在。** 不在就从 Release 下载，否则脚本会直接拒你，这是有意的。
> 5 项负向回归全部实测拦截，正向 A/B 均 PASS。

## 出包检查清单（逐条打勾）

| # | 检查项 | 怎么查 |
|---|---|---|
| 0 | 🔴 **`assets/fonts-ref.zip` 存在** | `ls -la assets/fonts-ref.zip`。缺了校验器会直接 FAIL |
| 1 | `build_fonts_xml.py` 返回 0 | `echo $?` → `0` |
| 2 | `sans-serif` 有 400 normal | 脚本已查 |
| 3 | `sans-serif` 引用的字体全在包内 | 脚本已查 |
| 4 | 方案B 的 `en*.ttf` 已打进 `system/fonts/` | `unzip -l 包.zip \| grep en4` |
| 5 | `fonts.xml` 能被 `ET.parse()` 解析 | 脚本已查 |
| 6 | 7 个安装脚本与官方 17.1.1 包字节级一致 | `md5sum` 比对 |
| 7 | `author=宁静之雨` 与通知署名保留 | `grep -n '宁静之雨' module.prop lang/lang_zh_CN.sh` |
| 8 | 模块不带 KernelSU 不认的旧结构 | 对比官方包目录树 |

## 注意事项

OverlayFS 只替换系统级字体。App 自己管理的字体不在此列，无论藏在哪都盖不到。小红书用 `files/xhs_font/` 的方正悠黑，天气由定制 Flutter 引擎加载字体，两者都盖不到；标准 Typeface 界面（如系统设置）正常。

排查先取证再结论：用 adb 读私有目录和 APK，放大手机截图核对字形。两个踩过的坑：酷安是 Flutter 却显示楷体，可见 Flutter 架构本身不是障碍；so 里的 `MiSans body1` 是 textTheme 样式名，系统 fonts.xml 没有 `family="MiSans"`，证明不了字体请求。

## 与隐藏环境的关系

字体模块与 root 隐藏**不冲突**，但有两个坑：

| 坑 | 说明 | 详见 |
|---|---|---|
| **「默认卸载模块」全局开关** | KernelSU 出厂是开启的，不关它字体等于白装 | `D:/CD-LIGHT-workbuddy/小米17Pro解锁BL/Root环境隐藏与银行App兼容.md` §2.2 |
| **ZN 排除列表策略** | 必须选「仅还原挂载」，选「强制」会让 `zygisk/` 组件失效 | 同上 §2.3 |

MFGA 的 `zygisk/` 目录是 `DisableMiOverlay`（关小米自带字体 overlay），不是字体注入。它失效的后果很轻：银行 App 内字体回退默认，但功能正常、检测通过。

## 参考

| 文档 | 内容 |
|---|---|
| `D:/CD-LIGHT-workbuddy/小米17Pro解锁BL/字体模块方案.md` | 本机实测分析（含 4 个真字体 MD5、fonts.xml 架构对比） |
| `D:/CD-LIGHT-workbuddy/小米17Pro解锁BL/Root环境隐藏与银行App兼容.md` §6 | 字体模块与隐藏模块的冲突矩阵 |
| 上游 `Numbersf/MakeFontsGreatAgain` tag `1717180005` | MFGA 17.1.1 基础设施来源 |
