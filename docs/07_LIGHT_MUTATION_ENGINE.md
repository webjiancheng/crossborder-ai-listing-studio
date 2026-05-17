    # 07 采集产品轻量裂变引擎

    ## 定义

轻量裂变基于同一个 ProductDNA 生成 3-5 个低成本差异商品。

不是深度裂变，不默认生成几十个商品。

## 裂变类型

```text
标题关键词裂变
主图角度裂变
SKU数量裂变
颜色款裂变
场景定位裂变
轻套装裂变
```

## 流程

```text
已识别商品
→ 读取 ProductDNA 和 CategoryID
→ 生成裂变候选
→ 用户勾选
→ 生成标题/SKU/价格/图片提示词
→ 优先复用四宫格
→ 必要时重新生图
→ ListingProduct
```

## 候选结构

```json
{
  "mutation_name": "",
  "mutation_type": "",
  "difference_point": "",
  "fields_to_change": [],
  "fields_to_inherit": [],
  "need_image_ai": false,
  "can_use_four_grid_tile": true,
  "need_profit_recalculate": false
}
```

## 默认继承

类目ID、货源链接、材质、基础描述、来源平台、基础尺寸、发货时效。

## 默认变化

标题、英文标题、关键词、主图方向、SKU数量/颜色、包装清单、价格、图片提示词。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/07_LIGHT_MUTATION_ENGINE.md。

实现 Light Mutation Engine：
- 先生成 mutation_candidates，不直接生成最终商品
- 用户选中后再生成 listing_products
- 默认3-4个候选
- 使用 MockAIProvider
- API：
  POST /api/products/{id}/mutation-candidates
  POST /api/mutation-candidates/{id}/select
  POST /api/mutations/generate-selected
- 写测试
    ```
