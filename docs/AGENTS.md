# AGENTS.md

## 项目规则

这是一个本地化跨境商品 AI 上架系统。

核心流程：

```text
采集商品
→ ProductDNA
→ 类目匹配
→ 精细化优化或轻量裂变
→ 四宫格低成本生图
→ 导出平台模板
```

## 开发约束

1. 每次只执行用户指定的 docs 文件。
2. 不要一次性开发完整系统。
3. 不要删除已有代码。
4. 不要写死平台、模型、提示词、会员规则。
5. 所有真实 AI 调用先用 MockProvider。
6. 所有外部 API Key 通过配置读取。
7. 核心功能必须有最小测试。
8. 完成后输出：修改文件、新增文件、运行命令、测试命令、TODO。

## 技术栈

```text
Backend: FastAPI
Database: SQLite + SQLAlchemy
Frontend: React + TypeScript
Desktop: Electron
Image: Pillow
Excel: openpyxl
```
