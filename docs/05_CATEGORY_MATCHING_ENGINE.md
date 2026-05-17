    # 05 类目匹配引擎

    ## 核心原则

AI不能直接生成类目ID，只能从本地类目树候选中选择。

## 流程

```text
ProductDNA
→ 关键词检索本地类目树 Top 10
→ AI rerank 候选类目
→ 返回最佳类目ID
→ 低置信度人工确认
```

## 输出

```json
{
  "best_category": {
    "category_id": "",
    "category_name": "",
    "category_path": "",
    "confidence": 0,
    "reason": ""
  },
  "candidate_categories": [],
  "need_manual_review": false
}
```

## 置信度规则

```text
>= 85 自动使用
70-84 提示确认
< 70 必须人工确认
```

## 类目反向影响

类目会影响：
标题策略、图片策略、SKU策略、描述结构、导出字段、风险规则。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/05_CATEGORY_MATCHING_ENGINE.md。

实现 Category Matching Engine：
- categories 模型
- 本地类目树 mock 数据
- 根据 ProductDNA 检索 Top 10 候选
- MockAI rerank
- 保存 category_matches
- API：POST /api/products/{id}/match-category
- confidence < 80 标记人工确认
- 写测试
    ```
