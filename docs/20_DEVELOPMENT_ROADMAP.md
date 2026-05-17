    # 20 开发路线图

    ## 阶段1：项目骨架

目录、FastAPI、React、SQLite、AGENTS.md。

## 阶段2：数据库

实现所有核心表。

## 阶段3：商品识别与类目匹配

ProductDNA、CategoryMatch、MockAI。

## 阶段4：精细化优化

生成 ListingProduct、SKU、图片策略。

## 阶段5：轻量裂变

候选生成、用户选择、生成裂变商品。

## 阶段6：四宫格

提示词、占位生图、Pillow切图。

## 阶段7：模型供应商

Provider、Router、免费/本地模型。

## 阶段8：会员和用量

FeatureGate、UsageLimiter。

## 阶段9：导出

字段映射、Excel导出。

## 阶段10：UI联调

页面、状态、错误、用量展示。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/20_DEVELOPMENT_ROADMAP.md。

不要写代码。
只检查当前项目进度：
- 已完成哪些阶段
- 缺失哪些阶段
- 下一步建议执行哪个 docs 文件
    ```
