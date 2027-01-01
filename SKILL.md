---
name: gaokao-bank
display_name: 高考真题年度建库
display_name_en: Gaokao Exam Question Bank Builder
description: "把一个年份、一个学科的高考真题从学科网批量下载、清洗成结构化题库，补齐知识点与难度、上传插图与试卷文件，并在 WorkBuddy 资料库建成可筛选的题库数据表。学科通过配置文件切换，不绑定具体科目。使用题库生成讲评PPT时遵循内置的5号字体×三种保留版式风格规范；生成讲评 Word/讲义时遵循内置黑白极简样式规范。触发词：整理高考卷、建高考题库、学科网下载高考卷、年度题库、gaokao bank。"
description_zh: "批量文档建库工具：把某一年的某学科试卷从学科网批量下载，按 Word 原格式清洗成结构化题库——还原真上下标、按序抽图并压缩、以【答案】为锚点切题、按省份结构核对题型与分值、关键词预标注知识点与难度，再把插图、原卷附件与说明文档上传到 WorkBuddy 资料库，建成跨年份同构、可筛选的数据表，并附全量质检。学科通过配置文件切换、不绑定科目，同样适用于把成批 Word 文档整理成结构化表格的场景。使用题库生成讲评PPT时遵循内置的统一视觉风格规范；生成讲评 Word/讲义时遵循内置黑白极简样式规范。触发词：整理高考卷、建高考题库、学科网下载高考卷、年度题库、批量文档建库、gaokao bank。"
description_en: "Batch document-to-database tool: download one year's exam papers for a subject from Zxxk, normalize Word sub/superscripts, split questions by answer anchors, extract and compress figures in order, verify per-province structure and scores, pre-label knowledge points and difficulty, then upload images, paper attachments and a generated README to the WorkBuddy library and build a cross-year, filterable database with full QA checks. Subjects are switched by a config file rather than hardcoded; equally usable for turning batches of Word documents into structured tables. When generating an exam-review slide deck from the bank, follow the bundled fixed visual style spec; when generating an exam-review Word handout, follow the bundled black-and-white minimal style spec."
examples_zh:
  - "整理 2026 年高考生物全国卷真题，建成年度题库"
  - "把这批生物试卷清洗成可筛选的题库数据表，并生成讲评 PPT"
  - "用题库生成一份黑白极简的 Word 讲评讲义，答案和解析集中文末"
examples_en:
  - "Build a 2026 annual biology question bank from the National College Entrance Examination papers"
  - "Clean this batch of biology exam papers into a filterable question-bank table and generate an exam-review slide deck"
  - "Generate a black-and-white minimal Word exam-review handout from the question bank, with answers and explanations collected at the end"
version: 1.4.0
author: 墨梓
agent_created: true
---

# gaokao-bank｜高考真题年度建库

## 用途

把「下载 → 清洗 → 结构化 → 标知识点 → 上传 → 入库」固化成可复跑的六个阶段，**按年份沉淀成一张可筛选的题库数据表**，并与已有年份的库保持同构（同字段名、同编码口径），从而支持跨年份混合筛选与组卷。

分工：本 skill 只负责「把散卷变成年度题库并入库」；之后的「拿题库拼卷出卷」属于另一个环节（与下文组卷网平台无关），不在本 skill 范围内。本 skill 产出的库可直接作为拼卷的数据源。

学科不写死在代码里：每个学科一份 `subjects/<科目>.json`，提供模块、专题、关键词、题型、各省结构与分值。换学科只换配置。

## 何时使用

- 按年份整理某学科的高考真题，并沉淀成长期可用的题库
- 已有若干年份的题库，要按同样口径补齐新一年
- 需要把高考卷的插图、原卷/解析 docx 一并归档，能追溯到原始文件
- 需要跨年份按专题、难度、题型筛选题目
- 使用题库生成讲评 Word 讲义、复习讲义并套用统一黑白样式

不适用：从零命题、改写题干、按题库拼卷出卷（不属于本 skill 职责）、题干为扫描图片的卷（本链路假设是文本型 docx）。

## 生成讲评 PPT 时的强制风格

当使用本 skill 从题库取题、制作试卷讲评/复习讲评 PPT 或在线 Slides 时，**生成任何页面前必须先完整读取 `references/ppt-style.md`**，逐页按该规范执行；不套用工具默认模板。该文件只规定讲评 PPT 的视觉与版式，不改变上面的建库职责边界。

硬约束（细则、色值、坐标与版式排法全在 `references/ppt-style.md`）：

- **字体固定 5 号方案**：标题微软雅黑 Bold 28；正文华文中宋 22–24（不小于 22）；批注/答案/关键结论华文楷体 24；英文数字 Arial 22；字形保持原生比例，不压扁、不拉长。
- **只保留三种版式**：01 单栏精讲（题干→答案→解析一条线）、02 双栏对析（左原题、右评分点）、08 选择/填空页（原随堂检测页改造：多留白、不设专门作答区，题干与答案/解析直接排在版面里）。选项拆解、图文并置、表格辨析、流程拆解、板书框架不再作为固定版式；图表、表格、流程元素可嵌入上述三种版式。
- **基础配色**：暖纸底 `#F7F5F0`、墨蓝 `#2B4A5C`、朱砂 `#A6472E`、主文字 `#202428`、辅助文字 `#787268`、分隔线 `#D8D0C3`、面板 `#FFFEFB`；圆角约 10–12 px。
- **图片与图表**：图片优先原题原图，按原比例完整显示，不重绘、不裁掉关键信息；多用图表、表格、流程元素，读图步骤写在图旁。
- **内容**：题干、选项、小问完整保留；答案与解析用强调色直接标在对应位置，不做“第二页统一给答案”的重复页。

## 生成讲评 Word / 讲义时的强制风格

当使用本 skill 从题库取题、制作试卷讲评/复习讲义、错题解析等 Word 文档时，**生成内容前必须先完整读取 `references/word-style.md`**，并以 `assets/word-style-example.docx` 作为版式样张与可复制底稿；不套用 Word 默认模板。该文件只规定讲评 Word 的视觉与排版，不改变上面的建库职责边界。

硬约束（字体、字号、间距与具体排法全在 `references/word-style.md`）：

- **极简黑白**：只用黑色 `#000000` 和白色 `#FFFFFF`，不铺彩色底、不加灰底块或装饰色。
- **字体固定搭配**：中文标题用黑体、正文/题干/答案用宋体，英文与数字统一 Times New Roman；字形保持原生比例。
- **答案与解析默认集中文末**：前面只放题目，`【答案】`、`【解析】` 用普通文字段落统一收集到文末「参考答案与解析」，另起一页（用户明确要求随题紧跟时例外）；不得做成单格表格、带框卡片或带上下横线的块，题目与答案之间不加横线，题间最多空一行。
- **正式表格用三线表**：顶线/底线 1.5 pt、表头下细线 0.75 pt、无竖线；双栏对析版式用一条 0.5 pt 细竖线分隔，无外框横线。
- **图片**：优先原题原图，按原比例完整插入，不裁切关键信息。

## 依赖与边界

- **外部技能依赖：无。** 本 skill 不调用任何其他 skill，全部逻辑在包内 `scripts/` 与 `subjects/` 中。
- **运行时依赖**：Python 3 + Pillow（`pip install pillow`），用于图片压缩、尺寸校正与图标生成。
- **资料库接口**：建库、写记录、传图、传文件、建在线文档这五件事，通道已内置在包内——`scripts/kshttp.py` 负责选路（客户端 IPC / 沙箱网关），`scripts/ksapi.py` 是内置的宿主通道客户端。**不依赖任何外部技能目录**，也不额外启动子进程，接口路径、信封与超时与平台一致，速度不变。要求：在 WorkBuddy 客户端内、已登录时运行。S6 第 0 步 `ping` 可先自检。
- **需要浏览器的一步**：S1 从学科网下载试卷，由 Agent 通过浏览器操作完成，不经脚本。学科网取不到件时，可改走组卷网备选通道（同样由浏览器逐卷下载），见 `references/zujuan-fallback.md`。

## 数据源优先级

**学科网是首选**，所有卷种默认走学科网解析版。组卷网只在三种情况下启用：学科网该卷只有原卷无解析、
解析版下载件缺答缺析、用户明确要求比对两站版本。

切源的最小单位是**单卷**而不是整年——同年里能拿到学科网版本的卷继续保持学科网来源，只为缺的那几卷
走备选。整年切源会同时引入三个短板（图片仅 190px、非选题丢 `①②`、无分值），没有必要。

两站都不提供分值，分值仍由配置的 `structure` + `score` 给出。

## 六阶段总览

| 阶段 | 执行者 | 输入 | 输出 | 关键校验 |
| --- | --- | --- | --- | --- |
| S1 下载 | **Agent**（浏览器） | 学科网检索结果（不通时：组卷网） | `Downloads/*.zip` | 每套 zip 内应有 2 个 docx |
| S2 解压 | `gb.py extract` | zip 目录 | `试卷/<年份>年高考<卷种><科目>真题（解析版）.docx` | 卷种数与当年实际清单一致 |
| S3 转换 | `gb.py convert` + `fiximg` | docx | `md/<卷种>.md` + `images/<卷种>/*` | 无 wmf 占位、字符数合理 |
| S4 结构化 | `gb.py parse` + `enrich` | md | `q_<年份>.json` | 题号连续、缺答缺析为 0、分值验算 |
| S5 标知识点 | `gb.py kp` + **人工审校** | 题目 JSON | 同 JSON 补齐模块/专题/知识点 | 三段齐全、专题在固定清单内 |
| S6 入库 | `gb_space.py` | 题目 JSON + 图片 | 资料库数据表 + docx + 说明文档 | `gb.py check` 全绿 |

> S1 必须由 Agent 用浏览器完成，脚本不内置浏览器驱动。操作细节见 `references/zxxk-download.md`。

## 准备工作区

```bash
PY="<python 解释器绝对路径>"
GB="<skill 目录>/scripts/gb.py"
GBS="<skill 目录>/scripts/gb_space.py"
CFG="<skill 目录>/subjects/biology.json"      # 换学科就换这一行
W="<工作区绝对路径>"
Y=2024                                        # 目标年份
```

## S1 下载

按 `references/zxxk-download.md` 执行。三处要点：

- 优先「精品解析」或「解析版」；一个 zip 内通常已含原卷版 + 解析版，**不要重复下载**
- 用 DOM 定位点击，不要坐标点击；每次 `tab_goto` 后必须重新抓 DOM，旧 node_id 会失效
- 下载后 `unzip -l` 抽查，确认每套是 2 个 docx

**主路径不通时**（该卷只有原卷无解析 / 缺答缺析 / 用户要求比对）才转组卷网，一次只切一卷：

```bash
# 组卷网无批量导出，由用户逐卷点「试卷下载」；下完统一整理成 convert 要的目录
"$PY" "$GB" zj-collect --src "$HOME/Downloads" --out "$W/zj试卷" --year $Y --subject "$CFG"
```

`zj-collect` 按卷种建目录、改标准名，末尾打印缺卷清单。后续 `convert` 与主路径相同，但 `parse`
必须加 `--src zujuan`。版式差异、图片回挂、三个短板与红线见 `references/zujuan-fallback.md`。

## S2 解压

```bash
"$PY" "$GB" extract --src "$HOME/Downloads" --out "$W/试卷" --year $Y --subject "$CFG"
```

学科网 zip 内文件名多为 GBK 被当 cp437 解出的乱码，脚本自动还原。卷种识别正则默认 `{year}年高考(.+?){short}真题`，实际命名不符时用 `--pattern` 覆盖。

## S3 转换

```bash
"$PY" "$GB" convert --src "$W/试卷" --md "$W/md" --images "$W/images" --year $Y --subject "$CFG"
"$PY" "$GB" fiximg  --images "$W/images" --max-w 1200 --max-h 1400
```

- 上下标读 Word 的 `vertAlign` 转 Unicode，不靠正则猜
- `.wmf/.emf` 空白微图在转换阶段即过滤
- 图片等比压到 ≤1200×1400

## S4 结构化

```bash
"$PY" "$GB" parse  --md "$W/md" --out "$W/q_$Y.json" --year $Y --subject "$CFG"
"$PY" "$GB" enrich --q "$W/q_$Y.json" --year $Y --subject "$CFG"
"$PY" "$GB" fixup  --q "$W/q_$Y.json" --year $Y --subject "$CFG"
```

`parse` 的输出表逐卷核对：题数、单选/多选/非选分布、缺答缺析、选择题总分。**选择题总分必须与该省真题已知结构一致**，对不上先查 `structure` / `score` 配置，不要往下走。

走组卷网备选时，`parse` 加 `--src zujuan`——导出件无 `【解析】` 行，锚点法会只切出 1 题，脚本改为按题号顺序切块。解析拆成 `【分析】` + `【详解】`，两者合并后写入 `解析`。

**备选路径的执行顺序是 `parse → fixup → img-align → enrich`，不要照上面的顺序跑**：导出件的小问序号是半角 `(1)`，而难度按全角 `（1）` 统计小问数，先 `fixup` 才能算准。组卷网的图是 190px 级压缩图，`enrich` 之前要把学科网高清图按题号挂回：

```bash
"$PY" "$GB" fixup --q "$W/q_$Y.json" --year $Y --subject "$CFG"
"$PY" "$GB" img-align --q "$W/q_$Y.json" --base "$W/q_主路径基线.json" \
  --images "$W/zjimages" --base-images "$W/images" --copy
"$PY" "$GB" enrich --q "$W/q_$Y.json" --year $Y --subject "$CFG"
```

`enrich` 会把图片清单扫全四段（题干/选项/答案/解析）并算难度。只扫前三段会漏掉只出现在解析里的图，这是最易复发的缺陷。

`enrich` 遇到组卷网的 `平台难度` 时，只用来定 `平台档位`、记 `档位偏差`，**不覆盖 `难度值`**：平台的 0.4 / 0.65 / 0.85 是档位代表值（2022 全国甲 12 题全 0.65），当连续值会让整卷并列。

`fixup` 处理纯文本类缺陷：裸写化学式转下标（`CO2`→`CO₂`）、半角空括号转全角、选项字母后补全角句点。规则由配置的 `fixup.subscripts` 提供，只做整词替换，`pH` / `ATP` / `DNA` 这类缩写不会被误改。

**组卷网收尾核对**：

- `img-align` 的 `--base` 用同学年主路径基线 `q_主路径基线.json`。它遇到「基线无此题 / 图数不一致 / 缺图文件」时只打印问题、退出码仍为 0，必须看输出并处理；整年没有学科网来源时跳过回挂，并在说明文档注明图片为压缩图。
- `gb_space.py report` 的「来源」行会按题目是否带平台字段（`平台难度`/`平台知识点`/`平台档位`）自动写：全是学科网题写学科网，全是组卷网题写「组卷网（备选通道）」，混源写「学科网 + 组卷网（备选通道）」，无需手工改。

## S5 标知识点（必须人工）

```bash
"$PY" "$GB" kp --q "$W/q_$Y.json" --out "$W/kp_draft.json" --year $Y --subject "$CFG"
```

预标注是草稿。按 `references/kp-review.md` 分批审校：每批 2～3 个卷种，写成 `kp_p1.py`、`kp_p2.py`…，再合并回 `q_$Y.json`。

优先处理脚本单独列出的两类：「无命中」与「前二接近」。

## S6 入库

```bash
# 0. 自检（只读，确认客户端通道与登录态；不通就先解决环境，别往下走）
"$PY" "$GBS" ping

# 1. 传插图（断点续传，可反复跑）
"$PY" "$GBS" img-upload --q "$W/q_$Y.json" --images "$W/images" --urls "$W/image_urls.json" --year $Y

# 2. 建库（先在资料库建好年份文件夹，命名见 references/library-layout.md，拿到文件夹 id）
"$PY" "$GBS" db-create --q "$W/q_$Y.json" --year $Y --subject "$CFG" \
  --space "<空间id>" --parent "<年份文件夹id>" --title "$Y 年<科目>高考题库"

# 3. 写记录（用上一步打印的 database_id；默认每批 100 条，超限自动折半重试）
"$PY" "$GBS" db-import --q "$W/q_$Y.json" --urls "$W/image_urls.json" \
  --db "<database_id>" --year $Y

# 4. 上传原卷版/解析版 docx
"$PY" "$GBS" doc-upload --dir "$W/试卷" --space "<空间id>" --parent "<年份文件夹id>"

# 5. 生成说明文档，并建成在线文档
"$PY" "$GBS" report --q "$W/q_$Y.json" --out "$W/说明.md" --year $Y --subject "$CFG"
"$PY" "$GBS" doc-create --md "$W/说明.md" --title "00_$Y 题库说明" \
  --space "<空间id>" --parent "<年份文件夹id>"

# 6. 全量质检（知识点评完后再跑，未填会报错；入库前形态不加 --rendered）
"$PY" "$GB" check --q "$W/q_$Y.json"
```

**目录与排序按 `references/library-layout.md` 执行**，要点：

- 年份文件夹命名 `<年份>高中<科目>高考题库`（如 `2026高中生物高考题库`），不带套数等会过期的后缀；S6 的库表 / 说明 / 试卷都挂在它下面。
- 年份文件夹内固定顺序：**00 索引/说明 → 题库数据表 → 各套卷（原卷版在前、解析版在后，按卷别成对）**。
- 资料库 `move-node` 是**插到最前（prepend）**：要得到目标顺序，按**倒序**逐个移动；移完用 `list-nodes` 核对节点 id 顺序。
- 补卷后的过程文档收进 `存档过程记录（01-04）`，被替代的旧文件移入 `旧版存档/`，不删除；索引补卷后只在顶部加带日期的补充说明，不改写旧表；题库根文件夹第一个放 `00_<科目>高考题库·总览`。
- 补卷 / 换解析走 `references/library-layout.md` §九五步闭环（归档 → 增量入库 → 索引顶部补充 → 过程记录编号顺延 → 改总览）；`report` 只读 q json 表达不了「仅原卷 / 回忆版 / 未收录」，缺口状态按 §十 的五个固定词写进索引、总览、卷型核对三处。

接口通道已在包内，无需指定或查找平台脚本目录；报错 `E_NOT_WORKBUDDY` 只说明没在客户端内或未登录。

`check` 默认按「入库前」形态校验：正文还是 `{{IMG:xxx}}`，只核对引用与清单是否一致；**未从资料库导回复查时不要加 `--rendered`**。若数据已经做过 `【图N】` 替换（例如从库里导回复查），加 `--rendered`，此时还会校验图号连续、最大图号等于清单张数。

`check` 的自动校验只覆盖：题目ID去重、裸写化学式/半角空括号、缺答缺析、知识点非空、题号连续、图片引用与清单。它不校验选项数、选择题总分、题型/专题枚举和字段类型；这些按「人工检查点」逐卷核对，不能只看 `check` 全绿就入库。

## 人工检查点

这四处不能交给脚本判断：

1. **S2 后**：卷种清单是否与当年实际一致。每年都有省份新增/退出单独命题，别套用上一年的清单。
2. **S4 后**：逐卷看输出表的「题数 / 结构 / 总分」。结构错会导致题型与分值全错。走组卷网备选时再加两条：非选择题答案是否丢了 `①②` 小问标记、`档位偏差` 列出的题是否真该改档。
3. **S5 全程**：知识点必须逐题过。关键词只能缩小范围，不能定结论。
4. **S6 前**：`gb.py check` 必须全绿再入库，否则脏数据随库扩散。

## 字段口径（与历史库一致，不要改）

22 字段：题目ID、年份、卷型、试卷、题型、分值、题号、题干、选项、答案、解析、模块、专题、知识点、含表格、含插图、插图文件、插图URL、来源文件、难度值、档位、判据。

- **题目ID**：`<年份>-<卷种>-<两位题号>`，如 `2024-北京-01`
- **分值**：选择题按原卷每题分值；非选择题统一 0；整题给分的（如上海综合题）在配置里显式给区间
- **图片**：正文占位统一 `【图N】`，N 按题目内出现顺序；`插图文件` / `插图URL` 同序逗号分隔
- **难度值**：`0.95 − 0.0533 × (难度分 − 5)`；难度分 = 题型基线 + 分值修正 + 小问数修正
- **备选路径附加字段**：走组卷网时 JSON 会多出 `平台难度`、`平台知识点`、`平台档位`、`档位偏差`，只作复核辅助列，入库时忽略，**不改变上面 22 字段的口径**

## 换学科

1. 复制 `subjects/_template.json` 为 `subjects/<科目>.json`
2. 填 `subject / short / modules / topics / kp_rules / papers / structure / score / types`
3. 用 1～2 个省跑 `parse` 验证切题与分值
4. 再补全其余省份

`references/score-and-structure.md` 里生物科的完整结构表只作「一张表该长什么样」的参照，**数值不可照搬**。

## 参考文档

- `references/zxxk-download.md` — 学科网下载链路、DOM 定位、三个必踩的坑
- `references/zujuan-fallback.md` — 组卷网备选通道：何时切、逐卷下载选项、`--src zujuan` 的切题差异、图片回挂、难度档位与三个短板
- `references/score-and-structure.md` — 各省结构与分值速查、缺分值时的补全顺序
- `references/pitfalls.md` — 13 个已知坑位与对策，按阶段排列
- `references/kp-review.md` — 知识点体系建立与逐题审校方法
- `references/library-layout.md` — 资料库目录规范：顶层/年份文件夹结构与命名、文件夹内顺序、`move-node` 倒序坑、索引与总览维护、过程记录与旧版归档、跨年核对清单
- `references/ppt-style.md` — 生成讲评 PPT 的固定风格：5 号字体、三种保留版式（单栏精讲/双栏对析/选择填空页）、暖纸墨蓝朱砂配色、原图与图表规则
- `references/word-style.md` — 生成讲评 Word / 讲义的黑白极简样式：A4 页面、黑体/宋体/Times New Roman、字号行距、三线表、答案解析集中文末与交稿核对
- `assets/word-style-example.docx` — Word 样式样张与可复制底稿（含全部段落样式、三线表、文末答案区和页码）
