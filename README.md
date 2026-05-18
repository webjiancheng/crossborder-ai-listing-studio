# Crossborder AI Listing Studio

一个面向跨境电商上架流程的 AI 辅助项目。当前仓库包含：

- `FastAPI + SQLAlchemy + SQLite` 后端
- `React + TypeScript + Vite` 前端
- Prompt 模板、导出字段配置、会员与额度控制、图片四宫格、轻量裂变、导出校验与验收测试

当前状态：

- 后端 API、数据模型、Mock AI 流程、阶段二优化功能已完成
- 前端是可操作的 mock workflow，已经串起主要页面流程
- 已有完整测试和一键验收脚本

## 1. 项目目标

这个项目解决的是一条跨境商品上架链路：

1. 采集原始商品
2. 识别商品信息 ProductDNA
3. 匹配平台类目
4. 生成精细化上架结果
5. 生成轻量裂变商品
6. 生成四宫格图片并切图
7. 做导出前校验与预览
8. 导出平台可用 Excel

当前仓库优先完成了“可运行、可测试、可继续接真实 AI/API”的基础闭环。

## 2. 目录结构

```text
backend/                 FastAPI 后端
  app/
    api/                 路由
    core/                统一错误响应
    db/                  数据库会话与基类
    models/              SQLAlchemy 模型
    prompts/             Prompt 渲染
    providers/           模型提供商与路由
    schemas/             Pydantic schema
    services/            业务服务
  tests/                 后端测试与验收 fixture

frontend/                React + TypeScript 前端
  src/
    lib/                 前端类型与 API client 占位
    stores/              mock 数据

prompts/                 默认标题/图片 Prompt 文件
storage/                 SQLite、导出文件、图片输出目录
templates/               模板相关目录
docs/                    需求与开发文档
run_quality_checks.ps1   一键质量检查脚本
```

## 3. 已实现能力

后端：

- 原始商品、分析结果、类目匹配、上架商品、SKU、图片、四宫格、裂变候选、Prompt、模型提供商、会员、用量、导出任务、任务队列、缓存
- 统一错误响应 `{"error": {...}}`
- ProductDNA 识别、字段证据、冲突检测、人工确认
- 类目匹配 Top N 候选、手工确认、类目搜索
- 精细化优化预览与生成
- 轻量裂变候选、选择、生成
- 四宫格策略、切图、用途分配
- 模型路由、fallback、省钱模式、provider test
- 动态导出字段配置、导出预览、导出校验、字段级错误定位
- 会员功能权限与额度控制，支持 `use_own_api_key`

前端：

- 工作台、原始商品列表、商品详情、精细化、轻量裂变、四宫格、导出中心、字段配置、类目库、包装清单、模型设置、Prompt 设置、会员页面
- 已串起 mock workflow：
  - `Raw Inbox -> Product Detail -> Fine Operation -> Light Mutation -> Four Grid -> Export Center`
- 当前仍是 mock 数据驱动，尚未全面接真实 API

## 4. 环境要求

- Python 3.12+（本地已用 Python 3.13 验证）
- Node.js 18+（建议 20+）
- Windows PowerShell、macOS zsh 均可

## 5. 本地安装

### 5.1 后端环境与依赖

Windows PowerShell：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

macOS / Linux：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 5.2 前端依赖

```bash
cd frontend
npm install
```

## 6. 本地启动

快速启动命令（当前仓库绝对路径）：

后端：

```bash
cd crossborder-ai-listing-studio/backend
source .venv/bin/activate
python -m uvicorn app.main:app --reload
```

前端：

```bash
cd crossborder-ai-listing-studio/frontend
npm run dev
```

说明：

- 需要分别开两个终端窗口，一个跑后端，一个跑前端
- 前端开发联调依赖后端同时运行

### 6.1 启动后端

Windows PowerShell：

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

macOS / Linux：

```bash
cd backend
source .venv/bin/activate
python -m uvicorn app.main:app --reload
```

默认文档地址：

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/openapi.json`

### 6.2 启动前端

```bash
cd frontend
npm run dev
```

默认访问地址：

- `http://127.0.0.1:5173`

说明：

- Vite 已代理 `/api` 到 `http://127.0.0.1:8000`
- 启动前端开发环境时，需要同时启动后端，前端请求才会走到 FastAPI

## 7. 前端构建

安装依赖：

```bash
cd frontend
npm install
```

生产构建：

```bash
cd frontend
npm run build
```

说明：

- 当前已补充 `dev / build / preview` 脚本
- 生产构建仍可独立执行；开发联调时建议同时运行前后端

## 8. 测试命令

后端全量：

```powershell
cd backend
python -m unittest discover -s tests
```

一键质量检查：

```powershell
powershell -ExecutionPolicy Bypass -File .\run_quality_checks.ps1
```

这个脚本会执行：

1. 后端全量测试
2. 前端 `vite build`

## 9. 验收覆盖

当前仓库已经补了阶段二验收测试，覆盖：

- 数据库建表
- ProductDNA 识别
- 类目匹配
- 精细化优化
- 轻量裂变
- 四宫格切图
- 模型路由
- 会员权限
- 用量限制
- 导出校验
- 端到端 mock 流程

验收 fixture：

- `backend/tests/fixtures/acceptance_raw_product.json`

端到端验收测试：

- `backend/tests/test_quality_acceptance.py`

## 10. 当前限制

- 真实付费 AI 还没有正式接入，当前以 Mock/预留结构为主
- 前端还没有全面改成真实 API 驱动
- 认证体系还没有落地，目前很多接口仍通过可选 `user_id` 演示会员与额度逻辑
- 导入模板、导出模板管理还偏“配置化基础版”，不是完整运营后台

## 11. 下一步建议

建议优先做这两项之一：

1. 把前端 mock workflow 逐步接真实后端 API
2. 补完整 `README` 之外的部署文档，例如：
   - 本地开发指南
   - 接口清单
   - 数据库说明
   - Prompt 管理说明

## 12. 仓库地址

GitHub：

- `https://github.com/webjiancheng/crossborder-ai-listing-studio`
