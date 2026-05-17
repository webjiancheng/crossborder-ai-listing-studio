    # 21 Codex 话术总表

    ## 通用话术

```text
请只执行 docs/文件名.md。
不要执行其他文件，不要扩展未指定模块。
完成后输出修改文件、新增文件、运行命令、测试命令、TODO。
```

## 按顺序复制

### 1 项目骨架

```text
请只执行 docs/02_PROJECT_ARCHITECTURE.md。
```

### 2 数据库

```text
请只执行 docs/03_DATABASE_DESIGN.md。
```

### 3 商品识别

```text
请只执行 docs/04_PRODUCT_INTELLIGENCE_MAPPING.md。
```

### 4 类目匹配

```text
请只执行 docs/05_CATEGORY_MATCHING_ENGINE.md。
```

### 5 精细化优化

```text
请只执行 docs/06_FINE_OPERATION_ENGINE.md。
```

### 6 轻量裂变

```text
请只执行 docs/07_LIGHT_MUTATION_ENGINE.md。
```

### 7 提示词

```text
请只执行 docs/08_PROMPT_SYSTEM.md。
```

### 8 四宫格

```text
请只执行 docs/09_IMAGE_FOUR_GRID_SYSTEM.md。
```

### 9 模型供应商

```text
请只执行 docs/10_MODEL_PROVIDER_SYSTEM.md。
```

### 10 免费模型

```text
请只执行 docs/11_FREE_MODEL_STRATEGY.md。
```

### 11 会员

```text
请只执行 docs/12_MEMBERSHIP_SYSTEM.md。
```

### 12 用量

```text
请只执行 docs/13_USAGE_METER.md。
```

### 13 插件

```text
请只执行 docs/14_EXTENSION_PLUGIN_SYSTEM.md。
```

### 14 导出

```text
请只执行 docs/15_EXPORT_TEMPLATE_SYSTEM.md。
```

### 15 任务队列

```text
请只执行 docs/16_TASK_QUEUE_CACHE.md。
```

### 16 UI

```text
请只执行 docs/17_UI_UX_DESIGN.md。
```

### 17 API

```text
请只执行 docs/18_API_DESIGN.md。
```

### 18 错误重试

```text
请只执行 docs/19_ERROR_RETRY_SYSTEM.md。
```

### 19 路线图检查

```text
请只执行 docs/20_DEVELOPMENT_ROADMAP.md。
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请阅读 docs/21_CODEX_PROMPTS.md。
后续我会按这里的话术逐个执行。
你必须一次只执行一个文件。
    ```
