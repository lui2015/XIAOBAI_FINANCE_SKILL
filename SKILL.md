---
name: xiaobai_finance_skill
description: 财经概念科普漫画生成器。当用户输入任意财经/股票/投资相关概念（如量比、MACD、市盈率、换手率、K线、北向资金等）并希望以"风趣幽默、简单易懂"的方式讲解时，触发本
  skill。输出单文件 HTML 长图漫画，使用小白（Q版猪八戒）+
  师傅（Q版唐僧）这对取经师徒角色对话推进讲解，5个章节、含数据表格/柱状图/决策流程图，专业感与趣味性兼具。固定视觉：蓝色科技风主色调 + 章节数字标号 +
  完整底部免责声明。固定角色形象：猪八戒（黑帽、粉脸、圆饼猪鼻、鼻涕泡）；唐僧（毗卢帽、戒疤、慈眉）。师傅头像必须用 <symbol
  id="tang-seng"> + <use> 引用模式保证全文 100%
  一致。触发关键词：用户说"用漫画讲XX"、"小白学财经"、"解释下XX概念"、"什么是XX"、"XX怎么算"等并涉及财经术语时启用。
description_zh: 小白学财经 · 漫画讲解
description_en: Xiaobai Finance Comic
agent_created: true
---

# xiaobai_finance_skill · 小白学财经漫画生成器

## When to use

**触发**：用户输入任意财经/股票/投资概念，并希望以漫画形式讲解。典型触发句：
- "用漫画讲讲量比 / MACD / 市盈率 / 换手率"
- "小白学财经：XX 是什么"
- "解释下 XX 概念，要风趣幽默"
- "什么是 XX？怎么用？"
- "画个漫画给小白讲讲 XX"
- 用户输入"量比""市盈率""换手率""MACD""KDJ""北向资金""融资融券""ETF""可转债""K线""均线""布林带""量价关系""龙头股""打板""龙虎榜"等任何财经/股票/投资术语时，**主动**用本 skill 生成讲解漫画（无需用户明说要漫画）。

**不触发**：
- 用户只想要一句话简短解释
- 用户明确说"不要漫画""文字回答即可"
- 个股深度分析（用 `stock-analysis` skill）
- 实时行情/财报/新闻查询（用 `westock-data` skill）

## 输入

- **必填**：一个或多个财经/投资概念（如"量比""MACD""市盈率"）
- **可选**：用户的关注重点（"想了解实战应用""想看计算公式""想看风险点"等）

## 输出

- 一个独立的 HTML 文件，命名规则：`<概念名>漫画.html`（如 `量比漫画.html`）
- 放在当前工作目录下
- 通过 `present_files` 工具向用户展示，并预览在浏览器面板
- **可选**：当用户明确要"发抖音/小红书/视频号"或提到"图集 / 卡片 / 长图"时，同时生成 5 张 1080×1440 竖版 PNG 卡片图（见 Step 6）

## Steps

### 1. 解析概念主题
- 确认要讲解的 1~3 个核心概念
- 提炼每个概念的：定义、公式、核心含义、实战用法、风险提示
- 构思 5 个章节的逻辑结构：
  1. **是什么**（通俗定义 + 类比）
  2. **怎么算**（公式 + 计算示例）
  3. **怎么读**（数值/信号含义 + 表格/柱状图）
  4. **怎么用**（实战决策 + 流程图）
  5. **风险点**（局限性 + 速记口诀）

### 2. 加载模板
- 读取 `templates/finance_comic_template.html`
- 该模板已包含：CSS 样式、章节结构、SVG symbol 定义、对话气泡组件、表格/柱状图/流程图组件、底部免责声明
- 模板中已用 `<symbol id="tang-seng">` 定义师傅头像、`<symbol id="zhu-bajie">` 定义小白头像（两张图均为 base64 内嵌 PNG，统一在顶部 `<defs>` 中声明），**所有出现位置必须用 `<use href="#tang-seng"/>` 或 `<use href="#zhu-bajie"/>` 引用**，绝不能手写 SVG/图片副本（这是确保头像一致性的核心约束）

### 3. 撰写对话内容
- **角色对白风格**：
  - 小白（猪八戒）：自称"俺老猪"、爱问问题、用"啥玩意儿""咋办"等口语
  - 师傅（唐僧）：自称"为师"、用"阿弥陀佛""善哉""徒儿"等佛系用语
- **每章至少 1 组对话**（小白提问 + 师傅解答）
- **关键术语**用 `<span class="highlight">` 高亮（黄色背景）
- 5 个章节共用同一组对话样式，按需复制

### 4. 填充可视化组件
按需复用以下组件（**不要自己重新发明样式**）：
- **数据表**：用 `<table class="data-table">`，带 4 列：区间/含义/情绪/操作
- **柱状图**：用 `<div class="bar-chart">` + `<div class="bar-row">`，4 行梯度
- **决策流程图**：用 `<div class="flow-diagram">` + `<div class="flow-step">`，①②③ 编号
- **小白笔记**：用 `<div class="tip-box">`，黄底虚线边框
- **风险提示**：用 `<div class="risk-box">`，红底左边框
- **速记口诀**：用 `<div class="summary-box">`，蓝渐变底白字

### 5. 写文件 + 展示
- 把最终 HTML 用 `Write` 工具写入当前工作目录，文件名 `<概念名>漫画.html`
- 调用 `present_files` 展示

### 6. 生成抖音/平台卡片图（可选，需要 Pillow）
**触发条件**：用户说"发抖音 / 小红书 / 视频号 / 公众号"、或"再输出一组图 / 卡片 / 长图 / 图集"。

**实现**：调用 `scripts/generate_cards.py`，并把对应概念的内容数据填进脚本顶部的 `CARDS` 列表（每张卡片 = `[title_lines, subtitle, content_fn]`）。

**规格**：
- 尺寸 1080×1440（3:4 竖版，兼容抖音图文、小红书图文、视频号）
- 背景：浅蓝白渐变
- 顶部蓝色渐变 header（h=360），含胶囊标签 + 大标题 + 副标题 + 页码
- 内容区：圆角白卡 + 柔和阴影 + 沿用 skill 蓝紫主色调（橙黄/红绿点缀）
- 角色头像：128px 圆图，第 1 张放师傅+小白介绍，其它张点缀
- 5 张图与漫画 5 章节一一对应（第 1 章=卡片 1，第 2 章=卡片 2 ...）
- 文件名规则：`<概念名>卡片<N>-<章节名>.png`
- 底部固定 footer："小白学财经 · <概念名>篇" + 页码 + 免责声明

**依赖**：
- Pillow 12+（macOS 需 `pip install Pillow` 到 venv）
- 字体 `/System/Library/Fonts/STHeiti Medium.ttc` (标题) + `/System/Library/Fonts/STHeiti Light.ttc` (正文) + `/System/Library/Fonts/Hiragino Sans GB.ttc` (备用)
- 头像：`assets/tangseng.png` + `assets/zhubajie.png`（已与漫画同步）

**运行**：
```bash
python3 scripts/generate_cards.py [输出目录]
# 例：python3 scripts/generate_cards.py ./cards
```

**输出示例**（针对"对冲基金"）：
```
对冲基金卡片1-是什么.png       （定义 + 类比）
对冲基金卡片2-对冲含义.png     （公式 + 例子）
对冲基金卡片3-VS公募.png       （对比表格）
对冲基金卡片4-常见策略.png     （4 个策略卡片 + 三巨头）
对冲基金卡片5-风险口诀.png     （风险列表 + 速记口诀）
```

**核心约定**：
- 改主题概念时，必须同时改 `CARDS` 的 5 行内容数据 + 底部 footer 品牌名
- 卡片主色调保持蓝紫系（#1e3a8a→#2563eb→#3b82f6），与漫画网页版保持系列感
- 标题正中央两行横排，副标题小一号，胶囊标签"All 同款"

## Pitfalls

1. **❌ 师傅和小白头像都不能复制**。必须分别用 `<use href="#tang-seng"/>` 和 `<use href="#zhu-bajie"/>` 引用。手写副本会导致头像上下不一致（用户已经反馈过这个问题）。如需更换形象，改 `<defs>` 里的 `<image href="data:...">` 即可，所有引用位自动同步。
2. **❌ 不要省略底部免责声明**。每篇漫画末尾必须有"投资有风险，决策需谨慎"。
3. **❌ 颜色不要用红色表示"涨"**。中国 A 股是"红涨绿跌"，本 skill 蓝紫主色调已避开此陷阱。
4. **✅ 善用 highlight 高亮**。每个关键术语都套 `<span class="highlight">` 提高可读性。
5. **✅ 角色气泡颜色**：小白用黄底（`<div class="bubble">` 在非 reverse 块中自动应用），师傅用蓝底（reverse 块中自动应用），不要改 CSS。
6. **✅ 章节标题格式**：`<div class="section-number">1</div>` + `<div class="section-title">章节名</div>`，用阿拉伯数字。
7. **✅ 字体大小自适应**：移动端 CSS 已写好 `<768px` 媒体查询，不用额外处理。
8. **✅ emoji 用法**：漫画中 emoji 可以大胆用（🐷🍚🔥📊），但 SVG 角色头像里不要塞 emoji。
9. **❌ 卡片图标题不要逐字迭代**。`CARDS` 中 `title_lines` 必须是 `list[str]`，main 循环用 `for i, (title_lines, sub_title, fn)` 解包（**不要**写成 `((title, sub), sub_title, fn)`，否则会被当成两元素元组逐字拆开）。
10. **❌ 卡片图胶囊标签不要用半透明白底白字**。对比度太低看不清。改用深蓝半透明底 `rgba(30,58,138,180)` + 全白字。

## Verification

完成生成后做以下自检：
- [ ] 文件名是 `<概念名>漫画.html` 吗？
- [ ] 顶部标题是"小白学财经"吗？副标题是否包含"第N期：<概念>"？
- [ ] 师傅和小白头像是否在所有出现位置（顶部介绍区 + 5 个章节共 6 处对话气泡）**像素级一致**？（grep `tang-seng` 和 `zhu-bajie` 应能在顶部 defs 中找到，且所有对话块分别用 `<use href="#tang-seng"/>` 和 `<use href="#zhu-bajie"/>`，不应残留手写 SVG 或 base64）
- [ ] 是否包含 5 个章节？每个章节是否都有对话 + 至少 1 个可视化组件？
- [ ] 底部免责声明是否存在？
- [ ] 是否调用了 `present_files` 把文件展示给用户？

## Reference Files

- **模板**：`templates/finance_comic_template.html` —— 完整的 HTML 骨架，直接复制后改内容
- **对话风格指南**：`references/dialogue_style.md` —— 小白/师傅的语料示例
- **概念清单**：`references/concept_examples.md` —— 常见财经概念的标准结构示范
- **卡片图生成脚本**：`scripts/generate_cards.py` —— 五张竖版 PNG 卡片图生成器（抖音/小红书友好）
- **头像资源**：`assets/tangseng.png` 与 `assets/zhubajie.png` —— 卡片图里使用的圆图头像
