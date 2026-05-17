    # 08 AI 提示词系统

    ## 目标

所有提示词必须文件化、模板化、版本化，不能写死在代码里。

## 提示词文件

```text
prompts/product_dna.md
prompts/category_match.md
prompts/fine_operation.md
prompts/light_mutation_candidates.md
prompts/light_mutation_generate.md
prompts/image_strategy.md
prompts/four_grid_prompt.md
prompts/sku_normalize.md
prompts/description_package.md
prompts/export_validation.md
```

## 变量

```text
{raw_product}
{product_dna}
{category_match}
{platform}
{raw_skus}
{cost_info}
{user_settings}
{mutation_direction}
{image_style}
```

## 优先级

系统默认 → 平台 → 类目 → 模式 → 用户自定义 → 单商品临时提示词。

## 必须记录

提示词ID、版本、模型、输入、输出、时间、用量、错误。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/08_PROMPT_SYSTEM.md。

实现 Prompt Template System：
- 创建 prompts 默认文件
- 实现 PromptRenderer
- 支持变量替换
- 支持按 task_type 获取模板
- 保存 prompt_templates
- 写测试验证变量替换
    ```
