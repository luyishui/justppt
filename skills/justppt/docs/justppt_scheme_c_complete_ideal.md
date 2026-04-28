# JustPPT 方案 C 完整版：Image-native + Contract-driven 的可编辑 PPT 生成系统

> 版本：理想化完整方案 / 供技术评审  
> 定位：不是复刻 `ppt-image-first`，而是在其 **Conversation-first / Image-first** 思路上，加入“结构化契约、图层路由、模板画像、自动 QA、可控返修”的完整生成系统。  
> 核心目标：在不牺牲 AI 图像生成视觉质量的前提下，尽可能提高 PPT 的可编辑性、可控性、可返修性和可交付稳定性。

> 项目名称：JustPPT  
> Skill 名称：`justppt`  
> 主目录：`justppt/`

---

## 0. 一句话定义

方案 C 是一种 **以图像生成负责高质感视觉，以结构化契约负责版式和坐标，以原生 PPT 元素负责高频可编辑内容，以分层资产负责局部返修** 的混合型 PPT 生成方案。

它既不走“整页图片塞进 PPT”的纯 Image-first 路线，也不走“全部用 SVG / python-pptx 代码绘制”的纯代码路线，而是把每个页面元素按用途分配给最适合的生成方式：

```text
高质感视觉 / 写实场景 / 氛围背景     → 图像生成
标题、正文、页脚、表格、数字、注释   → PPT 原生文本 / 原生表格
流程图、关系图、简单几何结构         → SVG / PPT 原生形状
图标、人物、产品、装饰、主视觉       → 分层图像资产
模板 logo、页码、品牌条、母版元素    → 模板继承 / 原生元素
```

方案 C 的真正重点不是“到底分几层”，而是：

```text
每页先生成一个可执行的 layer_manifest，
再由 renderer_router 决定每个元素用 bitmap / SVG / native text / native shape / template element 哪条路径实现。
```

---

## 1. 为什么不能只做方案 A 或方案 B

### 1.1 只做方案 A 的问题

方案 A 的优势是视觉质量强，因为它依赖图像生成模型完成视觉表达。但如果全页面都变成位图，即使分成若干透明 PNG 图层，仍然有明显边界：

1. 图层内部不可编辑；
2. 文字如果烤进图片，后续修改痛苦；
3. 图层越多，生成、裁剪、抠图、QA、返修链条越长；
4. 绝对坐标对图像模型来说不是完全可靠；
5. 白底 / 黑底抠图在浅色、半透明、阴影、发光、毛发、玻璃质感场景下会出现边缘问题。

所以方案 A 可以作为视觉能力核心，但不能作为唯一架构。

### 1.2 只做方案 B 的问题

方案 B 的优势是极致可编辑、成本低、坐标精准，但它的视觉上限明显低：

1. 很难生成照片级质感；
2. 很难生成复杂材质、光影、景深、纹理；
3. 很难做创意封面、品牌路演、文旅宣传、产品氛围图；
4. LLM 写复杂 SVG 时也会出错；
5. Office / WPS 对复杂 SVG 的兼容性并不总是稳定。

所以方案 B 可以作为结构化元素的工具，但不能承担所有视觉表达。

### 1.3 方案 C 的判断

方案 C 的判断是：

```text
不要追求“所有元素都可编辑”，也不要接受“整页完全不可编辑”。
应该让最需要编辑的东西原生化，让最需要美感的东西图像化，让最需要准确的东西结构化。
```

这才是更接近真实 PPT 生产的路径。

---

## 2. 方案 C 的核心原则

### 2.1 用户前台轻量，系统后台复杂

用户不应该被迫填写大量参数表。用户应该像客户一样参与关键决策：

1. 需求是否理解对；
2. 内容结构是否对；
3. 风格方向是否对；
4. 生成前蓝图是否可以锁定；
5. 初稿哪些地方需要返修。

后台可以有复杂的状态机、manifest、QA、模板解析、资产缓存，但前台应该尽量表现为“提案—确认—生成—评审—返修”。

### 2.2 先确认，再批量生成

生成 20～30 页 PPT 前，必须避免“直接全量开跑”。比较合理的确认点是：

```text
CP1：需求与内容方向确认
CP2：风格方向确认，必须有真实预览图
CP3：逐页蓝图与模板约束确认
CP4：小样页确认，建议先生成 2～3 页完整页面
CP5：全量生成后评审确认
```

其中 CP4 很关键。即使 CP1～CP3 都正确，也应该先跑几页代表性页面，包括：

1. 封面页；
2. 目录 / 章节页；
3. 信息密度较高的正文页；
4. 如有必要，再加一个图表页或案例页。

这样可以提前发现风格、文字可读性、模板兼容和图层策略的问题。

### 2.3 不是固定 5 层，而是按“编辑意图”动态分层

固定 5 层太粗。真正应该问的是：

```text
这个元素后续会不会经常改？
这个元素是否需要高质感？
这个元素是否需要准确表达数据或文字？
这个元素是否可能被单独替换？
这个元素是否可以被模板继承？
```

由此动态生成图层。典型图层角色包括：

| 图层角色 | 推荐实现方式 | 是否高频可编辑 |
|---|---|---|
| `background_atmosphere` | 整页或局部位图 | 低 |
| `hero_visual` | 位图资产 / 局部生成 | 中 |
| `decorative_texture` | 位图或 SVG | 低 |
| `container_system` | SVG / PPT 原生形状 | 中 |
| `diagram_structure` | SVG / PPT 原生形状 | 高 |
| `data_chart` | 原生图表 / SVG | 高 |
| `title_text` | 原生文本；艺术字可特殊处理 | 高 |
| `body_text` | 原生文本 | 极高 |
| `caption_label` | 原生文本 | 高 |
| `logo_footer_page_number` | 模板 / 原生元素 | 高 |
| `effect_text` | 视情况：原生文本 + 效果，或位图 | 中 |

### 2.4 所有生成都必须有结构化契约

不能让 AI “凭感觉把东西放到页面上”。每页必须先形成 `layer_manifest.json`。

`layer_manifest` 的作用是：

1. 规定画布尺寸；
2. 规定每个元素的 bbox；
3. 规定图层顺序；
4. 规定实现方式；
5. 规定是否可编辑；
6. 规定是否允许遮挡；
7. 规定文字安全区；
8. 规定 QA 检查项；
9. 规定返修时应该重做哪个对象。

---

## 3. 系统总体架构

```text
User / Chat Interface
        ↓
Conversation Orchestrator
        ↓
Project State Store
        ↓
Planning Layer
  - Intake Analyzer
  - Content Planner
  - Outline Normalizer
  - Template Profiler
  - Style Planner
  - Slide Blueprint Planner
        ↓
Contract Layer
  - Design Spec
  - Slide Blueprint
  - Template Profile
  - Layer Manifest
  - Asset Registry
        ↓
Generation Layer
  - Image Prompt Builder
  - Image Provider Adapter
  - Matte / Alpha Pipeline
  - SVG Builder
  - Native PPT Element Builder
        ↓
Assembly Layer
  - PPTX Builder
  - Template Applier
  - Font / Theme Binder
  - Render Preview
        ↓
QA Layer
  - Geometry QA
  - Readability QA
  - Alpha QA
  - Brand QA
  - File QA
        ↓
Review / Retouch Layer
  - Review UI
  - Feedback Parser
  - Retouch Router
  - Version Manager
        ↓
Final PPTX + Source Package
```

---

## 4. 用户可能有规划时，方案 C 如何处理

用户可能有三种输入状态。

### 4.1 用户只有一个主题

例如：

```text
帮我做一个关于 AI Agent 的 25 页路演 PPT。
```

处理方式：

1. 先做轻量 intake；
2. 生成 `content_report.md`；
3. 提出叙事主线和章节结构；
4. 用户确认后再进入风格阶段。

### 4.2 用户已有大纲，但没有逐页内容

例如：

```text
我要讲两大部分：第一部分是行业趋势，第二部分是产品方案。
大概 25 页。
```

处理方式：

1. 不要推翻用户规划；
2. 先把用户规划规范化为 `outline_map.md`；
3. 补齐章节间逻辑；
4. 给出推荐页数分配；
5. 用户确认后生成 `slide_blueprint.md`。

### 4.3 用户已有逐页规划

例如：

```text
第 1 页封面，第 2 页目录，第 3～8 页讲背景，第 9～16 页讲方案……
每页大概讲什么我已经列好了。
```

处理方式：

1. 把用户规划直接作为最高优先级输入；
2. 生成 `user_plan_normalized.json`；
3. 检查是否存在页数过密、逻辑跳跃、重复内容、缺少过渡页；
4. 只提出必要的改进建议；
5. 用户确认后进入模板画像和风格阶段。

关键原则：

```text
用户已有规划时，AI 不应该重新发明一套结构，而应该做“整理、补洞、降噪、可视化翻译”。
```

---

## 5. 用户上传模板时，方案 C 如何处理

模板不是简单“套进去”。模板需要被解析成约束。

### 5.1 模板解析四层

| 层级 | 提取内容 | 用途 |
|---|---|---|
| Canvas Layer | 页面尺寸、比例、边距 | 决定画布和坐标系 |
| Brand Layer | 字体、颜色、logo、页脚、页码 | 保证品牌一致 |
| Layout Layer | 标题区、正文区、图片区、章节页结构 | 生成 layout grid |
| Style Evidence Layer | 线条、容器、装饰、节奏、留白 | 作为风格参考 |

### 5.2 模板约束等级

模板质量和规范性不同，因此不能一律承诺“完全继承”。建议分三级：

```text
strict：严格继承 logo、字体、颜色、页脚、安全区
guided：继承主要风格，但允许页面视觉创新
loose：模板只作为参考，以新风格预览为准
```

### 5.3 模板画像输出

模板解析后输出：

```text
template_profile.json
template_evidence.md
template_asset_pack/
```

其中 `template_profile.json` 会被后续 `slide_blueprint`、`layer_manifest` 和 PPTX builder 读取。

---

## 6. 完整工作流程

## Stage 0：项目初始化

### 输入

用户需求、上传材料、旧 PPT、模板、logo、图片、文本大纲、报告、数据表等。

### 动作

1. 创建项目目录；
2. 创建 `project_state.json`；
3. 记录所有输入文件；
4. 判断用户材料完整度；
5. 判断是否需要模板解析；
6. 判断是否已有逐页规划。

### 输出

```text
project_state.json
inputs/
```

---

## Stage 1：轻量 Intake 与基线判断

### 目标

在不过度打扰用户的情况下，确认最关键的信息。

### 推荐只问 4 类问题

1. 这套 PPT 用来做什么？
2. 面向谁讲？
3. 大概多少页或讲多久？
4. 有没有必须使用的材料、模板、logo、风格禁区？

如果用户已经给了这些信息，不要重复问。

### 输出

```text
baseline_judgment.md
```

包括：

```text
deck_goal
audience
recommended_deck_type
page_range
narrative_spine
available_materials
missing_critical_information
risk_notes
```

### 确认点 CP1

向用户展示基线判断，让用户确认或修正。

---

## Stage 2：内容基底 / 用户规划归一化

### 目标

先把“要讲什么”搞清楚，再做风格。

### 两种路径

#### Path A：用户无完整规划

生成：

```text
content_report.md
```

内容包括：

1. 主题背景；
2. 核心问题；
3. 叙事主线；
4. 章节候选；
5. 页面候选；
6. 可视化候选；
7. 论证风险；
8. 需要用户补充的信息。

#### Path B：用户已有规划

生成：

```text
user_plan_normalized.json
outline_map.md
```

处理包括：

1. 保留用户原始意图；
2. 合并重复页面；
3. 标注信息密度；
4. 标注缺失证据；
5. 标注适合图像化、图表化、原生文本化的内容；
6. 形成推荐页序。

### 输出

```text
content_report.md
outline_map.md
user_plan_normalized.json
```

---

## Stage 3：模板画像

### 触发条件

用户上传了模板、旧 PPT、品牌材料、logo 或 VI 规范。

### 动作

1. 读取 PPT 页面尺寸；
2. 提取主题色；
3. 提取字体；
4. 提取 logo 和固定页脚；
5. 分析母版 / 版式；
6. 识别安全区；
7. 识别可继承元素和不可继承元素。

### 输出

```text
template_profile.json
template_evidence.md
template_assets/
```

### 风险提示

如果模板本身质量差、页面不统一、母版混乱，应提示用户：

```text
这个模板可以作为品牌和视觉参考，但不建议严格逐页套用。
```

---

## Stage 4：风格方向提案与真实预览

### 目标

在正式生成前，让用户看到真实画面，而不是只看文字描述。

### 动作

1. 生成 2～4 套风格方向；
2. 每套方向给出简短 proposal card；
3. 每套方向生成真实预览图；
4. 预览页必须包含真实内容，不使用 lorem ipsum；
5. 建议每套方向至少预览：
   - 封面；
   - 目录 / 章节页；
   - 高信息密度正文页。

### 输出

```text
style_proposals.md
preview_images/
preview_review.html
```

### 确认点 CP2

用户选择一个方向，或要求基于某个方向微调。

---

## Stage 5：风格反演与设计规范锁定

### 目标

不是简单记录“用户喜欢方案 2”，而是反推出用户真正喜欢的视觉特征。

### 输出

```text
design_spec.md
```

包括：

1. 亮度世界；
2. 色彩系统；
3. 材质语言；
4. 光影深度；
5. 容器语法；
6. 章节页语法；
7. 正文页信息密度；
8. 图像 / 文字比例；
9. 模板继承等级；
10. 禁止事项。

### 风格反演分类

```text
必须延续的特征
需要确认是否全套延续的特征
只在预览图中偶然成立、不建议锁死的特征
```

---

## Stage 6：逐页蓝图

### 目标

把内容规划变成“每页具体要做什么”。

### 输出

```text
slide_blueprint.md
```

每页包括：

```yaml
slide_id: S01
slide_type: cover / toc / section / body / chart / case / summary
message_goal: 这一页要让观众记住什么
content_blocks:
  - title
  - key_points
  - evidence
  - chart_data
visual_intent: 视觉意图
layout_hint: 布局建议
editable_priority:
  title: high
  body: high
  hero_visual: medium
  background: low
risk_notes:
  - 文字可能过多
  - 需要数据来源确认
```

### 关键原则

正文内容、数字、页脚、注释、表格尽量不要烤进图里，而是留给 PPT 原生元素。

---

## Stage 7：图层策略与 layer_manifest

### 目标

每页生成可执行的图层契约。

### 输出

每页一个：

```text
manifests/S01.layer_manifest.json
```

### Manifest 示例

```json
{
  "slide_id": "S04",
  "canvas": {
    "width_px": 1792,
    "height_px": 1024,
    "ppt_width_in": 13.333,
    "ppt_height_in": 7.5
  },
  "template_constraints": {
    "safe_margin_px": 64,
    "logo_zone": [1500, 900, 220, 60],
    "footer_zone": [64, 940, 1660, 40]
  },
  "layers": [
    {
      "layer_id": "bg_atmosphere",
      "role": "background_atmosphere",
      "renderer": "bitmap_fullpage",
      "bbox": [0, 0, 1792, 1024],
      "editable": false,
      "z_index": 0
    },
    {
      "layer_id": "hero_visual",
      "role": "hero_visual",
      "renderer": "bitmap_cutout",
      "bbox": [960, 160, 650, 520],
      "editable": "replaceable",
      "matte_policy": "auto_contrast_matte",
      "z_index": 10
    },
    {
      "layer_id": "main_title",
      "role": "title_text",
      "renderer": "native_text",
      "bbox": [96, 96, 760, 120],
      "editable": true,
      "font_size": 44,
      "z_index": 100
    },
    {
      "layer_id": "body_points",
      "role": "body_text",
      "renderer": "native_text",
      "bbox": [100, 260, 720, 420],
      "editable": true,
      "font_size": 24,
      "z_index": 100
    }
  ],
  "qa_rules": {
    "check_text_contrast": true,
    "check_layer_overlap": true,
    "check_template_safe_zone": true,
    "check_alpha_edge": true
  }
}
```

### Renderer Router

`renderer_router` 根据元素角色决定实现方式：

| renderer | 用途 |
|---|---|
| `bitmap_fullpage` | 整页背景 / 氛围底图 |
| `bitmap_region` | 局部矩形视觉 |
| `bitmap_cutout` | 透明 PNG 图层 |
| `svg_group` | 简单矢量结构 / 图标 / 流程 |
| `native_text` | PPT 原生文本 |
| `native_shape` | PPT 原生形状 |
| `native_chart` | PPT 原生图表 |
| `template_element` | logo、页码、品牌条等 |

---

## Stage 8：图像生成与透明化处理

### 目标

只让图像模型生成它擅长的东西，不让它承担精准文字和复杂数据。

### 8.1 图像任务类型

```text
fullpage_background_generation
hero_visual_generation
decorative_asset_generation
local_region_generation
style_preview_generation
```

### 8.2 白底 / 黑底 / 灰底 Matte 策略

不应固定“全部白底”。应使用自动 matte 策略：

```text
深色主体 → 白底
浅色主体 → 黑底
半透明 / 发光 / 阴影复杂主体 → 中性灰底或局部 mask
玻璃 / 烟雾 / 毛发 / 复杂边缘 → 尽量避免透明抠图，改用局部矩形图层或整页合成
```

### 8.3 抠图流程

1. 生成带 matte 背景的图；
2. 根据 bbox 裁剪；
3. 使用背景色差分生成 alpha；
4. 边缘羽化；
5. 去白边 / 去黑边；
6. 保留合理阴影；
7. 输出透明 PNG；
8. 生成 alpha QA 报告。

### 8.4 重要边界

以下场景不建议强行做透明 PNG：

1. 半透明玻璃；
2. 烟雾、火焰、光效；
3. 毛发、复杂植物边缘；
4. 大面积柔和阴影；
5. 与背景强耦合的光影；
6. 复杂空间透视场景。

这些场景应该改为：

```text
整页背景生成
局部矩形视觉图层
或背景 + 主体一次性合成
```

---

## Stage 9：SVG / 原生结构生成

### 目标

把需要准确、可编辑的结构交给 SVG 或 PPT 原生形状，而不是交给图像模型。

### 适合 SVG / 原生形状的内容

1. 流程图；
2. 时间线；
3. 组织架构；
4. 简单关系图；
5. 分支树；
6. 容器卡片；
7. 分割线；
8. 简单图标；
9. 标注框；
10. 数据图表的非复杂部分。

### 原则

```text
结构要准确的，不交给图像生成。
文字要可改的，不烤进图片。
视觉要惊艳的，不强迫 SVG 实现。
```

---

## Stage 10：PPTX 组装

### 目标

根据 manifest 把所有资产写入 PPTX。

### 写入顺序

```text
template base
→ background bitmap
→ decorative bitmap / SVG
→ hero visual
→ native shapes
→ charts
→ native text
→ fixed template elements
```

### 坐标换算

所有元素以 1792×1024 px 画布规划，再换算到 PPT 英寸坐标。

```text
ppt_x = px_x / canvas_width_px * ppt_width_in
ppt_y = px_y / canvas_height_px * ppt_height_in
ppt_w = px_w / canvas_width_px * ppt_width_in
ppt_h = px_h / canvas_height_px * ppt_height_in
```

### 输出

```text
output/deck_v1.pptx
renders/deck_v1_pages/
```

---

## Stage 11：自动 QA

### 目标

不要把明显错误交给用户发现。

### QA 类型

| QA | 检查内容 | 失败处理 |
|---|---|---|
| Geometry QA | bbox 越界、层级错误、碰撞 | 自动修复或退回 manifest |
| Readability QA | 文本对比度、字号、背景干扰 | 加遮罩或调整文本区 |
| Alpha QA | 白边、黑边、阴影断裂 | 重新抠图或改为矩形图层 |
| Brand QA | logo、安全区、字体、颜色 | 修正或提示 |
| Content QA | 标题是否对应蓝图、数字是否可信 | 提醒用户确认 |
| File QA | PPTX 是否可打开、图片是否丢失 | 重新组装 |

### 输出

```text
qa_report.json
qa_summary.md
```

---

## Stage 12：评审 UI 与用户返修

### 目标

PPT 生成后不要直接结束，而是进入评审。

### Review UI 应包含

1. 每页渲染图；
2. 每页图层列表；
3. 点击图层反馈；
4. 快速反馈类型：
   - 改文字；
   - 改图片；
   - 改布局；
   - 改风格；
   - 整页重做；
5. 生成结构化 `review_report.json`。

### 输出

```text
review.html
review_report.json
```

---

## Stage 13：返修路由

### 目标

用户说“第 4 页主视觉太科幻，正文第二条改短一点”时，系统要知道该改哪里，而不是全页盲目重做。

### Retouch Router

读取：

```text
review_report.json
layer_manifest.json
asset_registry.json
slide_blueprint.md
```

输出：

```text
retouch_plan.json
```

示例：

```json
{
  "actions": [
    {
      "slide_id": "S04",
      "target_layer": "hero_visual",
      "route": "regenerate_bitmap_cutout",
      "reuse": ["bbox", "style_anchor", "matte_policy"],
      "change_request": "less sci-fi, more business"
    },
    {
      "slide_id": "S04",
      "target_layer": "body_points",
      "route": "edit_native_text",
      "change_request": "shorten bullet 2"
    }
  ]
}
```

### 路由原则

```text
文字问题 → 改 native_text
结构问题 → 改 native_shape / SVG
主视觉问题 → 重生对应图层
背景氛围问题 → 重生背景或整页视觉
风格系统问题 → 回到 design_spec
内容逻辑问题 → 回到 slide_blueprint
```

---

## Stage 14：终稿导出与源文件包

### 最终交付

```text
final/deck_final.pptx
final/source_package.zip
final/review_report_final.md
```

### Source Package 包含

1. `project_state.json`
2. `content_report.md`
3. `design_spec.md`
4. `slide_blueprint.md`
5. `spec_lock.md`
6. `template_profile.json`
7. `manifests/*.layer_manifest.json`
8. `assets/`
9. `prompts/`
10. `qa_report.json`
11. `review_report.json`
12. `final.pptx`

---

## 7. 项目状态文件

### 为什么必须有 project_state.json

这个流程太长，不能靠模型记忆。必须有项目状态文件来记录：

1. 当前阶段；
2. 用户已确认的内容；
3. 哪些文件已经生成；
4. 哪些页面已完成；
5. 哪些资产可以复用；
6. 哪些任务失败；
7. 当前版本号；
8. 下一步该做什么。

### 示例

```json
{
  "project_id": "deck_001",
  "status": "style_confirmed",
  "current_stage": "slide_blueprint",
  "confirmed": {
    "baseline": true,
    "content_report": true,
    "style_direction": true,
    "slide_blueprint": false,
    "sample_pages": false,
    "full_generation": false
  },
  "canvas": {
    "width_px": 1792,
    "height_px": 1024,
    "ratio": "16:9"
  },
  "inputs": {
    "brief": "inputs/brief.md",
    "template": "inputs/template.pptx",
    "materials": []
  },
  "planning": {
    "content_report": "planning/content_report.md",
    "design_spec": "planning/design_spec.md",
    "slide_blueprint": null,
    "template_profile": "planning/template_profile.json"
  },
  "versions": []
}
```

---

## 8. Skill 应该怎么拆

### 8.1 不建议第一版拆成一堆 Skill

虽然系统内部有很多模块，但对用户来说，不建议暴露成十几个 Skill。Skill 太多会导致触发混乱、上下文割裂、用户不知道该调用哪个。

更合理的做法是：

```text
1 个主 Skill + 若干脚本 / references / templates
```

主 Skill 负责：

1. 对话流程；
2. 确认点；
3. 状态推进；
4. 调用脚本；
5. 读写结构化文件；
6. 控制生成前后顺序。

脚本负责：

1. 解析模板；
2. 生成 / 校验 manifest；
3. 抠图；
4. 组装 PPTX；
5. 渲染预览；
6. QA；
7. 生成 review UI。

### 8.2 可以后续拆成 3 个 Skill

如果系统变大，可以拆成：

```text
deck-orchestrator-skill
image-layer-pptx-skill
deck-review-retouch-skill
```

但第一版不建议这么做。第一版应该优先让一条完整链路能跑通。

---

## 9. 推荐目录结构

```text
justppt/
│
├── SKILL.md
├── README.md
├── AGENTS.md
│
├── references/
│   ├── workflow.md
│   ├── conversation_framework.md
│   ├── style_system.md
│   ├── layer_manifest_spec.md
│   ├── template_profile_spec.md
│   ├── matte_policy.md
│   └── qa_rules.md
│
├── templates/
│   ├── content_report_template.md
│   ├── design_spec_template.md
│   ├── slide_blueprint_template.md
│   ├── spec_lock_template.md
│   ├── layer_manifest_template.json
│   └── project_state_template.json
│
├── scripts/
│   ├── init_project.py
│   ├── profile_template.py
│   ├── validate_manifest.py
│   ├── build_image_prompts.py
│   ├── matte_cutout.py
│   ├── assemble_pptx.py
│   ├── render_pptx_preview.py
│   ├── run_qa.py
│   ├── build_review_html.py
│   └── route_retouch.py
│
├── assets/
│   ├── preview_shell/
│   ├── review_shell/
│   └── default_theme/
│
└── examples/
    └── demo_project/
```

---

## 10. SKILL.md 应该写什么

`SKILL.md` 不应该写成论文，而应该写成操作规程。它应该短、硬、可执行。

### 10.1 SKILL.md 结构建议

```markdown
---
name: justppt
description: Create high-visual-quality, partially editable PowerPoint decks using a conversation-first, image-native, contract-driven workflow. Use when the user asks to create or regenerate PPT/deck/slides and needs strong visual design, editable text, template adaptation, review, and retouch.
---

# Mission

You create presentation decks through a conversation-first workflow.
Do not directly generate the final deck before confirmation checkpoints.

# Non-negotiable principles

1. Do not burn regular body text into images unless explicitly approved.
2. Use native PPT text for titles, body, captions, page numbers, and footers.
3. Use image generation for high-value visuals only.
4. Use layer_manifest.json as the source of truth for page assembly.
5. Ask for user confirmation before full deck generation.
6. If the user provides a template, profile it before generating final pages.
7. Always produce review artifacts before final export.

# Workflow

Stage 0: initialize project_state.json
Stage 1: intake and baseline judgment
Stage 2: content report or user plan normalization
Stage 3: template profiling if template exists
Stage 4: style proposals with real previews
Stage 5: design_spec and style lock
Stage 6: slide_blueprint
Stage 7: layer_manifest per slide
Stage 8: sample pages
Stage 9: user confirmation
Stage 10: full generation
Stage 11: PPTX assembly
Stage 12: QA
Stage 13: review UI
Stage 14: retouch loop
Stage 15: final export
```

---

## 11. 给 Skill Creator / Codex 的需求描述

下面这段可以直接给 Skill Creator 或 Codex，让它根据需求创建初版 Skill。

```markdown
我想创建一个新的 Codex Skill，名字暂定为 `justppt`。

这个 Skill 的目标不是传统代码生成 PPT，也不是简单把整页图片塞进 PPT，而是生成一种高视觉质量、部分可编辑、可评审、可返修的 PowerPoint 生成工作流。

核心理念：
1. Conversation-first：用户像客户一样参与关键确认，不让用户填写复杂参数表。
2. Image-native：高质感视觉优先由图像生成完成，包括封面、背景、主视觉、氛围图、装饰资产。
3. Contract-driven：所有页面在正式生成前必须有结构化契约，包括 `project_state.json`、`design_spec.md`、`slide_blueprint.md`、`template_profile.json`、`layer_manifest.json`。
4. Hybrid editable：标题、正文、页脚、页码、表格、数字等高频修改内容必须用 PPT 原生文本或原生形状；复杂视觉才使用图片。
5. Template-aware：如果用户上传模板或旧 PPT，必须先解析模板，提取尺寸、颜色、字体、logo、安全区、页脚、版式气质，然后决定严格继承还是作为参考。
6. Review-first：不要首次生成后直接导出终稿，必须生成预览或 review.html，让用户反馈后再返修。
7. Retouch-routed：返修时不要默认整页重做，而要根据用户反馈路由到 text edit、native shape edit、image layer regeneration、full-page regeneration 或 blueprint revision。

请帮我创建这个 Skill 的完整目录结构，包括：

- `SKILL.md`
- `README.md`
- `references/workflow.md`
- `references/conversation_framework.md`
- `references/layer_manifest_spec.md`
- `references/template_profile_spec.md`
- `references/matte_policy.md`
- `references/qa_rules.md`
- `templates/content_report_template.md`
- `templates/design_spec_template.md`
- `templates/slide_blueprint_template.md`
- `templates/project_state_template.json`
- `templates/layer_manifest_template.json`
- `scripts/` 下的 Python 脚本骨架：
  - `init_project.py`
  - `profile_template.py`
  - `validate_manifest.py`
  - `matte_cutout.py`
  - `assemble_pptx.py`
  - `run_qa.py`
  - `build_review_html.py`
  - `route_retouch.py`

第一版不要实现复杂图像 API 调用，可以先把 image generation adapter 做成接口或占位层。
第一版重点是跑通：
用户需求 → 内容确认 → 风格预览 → 蓝图 → manifest → PPTX 组装 → QA → review → 返修计划。

请注意：
- `SKILL.md` 要短而可执行，不要写成长篇论文。
- 复杂规范放进 `references/`。
- 模板和 JSON schema 放进 `templates/`。
- 脚本要有清晰命令行参数、输入输出文件说明和错误处理。
- 所有阶段都要读写 `project_state.json`，不要依赖模型记忆。
- 每个阶段都要有“是否需要用户确认”的规则。
- 默认 16:9，1792×1024 px 作为图像规划画布，但 PPTX 中要换算到 13.333×7.5 inches。
```

---

## 12. 第一版实现边界建议

### V1 不建议做的事

1. 不要一开始承诺全元素可编辑；
2. 不要一开始支持所有 PPT 模板复杂母版；
3. 不要一开始做复杂交互式 review UI；
4. 不要一开始做几十种图层；
5. 不要一开始做自动读取所有图像模型能力。

### V1 应该先做到

1. 用户对话确认；
2. 内容基底；
3. 风格真实预览；
4. 模板基础画像；
5. 每页底图 + 原生文字；
6. 少量图层 cutout；
7. `layer_manifest.json`；
8. PPTX 组装；
9. 基础 QA；
10. review 页面；
11. 返修计划。

---

## 13. 最大技术风险

### 13.1 图像模型不听精确坐标

解决：

1. 坐标由 manifest 控制；
2. 图像模型只负责 bbox 内的视觉；
3. 生成后裁剪；
4. 严格 QA；
5. 失败时重试或降级为矩形图层。

### 13.2 抠图边缘不好

解决：

1. 使用 auto contrast matte；
2. 浅色主体用黑底；
3. 深色主体用白底；
4. 复杂半透明主体不用透明图层；
5. alpha QA 失败后自动降级。

### 13.3 用户上传模板质量差

解决：

1. 模板画像时输出风险；
2. 分 strict / guided / loose 三种继承等级；
3. 不承诺完全继承；
4. 让用户确认模板使用策略。

### 13.4 流程太长，AI 忘记上下文

解决：

1. `project_state.json`；
2. 每阶段固定产物；
3. 每阶段更新状态；
4. 每次运行前读取状态；
5. 不依赖对话记忆。

### 13.5 生成成本不可控

解决：

1. 先预览后全量；
2. 先样张后全量；
3. 图像资产缓存；
4. 主视觉复用；
5. 背景纹理复用；
6. 低价值元素用 SVG / 原生形状。

---

## 14. 评审结论

方案 C 是有价值的，但它的价值不在于“第一个想到分层生成 PPT”，而在于把几个本来分散的东西整合成一个可执行系统：

1. Conversation-first 的确认机制；
2. Image-first 的视觉质量；
3. Manifest-driven 的可控坐标；
4. Hybrid editable 的可编辑边界；
5. Template-aware 的实际使用能力；
6. QA-first 的稳定性；
7. Retouch-routed 的低成本返修。

最重要的判断是：

```text
方案 C 不应该承诺“生成完全可编辑 PPT”。
它应该承诺“生成高视觉质量、关键内容可编辑、可定位返修、可继承模板约束的 PPT”。
```

这才是合理、可信、也更容易产品化的定位。
