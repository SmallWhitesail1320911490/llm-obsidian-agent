# LLM Obsidian Agent

本地 LLM 问答工作台：后端调用火山方舟 Ark，SQLite 保存聊天历史，每次回答后自动把知识沉淀进 Obsidian 主题文章。

## 功能

- 本地 FastAPI 后端 + React/Vite 前端。
- Ark 使用 Coding Plan 专属 OpenAI 兼容地址：`https://ark.cn-beijing.volces.com/api/coding/v3`。
- 默认模型为 `ark-code-latest`，用于抵扣 Coding Plan 套餐额度。
- Ark 调用通过 OpenAI SDK 的 `chat.completions.create` 实现，聊天页使用流式输出提升体感速度。
- SQLite 保存会话、消息、整理任务和主题文章映射。
- Obsidian 通过本地文件写入，默认目录为 `D:\Documents\Obsidian Vault\LLM学习体系`。

## 配置

1. 复制 `.env.example` 为 `backend/.env`。
2. 将 `ARK_API_KEY` 改成你自己的火山方舟密钥。
3. 确认 `ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/coding/v3`，不要使用通用 `api/v3`。
4. 确认 `ARK_MODEL=ark-code-latest`。
5. 确认 `OBSIDIAN_VAULT_PATH=D:\Documents\Obsidian Vault` 存在。
6. 可用 `CHAT_HISTORY_LIMIT=12` 控制每轮最多携带多少条最近消息；值越小越快，但长对话记忆越短。

## 速度优化

- 前端优先调用 `/api/chat/stream`，模型一开始吐 token 就显示，不再等完整回答结束。
- 后端默认只把最近 `CHAT_HISTORY_LIMIT` 条消息发给 Ark，避免长会话越聊越慢。
- 自动沉淀仍在回答后后台执行，不阻塞聊天首屏输出。

## 启动

后端：

```powershell
.\scripts\start-backend.ps1
```

前端：

```powershell
.\scripts\start-frontend.ps1
```

默认访问：

- 前端：http://127.0.0.1:5173
- 后端：http://127.0.0.1:8000

如果 `5173` 被占用，可以手动在 `frontend` 目录运行：

```powershell
npm run dev -- --port 5174 --host 127.0.0.1
```

## 测试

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

## 常见问题

- `401 Unauthorized`：通常是 `backend/.env` 里仍是占位 key，或 API key 无效。
- `429 SetLimitExceeded`：通常说明使用了通用 `api/v3` 或模型侧限额被暂停。Coding Plan 必须使用 `https://ark.cn-beijing.volces.com/api/coding/v3`。
- `404`：Coding Plan 专属地址不支持本项目之前试过的 `responses.create` 路径；当前实现使用 `chat.completions.create`。

## 许可证

MIT
