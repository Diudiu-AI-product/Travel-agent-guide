# Travel Agent Guide Console

企业差旅 AI 工作台前端，用于演示知识库入库、RAG 问答、引用溯源、差旅政策校验和后端健康状态。

## Run

```powershell
npm install
npm run dev
```

默认连接后端：

```text
http://127.0.0.1:8001
```

如需修改，复制 `.env.example` 为 `.env` 并设置：

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```
