    # 16 任务队列与缓存

    ## 任务类型

```text
product_analyze
category_match
fine_operation
light_mutation_candidates
light_mutation_generate
four_grid_generate
four_grid_split
export_excel
```

## 状态

```text
pending
running
success
failed
cancelled
retrying
```

## 缓存对象

```text
ProductDNA
CategoryMatch
PromptRenderResult
AI生成结果
四宫格原图
四宫格切图
SKU整理结果
导出文件
```

## 去重

同一个商品已有 ProductDNA 不重复识别。
类目人工确认后不重复匹配。
四宫格已生成不重复生图。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/16_TASK_QUEUE_CACHE.md。

实现任务队列和缓存基础：
- tasks 表
- TaskService
- CacheService
- 先同步执行，不做后台线程
- 预留异步接口
- 写测试验证任务状态流转
    ```
