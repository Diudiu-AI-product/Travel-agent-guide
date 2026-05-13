# Diudiu Enterprise Travel Assistant Frontend

前端工作区用于展示 `Diudiu Enterprise Travel Assistant` 的产品化交互界面。

当前前端主要用于演示：

- 企业差旅 `Policy Q&A`
- 带依据返回的问答结果
- 票据图片上传与解析
- 面向差旅场景的合规辅助体验

## 启动方式

```powershell
npm install
npm run dev
```

默认连接的后端地址：

```text
http://127.0.0.1:8001
```

如需修改后端地址，可复制 `.env.example` 并配置：

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```
