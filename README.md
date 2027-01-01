# gaokao-bank · 高考真题年度建库

把「下载 → 清洗 → 结构化 → 标知识点 → 上传 → 入库」固化成可复跑的六个阶段，按年份沉淀成一张可筛选的题库数据表，并与已有年份的库保持同构（同字段名、同编码口径），支持跨年份混合筛选与组卷。

> 当前版本：**1.4.0**（版本号记在 `SKILL.md` 的 `version` 字段）

## 它能做什么

- **六阶段流水线**：S1 学科网下载（Agent 浏览器操作，支持组卷网单卷备选）→ S2 解压 → S3 转换清洗 → S4 结构化切题 → S5 知识点标注与人工审校 → S6 上传资料库并生成可筛选数据表
- **按配置切换学科**：学科不写死在代码里，每个学科一份 `subjects/<科目>.json`（内置生物配置与模板）；换学科只换配置
- **Word 原格式还原**：读取 Word 的上下标并转成 Unicode，按序抽图并压缩，以 `【答案】` 为锚点切题，按省份结构核对题型与分值
- **知识点与难度预标注**：按配置中的模块、专题、关键词、题型进行预标注，再进入人工审校
- **结构质检**：`gb.py check` 检查题号连续、缺答缺析、裸写化学式/半角空括号、知识点非空、图片引用与清单对应等结构项；选择题总分、选项数、题型/专题枚举由人工检查点核对
- **讲评输出规范**：内置讲评 PPT 的 5 号字体 × 三种保留版式规范，以及讲评 Word/讲义的黑白极简样式规范与样张
- **独立运行**：不依赖其他 skill，全部逻辑在包内 `scripts/` 与 `subjects/`

## 目录结构

```
gaokao-bank/
├── SKILL.md                 # 技能入口：用途、六阶段流程、字段口径与人工检查点
├── assets/                  # 图标与 Word 样式样张
├── references/              # 学科网下载、组卷网备选、版面与字段细则、PPT/Word 风格
├── scripts/                 # gb.py 主流程、gb_space.py 入库、ksapi/kshttp 资料库通道
└── subjects/                # biology.json（生物配置）与 _template.json
```

## 适配环境

适配所有支持 `SKILL.md` 技能、具备本地命令 / Python 与浏览器能力的 Agent 环境，不绑定特定平台；优先适配豆包办公（Doubao Work）与 WorkBuddy。

- **S1–S5**：浏览器下载、解压、转换、结构化、知识点预标注，任何具备相应能力的 Agent 环境均可运行（Python 3 + Pillow）。
- **S6 入库**：默认使用客户端资料库通道，需在已登录的豆包办公（Doubao Work）或 WorkBuddy 客户端内运行；其他 Agent 环境需将入库接口替换为目标平台的数据表 / 文件接口。
- **讲评样式规范**：PPT、Word 规范不依赖平台。
- **安装**：豆包办公、WorkBuddy 可按下面目录放置；其他 Agent 把 `gaokao-bank` 放入相应技能 / 工作区目录，或直接让其读取 `SKILL.md` 即可。

## 安装

所有支持 `SKILL.md` 技能的 Agent 环境都可以安装，不限于下面两个平台。把 `gaokao-bank` 文件夹放到对应平台的用户技能目录（或工作区目录）：

**豆包办公（Doubao Work）**

```
%LOCALAPPDATA%\DoubaoWork\User Data\Default\.doubaowork\agent_mode\workspace\.user_skills\gaokao-bank
```

**WorkBuddy**

```
%USERPROFILE%\.workbuddy\skills\gaokao-bank
```

**其他 Agent 环境**

放入对应 Agent 的技能目录或工作区目录，或直接让其读取 `SKILL.md`。

### 方式一：下载 zip（推荐）

```powershell
curl.exe -L -o gaokao-bank.zip https://codeload.github.com/jomer527/gaokao-bank/zip/refs/heads/main
Expand-Archive gaokao-bank.zip -DestinationPath .
```

把解压出的 `gaokao-bank-main` 文件夹改名为 `gaokao-bank`，放进任一 Agent 的技能 / 工作区目录即可。

### 方式二：git clone

```powershell
git clone https://github.com/jomer527/gaokao-bank.git
```

把克隆出的 `gaokao-bank` 文件夹放进任一 Agent 的技能 / 工作区目录。

## 使用

在对话里提到「整理高考卷 / 建高考题库 / 学科网下载高考卷 / 年度题库 / gaokao bank」等即会触发。完整流程与命令见 `SKILL.md`。

典型提问：

- 「整理 2026 年高考生物全国卷真题，建成年度题库」
- 「把这批生物试卷清洗成可筛选的题库数据表，并生成讲评 PPT」
- 「用题库生成一份黑白极简的 Word 讲评讲义，答案和解析集中文末」

## 依赖与边界

- Python 3 + Pillow（`pip install pillow`）
- S1 下载由 Agent 通过浏览器操作完成；S6 入库需在已登录的豆包办公（Doubao Work）或 WorkBuddy 客户端内运行
- 不适用于从零命题、改写题干、按题库拼卷出卷，以及题干为扫描图片的试卷
- 仓库不包含学生答卷或个人信息

## 许可

[MIT](LICENSE)
