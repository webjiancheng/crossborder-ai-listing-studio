    # 18 API 设计

    ## 产品

```text
GET /api/products
POST /api/products
GET /api/products/{id}
POST /api/products/{id}/analyze
POST /api/products/{id}/match-category
POST /api/products/{id}/fine-operation
```

## 裂变

```text
POST /api/products/{id}/mutation-candidates
GET /api/products/{id}/mutation-candidates
POST /api/mutation-candidates/{id}/select
POST /api/mutations/generate-selected
```

## 图片

```text
POST /api/listings/{id}/image-grid
POST /api/image-grids/{id}/split
GET /api/listings/{id}/images
```

## 模型、提示词、会员、导出

```text
GET /api/model-providers
POST /api/model-providers
GET /api/prompts
PUT /api/prompts/{id}
GET /api/membership/current
GET /api/usage/today
POST /api/export/jobs
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/18_API_DESIGN.md。

创建 FastAPI 路由骨架：
- 所有接口先返回 mock 或调用已有 service
- 使用 Pydantic schema
- 确保 /docs 可见
- 写最小测试
    ```
