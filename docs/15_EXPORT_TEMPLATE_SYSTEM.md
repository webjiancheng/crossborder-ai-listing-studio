    # 15 导出模板系统

    ## 目标

支持 Temu/SHEIN 以及后续平台导出。

## 流程

```text
选择上架商品
→ 选择平台模板
→ 字段映射
→ 必填校验
→ 生成 Excel
→ 保存 export_jobs
```

## 字段来源

```text
类目ID ← CategoryMatch
标题 ← ListingProduct
图片 ← ProductImages
SKU ← Skus
价格 ← Skus
包装清单 ← ListingProduct/Sku
货源链接 ← RawProduct
```

## 字段映射配置

```json
{
  "template_column": "类目ID",
  "source_path": "listing.category_id",
  "required": true
}
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/15_EXPORT_TEMPLATE_SYSTEM.md。

实现导出模板系统：
- ExportService
- openpyxl 生成 xlsx
- mock 字段映射
- 必填字段校验
- 保存 export_jobs
- 写测试验证能生成 xlsx
    ```
