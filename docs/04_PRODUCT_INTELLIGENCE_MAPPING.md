    # 04 商品识别与字段映射引擎

    ## 专业名称

Product Intelligence Mapping Engine

## 核心作用

把采集来的原始证据转换为 ProductDNA。

## 输入

```text
页面截图
原始标题
原始主图
原始轮播图
原始详情图
原始SKU
原始价格
原始描述
货源链接
```

## 输出 ProductDNA

```json
{
  "product_identity": {
    "product_name": "",
    "product_type": "",
    "main_usage": ""
  },
  "visual_attributes": {
    "shape": "",
    "colors": [],
    "material_guess": [],
    "visible_quantity": "",
    "scene": []
  },
  "text_attributes": {
    "raw_keywords": [],
    "function_words": [],
    "scene_words": [],
    "material_words": []
  },
  "sku_attributes": {
    "colors": [],
    "sizes": [],
    "quantity_options": [],
    "style_options": []
  },
  "category_keywords": [],
  "title_facts": [],
  "image_prompt_facts": [],
  "sku_facts": [],
  "risk_flags": [],
  "confidence_scores": {},
  "evidence_sources": {}
}
```

## 字段关联逻辑

| 原始来源 | 识别内容 | 下游用途 |
|---|---|---|
| 页面截图 | 外观、颜色、结构、数量、场景 | 图片提示词、主图、SKU图 |
| 原始标题 | 商品名、关键词、功能词 | 中文标题、英文标题、类目关键词 |
| 原始SKU | 颜色、尺寸、数量、款式 | SKU字段、包装清单 |
| 详情图 | 材质、尺寸、卖点、用法 | 描述、尺寸图、卖点图 |
| 原始价格 | 成本基础 | 价格、利润 |

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/04_PRODUCT_INTELLIGENCE_MAPPING.md。

实现 Product Intelligence Mapping Engine：
- ProductDNA Pydantic schema
- product_intelligence_service.py
- 使用 MockAIProvider
- POST /api/products/{id}/analyze
- GET /api/products/{id}/analysis
- 保存结果到 product_analysis
- 写测试
    ```
