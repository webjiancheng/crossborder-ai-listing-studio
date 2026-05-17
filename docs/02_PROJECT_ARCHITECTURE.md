    # 02 项目架构

    ## 技术栈

```text
Backend: Python FastAPI
Database: SQLite + SQLAlchemy
Frontend: React + TypeScript
Desktop: Electron
Image: Pillow
Excel: openpyxl
AI: Provider Adapter
```

## 目录结构

```text
backend/app/
  api/
  models/
  schemas/
  services/
  providers/
  prompts/
  tasks/
  db/
frontend/src/
  pages/
  components/
  api/
  stores/
docs/
prompts/
templates/
storage/
  raw/
  images/
  exports/
```

## 必须预留的 Adapter

```text
PlatformAdapter
ModelProviderAdapter
ImageProviderAdapter
ExportTemplateAdapter
PromptTemplateAdapter
MembershipPolicyAdapter
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/02_PROJECT_ARCHITECTURE.md。

创建项目骨架：
- FastAPI 后端目录
- React + TypeScript 前端目录
- docs、prompts、templates、storage
- providers、services、models、schemas、api、tasks
- AGENTS.md

只做骨架和占位代码，不实现复杂业务。
    ```
