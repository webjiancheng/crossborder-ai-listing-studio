    # 01 Codex 执行指南

    ## 正确方式

可以让 Codex 根据 docs 文件夹按顺序执行，但必须一次一个文件。

正确：

```text
请只执行 docs/02_PROJECT_ARCHITECTURE.md
```

错误：

```text
请根据 docs 文件夹把整个项目全部开发完
```

## 推荐执行顺序

```text
00_MASTER_SPEC
02_PROJECT_ARCHITECTURE
03_DATABASE_DESIGN
04_PRODUCT_INTELLIGENCE_MAPPING
05_CATEGORY_MATCHING_ENGINE
06_FINE_OPERATION_ENGINE
07_LIGHT_MUTATION_ENGINE
08_PROMPT_SYSTEM
09_IMAGE_FOUR_GRID_SYSTEM
10_MODEL_PROVIDER_SYSTEM
11_FREE_MODEL_STRATEGY
12_MEMBERSHIP_SYSTEM
13_USAGE_METER
14_EXTENSION_PLUGIN_SYSTEM
15_EXPORT_TEMPLATE_SYSTEM
16_TASK_QUEUE_CACHE
17_UI_UX_DESIGN
18_API_DESIGN
19_ERROR_RETRY_SYSTEM
20_DEVELOPMENT_ROADMAP
```

## 每次完成后让 Codex 自检

```text
请检查是否能启动、是否能测试、是否误改无关文件、是否写死平台/模型/会员规则。
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请阅读 docs/01_CODEX_EXECUTION_GUIDE.md，并把它作为本项目开发规范。
之后我每次只指定一个 docs 文件，你只能执行那个文件中的任务。
    ```
