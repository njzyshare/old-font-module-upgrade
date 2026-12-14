---
name: 老旧字体模块升级
description: 将老旧Magisk/KSU字体模块升级为基于MFGA 17.1.1+OverlayFS方案的模块。壳=官方17.1.1包（脚本/WebUI/Emoji/zygisk原样），只换四样：fonts.xml、字体、module.prop 两行、lang 四语言通知署名。通用流程一套；A/B 唯一差异在 sans-serif 的英文调用方式（A=可变 Roboto+axis、英文回退中文自带拉丁；B=6 个真 en*.ttf 自渲染）。自带 fonts.xml 生成器与硬性校验（参考包缺失直接 FAIL），中文字体按 9 字重就近映射全填齐。可用于KernelSU Next + meta-overlayfs。
agent_created: true
---

# 老旧字体模块升级

把旧版 Magisk / KernelSU 字体模块升级成 **MFGA 17.1.1.12-09-alpha（versionCode `1717180005`）** 方案模块，在 KernelSU Next + meta-overlayfs 下工作。

## 0. 一句话讲清结构：壳 / 核 / 身份

| 层 | 是什么 | 怎么处理 |
|---|---|---|
| **壳** | 官方 MFGA 17.1.1 包全套（`action.sh` GMS 屏蔽三件套、`service.sh` 开机重屏蔽、`uninstall.sh`、WebUI `gms-switch`、`lang` 新词条、`bin/unicode_filter_*` + `recolor_glyph_*`、`zygisk/*.so`、Emoji 资源） | **原样保留**，25 个文件与官方包 MD5 一致。别拿旧包当基底——旧包是老壳，缺 GMS 屏蔽/WebUI/新 Emoji |
| **核** | `fonts.xml` + `system/fonts/` 里的实际字体文件 | **只换这两样**。壳版本再升，这一层也不用改 |
| **身份** | ①`module.prop` 的 `author`/`description` ②`lang/lang_*.sh` 的 `NOTIFY_BODY`（4 语言） | **必须回填旧包原文**。壳会把这两处写成官方文案。模板的 4 语言通知已预置宁静之雨原文（2026-12-14），`module.prop` 仍需按旧包保留 |

> **模板版本**：壳 = MFGA `17.1.1.12-09-alpha`（versionCode `1717180005`，2026-12-09 发布）
> **`fonts.xml` 用注释模板**：官方 17.1.1 与 17.0.1 的 `fonts.xml` **字节级一致**（MD5 `f603b3a1…`，1,824 行 / 79,785 B），字体映射架构零改动；模板在官方 108 行前插了 13 行注释（`ed271528…`，1,837 行 / 80,604 B），**纯新增注释、193 family / 469 font 节点完全未变**
> **`customize.sh` / `post-fs-data.sh` / `search_dirs.sh` / `unicode_filter.sh` / `fonts_list.yaml`** 两版字节级一致

## 常规指令

```
/老旧字体模块升级 <旧模块路径>              # 快速升级（默认方案A）
/老旧字体模块升级 <旧模块路径> --scheme a    # 方案A（可变字体 + axis，同 MFGA 官方）
/老旧字体模块升级 <旧模块路径> --scheme b    # 方案B（真静态 en*.ttf 自渲染英文）
/老旧字体模块升级 <旧模块路径> --check-shell # 只做空壳/度量尺检测
```

> ⚠️ `--scheme c` 已取消：空壳方案被方案A 取代，参考包里的 18 个空壳也已删除。

或直接描述：`帮我把这个旧字体模块升级一下`

## 资源说明

| 资源 | 说明 |
|---|---|
| `assets/templates/` | MFGA 17.1.1 壳（fonts.xml 注释模板 / customize.sh / action.sh GMS屏蔽 / service.sh / uninstall.sh / lang / webroot / zygisk / bin 等） |
| `assets/fonts-ref.zip` | **完整参照模具**：35 个字体 / 220 MB，壳里除中文字槽和 `en*.ttf` 之外的全部字体（Roboto、补字、Emoji、Unicode…）+ 6 个 `en*.ttf`。这是设计初衷该有的样子：能从旧字体模块拿的不放，其余全在。本地保留；新环境可从 [Release `fonts-ref-full.zip`](https://github.com/njzyshare/old-font-module-upgrade/releases/download/fonts-ref-full-20261215/fonts-ref-full.zip) 下载后改名放入 |\n| `assets/fonts-ref-core.zip` | 精简核心包：9 个字体 / 3.6 MB，只留 `build_fonts_xml.py` 真正读的名字与 `fvar`。**用于轻量 clone**；默认优先完整模具，完整模具缺失时自动降级到它。两者 A/B 校验均 PASS |
| `scripts/extract_fonts.py` | 旧模块分析（真身检测：fvar 轴 / 字形数 / **cmap 拉丁命中** / 空壳 / 度量尺） |
| `scripts/build_fonts_xml.py` | **按方案生成 fonts.xml + 硬性校验**（A/B 都走它，别手写） |
| `samples/old-module/` | 旧模块样例（脱敏），含 fonts.xml / config.sh / module.prop 参考 |

**两个包同时存在，职责不同（2026-12-15 修正）：**
- `fonts-ref.zip` = **完整模具**，这是设计初衷：从旧字体模块能拿到的（中文字槽、`en*.ttf`）不放，其余**全在**——Roboto、RobotoFlex、SysSans、补字、Emoji、Unicode 共 35 个。它同时充当「全套字体的参照样本」。
- `fonts-ref-core.zip` = **轻量克隆用核心包**，只有校验器真正读的 9 个文件（名字清单 + `fvar`）。仓库里只跟踪它；完整模具体积 220 MB，留在本地和 `_备查/`，不进 git。
- `build_fonts_xml.py` 默认**优先用完整模具**，缺失时自动降级到核心包；两者 A/B 校验都通过。也可以 `--fonts` 显式指定。

> 🔴 别把本地的 220 MB 全量包和 **Release 上那个 112 MB 旧资产**混为一谈：本地这版 `Roboto-Regular.ttf` 是 2,339,068 B 的真可变字体，A 方案 PASS；Release 那个是 3,200 B 空壳，A 方案必挂。

| 文件 | 大小 | 真身 |
|---|---|---|
| `Roboto-Regular.ttf` | 2,339,068 B | 真可变，`fvar` 轴 = `ital` / `wdth` / `wght`，cmap 仅 `U+0000`（度量尺） |
| `en100/300/400/500/700/900.ttf` | 343,888 / 374,180 / 376,344 / 415,060 / 416,424 / 380,316 B | 真静态，字形 2,928~3,297，拉丁 **58/58 全命中**，无 `fvar` |
| `RobotoFlex-Regular.ttf` | 1,731,652 B | 真可变，13 个轴（`GRAD`/`opsz`/`slnt`/`wdth`/`wght`…） |
| `SysSans-En-Regular.ttf` | 374,104 B | 拉丁 **0/62**（度量尺，**不能**当英文源） |

> 🔴 **补字 / Emoji 的兜底来自官方壳，不依赖旧模块完整**：`PlangothicP1/P2.ttf`、`BraillePatterns.ttf`、`TempSeal.ttf`、`NotoColorEmoji.ttf` / `-fallback` / `Flags`、`Unicode16/17/18-new.ttf`、`Unknown-symbol-supplementRegular.ttf`、`ArchaicCuneiformNumerals.ttf`、`SatisarSharada-Regular.ttf`、`Tibetan-Regular.ttf`、`ZUno-Number.ttf`、`Private-UseTest.ttf` 共 25 个，都在官方 17.1.1 壳里（`system/fonts/` 29 个字体 / 272,277,820 B），出包时原样搬运；完整模具里也保留了一份作参照。**成品包实测 35 个条目 / 298,206,942 B。**
>
> **极端实测（2026-12-15）**：拿一个只有 `module.prop` + `system/fonts/400.ttf`（17.6 MB）的旧模块出包，成品 190.9 MB / 89 项——壳的 29 个字体**一个不少、逐字节一致**，只有 `200/300/400/700.ttf` 四槽按规则被旧包中文字体替换。⇒ **旧包再残缺，emoji 和补字也不会丢**；真会丢的唯一情形是「拿旧包当壳」。

## 🔴 先搞清一件事：三种字体，天差地别

**同一个文件名（如 `Roboto-Regular.ttf`）可以是完全不同的东西。构建前必须先验真身。**

| 类型 | 判据 | 典型大小 | 字形数 | cmap | 后果 |
|---|---|---|---|---|---|
| **真可变字体** | 有 `fvar` + `gvar` + `avar` 表 | 2.3 MB | 3,409 | 🔴 **被清空** | 可生成全部字重，但**字符命中不了** ⇒ 英文仍回退中文 |
| **真静态字体** ⭐ | 无 `fvar`，字形完整 | 340 KB ~ 14 MB | ≥ 200 | ✅ 齐全 | ✅ **英文真由自己渲染** |
| **空壳占位** 🔴 | 无 `fvar`，字形极少 | **3,200 B**（zip 内压后 1,993） | **3** | 2 条 | 🔴 纯度量占位 ⇒ 英文回退中文拉丁字形 |

**实测对照：**

```
Roboto-Regular.ttf   2,339,068 B  3409字形/3386有轮廓  fvar ital/wdth/wght  cmap 仅 U+0000  ← 有字形无入口
Roboto-Bold.ttf          1,993 B     3字形             name[1]=MiSans       ← 纯度量空壳
en400.ttf              376,344 B  2956字形  cmap 2954  name=Roboto          ← 真字体，可命中
```

**⇒ 判据不是"大小"也不是"有没有 fvar"，而是 `cmap` 里能不能查到 `A`。**

## 通用流程（A/B 完全共用，只做一遍）

1. **分析旧模块** → `python scripts/extract_fonts.py <旧模块路径>`
   - 输出每个字体的**真身**：可变轴 / 字形数 / cmap 拉丁命中数 / 是否度量尺
   - 末尾给**方案推荐**（A / B）
2. **验字体真身** → 有 `🔴空壳` 先补真字体；有「度量尺」说明英文会回退中文
3. **取出中英文字体** → 从旧模块分离中文字体（`100-900.ttf` / `NotoSansCJK` 系列）和英文字体（若有）
4. **身份确认** → 问 ID / 名称 / 简介；**`author=宁静之雨` 与通知署名必须保留**
5. **方案确认** → 旧模块有没有可用的指定多字重英文：有 ⇒ B；没有 ⇒ A
6. **Fallback** → 问非标准条目是否保留
7. 🔴 **生成 fonts.xml（必跑，不要手写）**

   ```bash
   python scripts/build_fonts_xml.py --scheme a -o fonts.xml   # 方案A
   python scripts/build_fonts_xml.py --scheme b -o fonts.xml   # 方案B
   ```

   脚本内置**硬性校验**，不过就退出码 1，**不要出包**：
   - `sans-serif` 必须有 `weight=400 style=normal`
   - 引用的文件必须真实存在（**参考包缺失直接 FAIL，不静默跳过**）
   - 静态字体不得带 `<axis>`
   - `<axis tag>` 必须是该字体 `fvar` 里真实存在的轴（**读不到 `fvar` 也 FAIL**）

8. 🔴🔴 **组装基底 = 官方 17.1.1 包，字体从旧包按映射填齐**（A/B 通用，出包前必读）
   - **基底取官方 `MFGA-SELFUSE-17.1.1.12-09-alpha.1717180005.zip` 全套壳**，**不要拿旧包当基底**。
   - **（A/B 公共）中文字重按 9 槽位映射全填齐，一个都不能丢。** 🔴「就近取/降级映射」是 **A/B 公共规则**——A 和 B 的中文族用的是同一套映射，与英文走 A 还是 B 无关。`fonts.xml` 引用 100~900 全 9 个，缺哪个哪个字重回退/空白：

     | 产物槽位 | 旧包来源 |
     |---|---|
     | 100.ttf / 200.ttf | 旧包 100.ttf（无 200 时降级映射）|
     | 300.ttf | 旧包 300.ttf |
     | 400.ttf | 旧包 400.ttf |
     | 500.ttf / 600.ttf | 旧包 500.ttf |
     | 700.ttf / 800.ttf / 900.ttf | 旧包 700.ttf |

     映射函数：`min(源字重, key=(|差|, 源值))`，同距取低。
     - 🔴 **别只填官方现存的 4 个槽位（200/300/400/700）就把旧包的 500/100 丢了** —— 这是 2026-12-13 踩过的坑，用户明确要求「尊重旧包字重、不能丢 500」。官方壳只有 4 个中文文件，映射出的 9 个要**逐个写入**（官方缺的直接 `writestr` 新增条目）。
   - 逐条目重写 zip，三个必须注意的细节：
     - 🔴 **每条 `ZipInfo` 必须重建**：`zipfile.ZipInfo(info.filename, date_time=info.date_time)`，再带上 `external_attr` / `compress_type`。直接 `writestr(原info, ...)` 会沿用官方壳的 `orig_filename`，产物解压报 `Bad magic number` / `File name in directory X and header Y differ`。
     - 🔴 **目录条目 `info.is_dir()` 要跳过读内容、写 `b''`**（Python 3.13 对空目录 `read()` 会误报 zip bomb）。
     - 🔴 **校验另开独立 zip 句柄**，别复用写句柄读（同 `Bad magic number`）。
9. **module.prop** → **（A/B 通用）**以官方壳为基底时**只改 `version` / `versionCode` 两行**（如实反映壳版本：`17.1.1.12-09-alpha-{id}` / `1717180005`），其余（`id`/`name`/`author`/`description`/被注释的 `updateJson`）逐字节保留旧包 —— 作者署名、免责声明都在 `description` 里，**别重写**。
10. 🔴 **通知署名（`lang/lang_*.sh` 的 `NOTIFY_BODY`）** → **必查**：官方壳的通知写的是「感谢使用高级全局字体模块MFGA」，会**覆盖掉旧包作者的署名**。模板已把 **4 个语言全部预置为宁静之雨的原文**（zh_CN/en_US/ja_JP/ru_RU，2026-12-14 起；此前只改了 zh_CN 一门，另三门是官方文案，已统一），所以**旧包是同一位作者时不用再动**；**换作者时必须 4 门全换**，只改中文会漏三门。**这句只在 `lang/lang_*.sh`，不在 `module.prop`。**
11. **输出命名** → `{名称去符号}-{ID}-NJZY-MFGA.zip`
12. **出包前自检** → 见「出包检查清单」

## A/B 唯一差异：`sans-serif` 段的英文字体处理

**其余全部一样。A/B 只决定 `sans-serif` 段指向什么，别的地方没有任何分支。**

### 方案A — 可变字体 + axis（默认，与 MFGA 官方一致）

`sans-serif` 用**单个真可变 Roboto**，靠 `<axis tag="wght">` 生成全部 9 个字重。

```xml
<family name="sans-serif">
    <font weight="100" style="normal">Roboto-Regular.ttf
        <axis tag="ital" stylevalue="0" />
        <axis tag="wdth" stylevalue="100" />
        <axis tag="wght" stylevalue="100" />
    </font>
    <font weight="200" style="normal">Roboto-Regular.ttf
        ... <axis tag="wght" stylevalue="200" /> ...
    </font>
    ... 9 个字重全指向同一个 Roboto-Regular.ttf ...
</family>
```

| 项 | 说明 |
|---|---|
| 前提 | `Roboto-Regular.ttf` 必须是**真可变**（`fvar` 含 `wght` 轴） |
| 🔴 英文来源 | **Roboto 的 `cmap` 被清空**（3,409 字形 / 3,386 有轮廓，4 个子表合计 4 条、去重只剩 `U+0000`）⇒ 任何字符都命中不了，英文**实际回退到中文 `100-900.ttf`** |
| 🔴 本质 | Roboto 只当"度量尺"：行高 **1.1719 em**；拉丁字形由中文提供，行高 **1.872 em** ⇒ 两套度量不同 |
| 斜体 | `sans-serif` 家族 **0 个 `italic` 条目**，`ital` 轴取值恒为 `0` ⇒ 斜体走系统几何合成 |
| 体积 | ~2.3 MB（1 个文件） |
| 天气 App | ✅ **OS4 实测正常**（2026-12-13 小米17Pro，冬青黑体 A 方案）。OS3 及更早**可能**排版错乱（旧版真机验证过）；OS4 上不会，原因见「覆盖边界」节 |

### 方案B — 真静态 `en*.ttf` 自渲染英文

`sans-serif` 直接映射英文静态文件（`en100/300/400/500/700/900.ttf`，实测各 **343,888 / 374,180 / 376,344 / 415,060 / 416,424 / 380,316 B**，字形 **2,928~3,297**，**拉丁 58/58 全命中**，无 `fvar`）。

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
| 前提 | `en*.ttf` 必须是**真字体**（字形 ≥ 200、cmap 有拉丁），且真实打进模块 |
| fallback 顺序 | `sans-serif(en*.ttf)` → `unnamed(RobotoFlex)` → `zh-Hans(100-900.ttf)` |
| 🔴 关键 | **`sans-serif` 指向 `en*.ttf` 后，必须删掉 `Roboto-Regular.ttf` 那 9 条**，否则它先命中当度量尺、字符照样查不到（`--scheme b` 已自动删） |
| 缺字重 | 缺 200/600/800 ⇒ 系统按就近取，**这是安全的**，不用补文件 |
| 体积 | ~2.3 MB（6 个文件） |
| 英文字体从哪来 | 从**旧包**逐字节搬真 `en` 文件（别用度量尺 `Roboto-Regular` / `SysSans-En-Regular`，它们拉丁 0/62） |

**三条硬约束（缺一条就会出问题，已逐条实测）：**

| # | 约束 | 违反后果 |
|---|---|---|
| 1 | **必须有 `weight="400" style="normal"`** | 没有 400 正文 → 系统找不到默认字体 |
| 2 | **引用的 `en*.ttf` 必须真实打进模块** | 文件缺失则该字重**没有拉丁字形**，英文显示为空/方块 |
| 3 | **不加 `<axis>` 标签** | `en*.ttf` 是静态字体，无 `fvar` 表，加 axis 无效且可能解析失败 |

> 🔴 **17.0.1/17.1.1 的 `fonts.xml` 里 `en*.ttf` 引用次数是 0**，选方案B 必须用 `build_fonts_xml.py --scheme b` 生成，不能直接拿模板。

### 方案C — 空壳占位（🔴 已废弃）

`sans-serif` 用 18 个 1,993~3,200 B 空壳 `Roboto-*.ttf` 提供行高/间距，拉丁字形靠 fallback 到中文 `100-900.ttf`。机制**与方案A 完全相同**，只是度量尺来自 MiSans 而非 Roboto。参考包里这 18 个空壳已删除，**无法执行**；且方案A 用更准的 Roboto 度量做到了同一件事。保留此节只为解释「旧版为什么会有天气排版问题」。

## 🔴 会不会开不了机

**结论：两个方案都不会。** 依据：

| 事实 | 说明 |
|---|---|
| 挂载是**目录叠加** | `search_dirs.sh` 只 `cp -f` 自己声明的文件到 `$MODPATH/system/...`，不是整目录替换 |
| 官方包本身就缺 88% | 官方 `system/fonts` 只带 **28 个**字体，`fonts.xml` 却引用 **196 个**唯一字体名 —— 包内只覆盖 **23 个**、缺 **173 个**（覆盖率 12%）由系统 ROM 提供，官方包照样正常 |
| `sans-serif` 引用文件都在包内 | A：`Roboto-Regular.ttf` ✅；B：6 个 `en*.ttf` ✅（均已实测校验通过） |
| 400 正文存在 | A 有 `weight=400`；B 有 `weight=400 → en400.ttf` |

真正会让字体出问题的只有三种情况，脚本已全部拦住：

| 错误 | 后果 | 谁拦 |
|---|---|---|
| `sans-serif` 没有 400 normal | 系统找不到默认正文 | `build_fonts_xml.py` |
| 引用了不存在的字体文件 | 该字重无字形（方块/空白） | `build_fonts_xml.py` |
| 静态字体硬加 `<axis>` | 解析异常 | `build_fonts_xml.py` |

**出包前必须跑一遍 `build_fonts_xml.py`，看到 `✅ 全部通过` 再打包。**

### 🔴🔴 这个校验器本身出过漏洞（2026-12-08 修掉，务必知悉）

`assets/fonts-ref.zip` 旧版曾被 `.gitignore` 忽略（220 MB，走 Release 下载），旧版校验逻辑写的是：

```python
if available and name not in available:   # ← 错
```

**`available` 为空时整句短路** ⇒ 从仓库 clone 出来的 skill（必然没这个包）会**跳过文件存在性校验**，把「引用了一个不存在的字体文件」的 XML 判为 `✅ 全部通过`。**防错机制在最需要它的时候正好失效。**

同一类漏洞还有一处：`font_axes()` 读不到 `fvar`（缺 `fonttools`）时旧版直接 `continue` 跳过，**带非法 axis 的 XML 同样会 PASS**。

**现在两条都改成硬失败：**

| 情况 | 旧行为 | 现行为 |
|---|---|---|
| 参考包不存在 / 为空 | 🔴 静默跳过 → PASS | ❌ 直接 FAIL，提示用 `--fonts` 指向真实包 |
| 有 `<axis>` 但读不到 `fvar` | 🔴 静默跳过 → PASS | ❌ FAIL（无法证明轴合法，拒绝放行） |

> ⚠️ **推论：出包前先确认有一个参考包可用。** 完整模具 `fonts-ref.zip`（220 MB / 35 字体）优先，缺失时自动用 `fonts-ref-core.zip`（3.6 MB / 9 字体）；**两个都没有**才 FAIL。clone 场景只需核心包，本地完整模具保持在 `skill/assets/`。
> 5 项负向回归全部实测拦截（删 400 / 引用不存在文件 / 静态加 axis / 不存在的轴 / 参考包丢失），正向 A/B × full/core 四种组合均 PASS。
> 🔴 **唯一不能用的是 Release 上那个 112 MB 旧资产**：里面 `Roboto-Regular.ttf` 是 **3,200 B 空壳**（无 `fvar`、cmap 2 条、`name=MiSans`，与 `Roboto-Bold.ttf` 同一个文件），方案A 稳定报「静态字体却被加 axis」而 FAIL —— 已实测复现（`RC=1`）。本地 220 MB 模具和 3.6 MB 核心包里的 Roboto 都是 2,339,068 B 真可变，都能过。

## 出包检查清单（逐条打勾）

| # | 检查项 | 怎么查 |
|---|---|---|
| 0 | 🔴 **完整模具或核心包至少有一个，且 `Roboto-Regular.ttf` 为 2.3 MB** | `ls -la assets/fonts-ref*.zip`；`unzip -l` 看 Roboto 大小。两个都没有 → 校验器 FAIL（这是修过的漏洞，不是 bug） |
| 1 | `build_fonts_xml.py` 返回 0 | `echo $?` → `0` |
| 2 | `sans-serif` 有 400 normal | 脚本已查 |
| 3 | `sans-serif` 引用的字体全在包内 | 脚本已查 |
| 4 | 方案B 的 6 个 `en*.ttf` 已打进 `system/fonts/`，且是真字体（非度量尺） | `unzip -l 包.zip \| grep en4`；`extract_fonts.py` 已确认 6 个拉丁 58/58 |
| 4b | 🔴 **中文 9 个数字字重全在**（含官方壳没有的 100/500/600/800/900）| `system/fonts/[0-9][0-9][0-9].ttf` 应有 9 个；逐个 MD5 对旧包来源 |
| 5 | `fonts.xml` 能被 `ET.parse()` 解析 | 脚本已查 |
| 6 | 壳脚本对齐 17.1.1 官方 | `md5sum` 比对官方包（`fonts.xml`/`fonts_list.yaml`/`lang/lang_*.sh` 除外——lang 要换成旧包署名，见 #8）|
| 7 | 模块不带 `KernelSU` 不认的旧结构 | 对比官方包目录树 |
| 8 | 🔴 **`lang/lang_*.sh` 的 `NOTIFY_BODY` 是正确署名** | `grep -h NOTIFY_BODY lang/lang_*.sh`。模板默认已是宁静之雨四语言原文；**旧包作者不同时必须 4 门全换**（见「注意事项」的一行命令），不能只改中文 |
| 9 | 🔴 **`module.prop` 只改了版本两行** | `grep -E '^(author\|description\|version\|versionCode)=' module.prop`，author/description 与旧包逐字一致 |
| 10 | 产物能正常解压、无 `Bad magic number` | `unzip -t 包.zip \| tail -1`（对应 §7 的 ZipInfo 坑）|

## 注意事项

| 条目 | 说明 |
|---|---|
| `font_fallback.xml` | 由 `search_dirs.sh` 自动从系统 `/system/etc` 等目录复制覆盖，不用手动管 |
| **空壳检测** | 构建前必跑 `extract_fonts.py`，看到 `🔴空壳` 就别出包 |
| **单个字重（仅 400）** | 告知用户伪粗体风险：系统会合成加粗，笔画可能粘连 |
| **天气 App 的 OS 差异** | **OS4**：A 方案实测正常，不必为天气强上 B；**OS3 及更早**：A 机制（英文回退中文）可能排版错乱，B 才是真修。选 A/B 主要看英文本身 |
| 🔴 **字体文件缺失不会导致不开机** | 挂载是**目录叠加**，官方包只带 28 个字体却引用 196 个唯一名，照样正常开机，缺的由 ROM 补 |
| 🔴 **"系统 ROM 兜底"≠"可以不带旧包字重"** | 上一条针对**小语种字体**；`fonts.xml` 明引用的 9 个**中文字重 + 6 个 en**（方案B）是模块**主字体**，必须逐个填齐。开机没问题 ≠ 字体完整 |
| 模块安装顺序 | **卸载旧模块 → 重启 → 安装新模块 → 重启**（meta-overlayfs 需刷新）|
| 🔴 依赖 fonttools | `pip install fonttools`（真身检测 + 硬性校验都要）。**国内镜像可能没同步**：清华源报 `No matching distribution`，改官方 PyPI（`--index-url https://pypi.org/simple/`）或阿里源（`https://mirrors.aliyun.com/pypi/simple/`）。受管 venv 加 `--no-cache-dir` |
| 🔴 缺 fonttools 的隐蔽坑 | 不只是校验 FAIL：`extract_fonts.py` 缺它时 `inspect` 全返回 -1，**把真 `en*.ttf` 误判成度量尺、英文映射输出空、方案推荐错判成 A**（实测某包 6 个拉丁 58/58 的真字体全被误杀）。装好重跑即恢复，别急着判包坏 |
| 🔴 **以官方壳为基底的署名坑**（2026-12-13 实测）| 官方壳把作者署名写在**两处**：`module.prop` 的 `description`、`lang/lang_*.sh` 的 `NOTIFY_BODY`（4 语言）。只换 module.prop 不够——装好后**启动通知仍显示官方文案**。模板已把 4 语言预置为宁静之雨原文，但 `description` 那处仍要逐字节保留旧包 |
| 路径别混用 | Git Bash 的 `/tmp` 与 Windows 版 Python 的 `/tmp` 不是同一处；Windows 上给脚本传 `D:/...` 绝对路径 |

回填署名的一行命令（以旧包为准，4 语言一次改完）：

```bash
OLD=旧包.zip
for L in zh_CN en_US ja_JP ru_RU; do
  NEW=$(unzip -p "$OLD" "lang/lang_$L.sh" | grep '^NOTIFY_BODY=')
  [ -n "$NEW" ] && sed -i "s|^NOTIFY_BODY=.*|$NEW|" "lang/lang_$L.sh"
done
grep -h '^NOTIFY_BODY=' lang/lang_*.sh
```

## 🔴 覆盖边界与排查纪律（2026-12-14 沉淀）

**OverlayFS 只替换系统级字体。App 自己管理的字体，无论藏在哪都盖不到。**

| 现象 | 真相 |
|---|---|
| 小红书不跟随 | 用 `files/xhs_font/` 自带方正悠黑，不走系统 family |
| 天气 App 字体/排版 | OS4 由**定制 Flutter 引擎自带字体**加载，模块盖不到 ⇒ 这解释了「A 方案在 OS4 天气正常」，与 12-13 真机实测互证（不是 A 修好了天气，是根本盖不到）|
| 酷安是 Flutter 却显示楷体 | **Flutter 架构本身不是障碍**，系统级字体照样生效；能不能盖取决于它有没有自带字体，不是框架 |
| so 里出现 `MiSans body1` | 那是 **textTheme 样式名**，不是字体请求。系统 `fonts.xml` 里没有 `family="MiSans"`，证明不了任何事 |

**排查纪律：先取证，再结论。** 用 adb 读 App 私有目录和 APK，放大手机截图核对字形；**不要**凭「看起来像」推断字体来源。

## 批量出包（多字体 × A/B）

一次给 12 个旧包各出 A/B 两份（24 份 / 3.81 GB）实测 **11.5 分钟**，做法：一个 `build_all.py` 循环，每个包只做「读壳 → 换 4 样 → 重写 zip → 校验」。三个必踩的坑：

| 坑 | 现象 | 解法 |
|---|---|---|
| 复用 `ZipInfo` | `Bad magic number` / `File name in directory X and header Y differ` | 每条重建 `ZipInfo`（见 §8）|
| 目录条目当文件读 | Python 3.13 报 zip bomb | `info.is_dir()` 跳过，写 `b''` |
| 校验正则误报 | 带 `<axis>` 子节点的引用被判「空文件名」 | 用 `>\s*([^<>\s]+\.ttf)`，别用 `>([^<>]+\.ttf)<` |

## 与隐藏环境的关系

字体模块与 root 隐藏**不冲突**，但有两个坑：

| 坑 | 说明 | 详见 |
|---|---|---|
| **「默认卸载模块」全局开关** | KernelSU 出厂是开启的，不关它字体等于白装 | `小米17Pro解锁BL/Root环境隐藏与银行App兼容.md` §2.2 |
| **ZN 排除列表策略** | 必须选「仅还原挂载」，选「强制」会让 `zygisk/` 组件失效 | 同上 §2.3 |

MFGA 的 `zygisk/` 目录是 `DisableMiOverlay`（关小米自带字体 overlay），不是字体注入。它失效的后果很轻：银行 App 内字体回退默认，但功能正常、检测通过。

## 参考

| 文档 | 内容 |
|---|---|
| `小米17Pro解锁BL/字体模块方案.md` | 本机实测分析（含真字体 MD5、fonts.xml 架构对比、§8 出包规则）|
| `小米17Pro解锁BL/Root环境隐藏与银行App兼容.md` §6 | 字体与隐藏模块的冲突矩阵 |
| 上游 `Numbersf/MakeFontsGreatAgain` tag `1717180005` | MFGA 17.1.1 基础设施来源 |
