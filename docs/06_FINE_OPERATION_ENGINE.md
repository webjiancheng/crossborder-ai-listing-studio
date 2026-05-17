    # 06 采集产品精细化优化引擎

    ## 定义

精细化优化是默认主流程。

目标：把一个采集商品优化成一个可上架商品。

## 流程

```text
RawProduct
→ ProductDNA
→ CategoryMatch
→ 生成标题/英文标题/卖点/描述
→ 生成图片策略和四宫格提示词
→ SKU整理
→ 包装清单
→ 利润建议
→ 字段校验
→ ListingProduct
```

## 输出

```json
{
  "mode": "fine_operation",
  "category_id": "",
  "title_cn": "",
  "title_en": "",
  "main_keyword": "",
  "seo_keywords": [],
  "selling_points": [],
  "description": "",
  "sku_plan": {},
  "image_plan": {},
  "package_list": [],
  "price_plan": {},
  "risk_notes": []
}
```

## 原则

- 不虚构功能
- 不改变真实商品
- 图片提示词基于 ProductDNA
- SKU基于原始SKU和视觉识别
- 类目ID来自类目匹配结果

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/06_FINE_OPERATION_ENGINE.md。

实现 Fine Operation Engine：
- 输入 raw_product_id
- 读取 ProductDNA 和 CategoryMatch
- 使用 MockAIProvider 生成优化结果
- 创建 listing_products、skus、product_images 写入逻辑
- 只生成 image_plan 和 four_grid_prompt，不接真实生图
- API：POST /api/products/{id}/fine-operation
- 写测试
    ```
