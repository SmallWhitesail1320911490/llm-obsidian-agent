<h1 align="center">LLM Obsidian Agent</h1>

<p align="center">
  <strong>别再让好答案死在聊天记录里。</strong>
</p>

<p align="center">
  一个本地 LLM 学习工作台：你负责提问，模型负责回答，整理 Agent 负责把真正有价值的内容长成 Obsidian 知识体系。
</p>

<p align="center">
  <a href="#为什么需要它">为什么需要它</a>
  ·
  <a href="#它怎么解决">它怎么解决</a>
  ·
  <a href="#功能">功能</a>
  ·
  <a href="#快速开始">快速开始</a>
  ·
  <a href="#roadmap">Roadmap</a>
</p>

<p align="center">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Local%20Backend-009688?style=for-the-badge">
  <img alt="React" src="https://img.shields.io/badge/React%20%2B%20Vite-Chat%20UI-20232a?style=for-the-badge">
  <img alt="Obsidian" src="https://img.shields.io/badge/Obsidian-Knowledge%20Garden-6c4bd8?style=for-the-badge">
  <img alt="Volcengine Ark" src="https://img.shields.io/badge/Volcengine%20Ark-LLM-111827?style=for-the-badge">
  <img alt="MIT" src="https://img.shields.io/badge/License-MIT-f5a623?style=for-the-badge">
</p>

---

## 这是什么

**LLM Obsidian Agent = LLM 问答 + 自动筛选 + 知识沉淀 + Obsidian 学习地图。**

它不是又一个“套壳聊天框”。它更像一个会整理课后笔记的学习搭子：

1. 你像平时一样问问题。
2. 火山方舟 Ark 给出回答。
3. 本地 SQLite 保存完整聊天历史。
4. 后台整理 Agent 判断这轮问答值不值得沉淀。
5. 有价值的内容自动进入 Obsidian，合并到对应主题文章。
6. 边界模糊的内容进入审核区，由你决定要不要收进知识库。

最终目标很简单：**让每一次高质量提问，都变成以后能复习、能连接、能生长的知识资产。**

## 为什么需要它

LLM 很适合解释概念、拆问题、写示例，但传统问答有一个很反直觉的缺陷：

> 你越努力问，聊天记录越混乱；你学得越多，知识越碎。

| 传统 LLM 问答 | 真实后果 |
| --- | --- |
| 答案很精彩，但散落在几十个会话里 | 三天后想找，像在翻旧聊天记录考古 |
| 每次都要手动复制到笔记软件 | 复制两次还行，复制二十次就放弃 |
| “你好”“测试”“随便问问”也混在一起 | 知识库还没建起来，垃圾先堆起来 |
| 一个主题问了很多次，但没有被合并 | 你得到的是碎片，不是体系 |
| 大模型回答完就结束 | 没有复习入口，没有结构化沉淀 |

所以这个项目解决的不是“如何让 AI 再回答一次”。

它解决的是：**回答之后，知识去哪儿了？**

## 它怎么解决

<table>
  <tr>
    <td><strong>普通聊天</strong></td>
    <td><strong>LLM Obsidian Agent</strong></td>
  </tr>
  <tr>
    <td>问完结束</td>
    <td>问完后自动判断是否值得沉淀</td>
  </tr>
  <tr>
    <td>手动复制笔记</td>
    <td>自动写入 Obsidian Markdown</td>
  </tr>
  <tr>
    <td>所有内容混在聊天历史</td>
    <td>低价值跳过，模糊内容审核，高价值自动入库</td>
  </tr>
  <tr>
    <td>知识是线性的聊天流</td>
    <td>知识是主题文章 + 学习地图</td>
  </tr>
  <tr>
    <td>云端黑盒</td>
    <td>本地 SQLite + 本地 Obsidian Vault</td>
  </tr>
</table>

核心理念：

```text
Chat is cheap.
Structured learning is rare.
```

这个项目想做的是把便宜的聊天，炼成稀缺的结构化学习资产。

## 产品体验

打开应用后是一个三栏工作台：

| 区域 | 用途 |
| --- | --- |
| 左侧会话栏 | 新建会话、恢复历史、删除旧会话 |
| 中间主区域 | LLM 聊天，以及可切换的思维导图页 |
| 右侧状态栏 | Ark 配置、Obsidian 状态、沉淀审核、知识地图 |

它会尽量少打扰你：

- “你好”“测试一下”这种内容直接跳过。
- 明显有学习价值的回答自动沉淀。
- 模糊但可能有用的内容才进入审核。
- 已沉淀内容会写入 Obsidian 的专用目录，不污染你的原有笔记。

## 功能

### 已经能用

| 功能 | 说明 |
| --- | --- |
| 流式 LLM 问答 | 前端调用 `/api/chat/stream`，模型开始输出就立刻显示 |
| 火山方舟 Ark 接入 | 使用 OpenAI SDK，兼容 Ark OpenAI 协议 |
| Coding Plan 地址适配 | 默认 `https://ark.cn-beijing.volces.com/api/coding/v3` |
| 默认模型 | `ark-code-latest` |
| SQLite 聊天历史 | 保存会话、消息、整理任务、文章映射 |
| 选择性沉淀 | 自动判断高价值、低价值、候选内容 |
| Obsidian 自动写入 | 自动创建或更新主题文章 |
| 学习地图 | 从主题文章生成可视化知识地图入口 |
| 沉淀审核 | 候选内容可手动沉淀或跳过 |
| 会话删除 | 清理旧聊天历史，不影响已写入的 Obsidian 笔记 |
| 配置页 | 在界面里配置 Ark、模型、Vault、历史窗口 |

### 有点意思的地方

| 设计点 | 为什么重要 |
| --- | --- |
| 不是什么都存 | 知识库不是垃圾桶，低价值内容应该留在聊天历史里 |
| 不直接读你的整个 Vault | 第一版降低复杂度，也避免误改原有笔记 |
| 不把原始问答塞进 Markdown | Obsidian 里留下的是学习笔记，不是聊天转录 |
| 不让沉淀阻塞回答 | 聊天先返回，整理在后台做 |
| 不把 key 带到前端 | API key 只在本地后端使用 |

## 工作流

```mermaid
flowchart TD
    A["提一个问题"] --> B["Ark 流式回答"]
    B --> C["保存完整聊天到 SQLite"]
    B --> D["整理 Agent 读取本轮问答"]
    D --> E{"这值得沉淀吗？"}
    E -->|"没价值"| F["跳过：你好 / 测试 / 太短 / 无信息增量"]
    E -->|"有价值"| G["自动写入 Obsidian"]
    E -->|"有点模糊"| H["进入沉淀审核"]
    H -->|"确认"| G
    H -->|"跳过"| F
    G --> I["主题文章"]
    I --> J["学习地图"]
```

## 技术架构

```mermaid
flowchart LR
    UI["React + Vite UI"] --> API["FastAPI Backend"]
    API --> Ark["Volcengine Ark"]
    API --> DB["SQLite"]
    API --> Agent["Distillation Agent"]
    Agent --> Vault["Obsidian Vault"]
    Vault --> Map["学习地图"]
```

| 层 | 技术 |
| --- | --- |
| 前端 | React 19, Vite, TypeScript, lucide-react |
| 后端 | Python, FastAPI, OpenAI SDK |
| 模型 | 火山方舟 Ark，OpenAI 兼容接口 |
| 数据 | SQLite |
| 知识库 | Obsidian Markdown，本地文件系统 |
| 测试 | Pytest, Vitest, Testing Library |

## 快速开始

### 1. 准备配置

```powershell
Copy-Item .env.example backend/.env
```

编辑 `backend/.env`：

```env
ARK_API_KEY=replace-with-your-rotated-ark-key
ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/coding/v3
ARK_MODEL=ark-code-latest
OBSIDIAN_VAULT_PATH=D:\Documents\Obsidian Vault
OBSIDIAN_MANAGED_FOLDER=LLM学习体系
DATABASE_PATH=data/app.db
CHAT_HISTORY_LIMIT=12
```

重要：如果你使用火山方舟 Coding Plan，请使用专属地址：

```text
https://ark.cn-beijing.volces.com/api/coding/v3
```

不要误用通用地址 `https://ark.cn-beijing.volces.com/api/v3`。

### 2. 启动后端

```powershell
.\scripts\start-backend.ps1
```

后端默认运行在：

```text
http://127.0.0.1:8000
```

### 3. 启动前端

```powershell
.\scripts\start-frontend.ps1
```

前端默认运行在：

```text
http://127.0.0.1:5173
```

如果端口被占用：

```powershell
cd frontend
npm run dev -- --port 5174 --host 127.0.0.1
```

## 配置项

| 配置 | 说明 |
| --- | --- |
| `ARK_API_KEY` | 火山方舟 API key，不要提交到 Git |
| `ARK_BASE_URL` | Ark OpenAI 兼容接口地址 |
| `ARK_MODEL` | 默认 `ark-code-latest` |
| `OBSIDIAN_VAULT_PATH` | Obsidian Vault 本地路径 |
| `OBSIDIAN_MANAGED_FOLDER` | 应用托管的 Obsidian 子目录 |
| `DATABASE_PATH` | SQLite 数据库路径 |
| `CHAT_HISTORY_LIMIT` | 每轮携带的最近消息数量，越小越快 |

## 安全设计

本项目默认按“本地优先”设计：

- API key 存在 `backend/.env`，不会提交到仓库。
- `.env`、SQLite 数据库、日志、截图和构建产物都被 `.gitignore` 排除。
- API key 不返回给前端。
- API key 不写入 SQLite。
- API key 不写入 Obsidian Markdown。
- 聊天原文留在本地 SQLite。
- Obsidian 只写入应用托管目录，例如 `LLM学习体系/`。

如果你曾经把真实 API key 粘贴到聊天、Issue、截图或公开文档里，建议立即去控制台轮换。

## 开发与测试

后端：

```powershell
cd backend
py -m pytest
```

前端：

```powershell
cd frontend
npm test -- --run
npm run build
```

## 当前边界

第一版先把“问答到知识沉淀”的闭环做顺，所以暂时不做这些：

- 图片输入。
- PDF、Word、Excel 文件分析。
- 多用户和云同步。
- 读取你的整个 Obsidian Vault 做 RAG。
- 桌面端安装包。

这些都在未来可以扩展，但现在的核心是：

```text
问得好 -> 答得清楚 -> 自动筛选 -> 写进体系 -> 以后能复习
```

## Roadmap

| 方向 | 想做什么 |
| --- | --- |
| 输入体验 | Enter 发送，Shift + Enter 换行 |
| 文件理解 | 支持 PDF、Markdown、Word、Excel 等文件解析 |
| 图片理解 | 支持图片问答或 OCR 后分析 |
| 笔记增强 | 从 Obsidian 已有笔记中检索上下文 |
| 复习系统 | 根据沉淀内容生成复习队列和薄弱点 |
| 知识地图 | 更漂亮、更可交互的图谱布局 |
| 分发 | 一键安装、桌面端打包 |

## FAQ

### 为什么不是直接把所有聊天都写进 Obsidian？

因为知识库不是垃圾桶。

“你好”“测试一下”“再解释一遍”这些内容对聊天有意义，但对长期笔记没有意义。这个项目的重点不是保存更多，而是保存更值得复习的东西。

### 为什么第一版不读取已有 Obsidian 笔记？

为了让核心链路更稳定。回答链路先保持简单，沉淀链路只管理自己创建的文章，避免误读、误改或污染你的原有 Vault。

### `401 Unauthorized`

通常是 `backend/.env` 里仍是占位 key，或 API key 无效。

### `429 SetLimitExceeded`

通常是用了通用 `api/v3`，或模型侧限额被暂停。Coding Plan 必须使用：

```text
https://ark.cn-beijing.volces.com/api/coding/v3
```

### `404`

Coding Plan 专属地址不支持本项目之前试过的 `responses.create` 路径；当前实现使用 `chat.completions.create`。

## License

MIT
