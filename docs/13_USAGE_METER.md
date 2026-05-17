    # 13 用量统计与额度系统

    ## 统计类型

```text
product_collect
text_ai_call
vision_ai_call
image_ai_call
export_job
mutation_product
```

## 流程

```text
发起任务
→ 检查会员权限
→ 检查今日额度
→ 预估消耗
→ 用户确认
→ 执行任务
→ 记录实际消耗
```

## 页面显示

```text
今日采集：x / limit
文本AI：x / limit
生图：x / limit
导出：x / limit
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/13_USAGE_METER.md。

实现用量统计：
- usage_records
- UsageService
- check_limit
- record_usage
- estimate_task_usage
- 集成 MembershipService
- 写测试验证超额度拦截
    ```
