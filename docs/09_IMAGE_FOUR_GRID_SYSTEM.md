    # 09 四宫格低成本生图系统

    ## 目标

减少图片 API 消耗。

```text
传统：4张图 = 4次生图
四宫格：1张2x2图 = 1次生图 + 本地切4张
```

## 两种模式

### 当前商品轮播图模式

左上主图、右上场景图、左下卖点图、右下SKU/包装图。

### 轻量裂变主图模式

左上基础款、右上场景款、左下功能款、右下数量/套装款。

## 生图原则

- 基于 ProductDNA
- 基于 SKU
- 基于类目策略
- 不生成 Logo、水印、品牌
- 不生成复杂文字
- 商品数量和SKU一致

## 切图

1024x1024 切成四张 512x512。

## 文字处理

生图不生成复杂文字，本地用 Pillow/Canvas 后期叠加。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/09_IMAGE_FOUR_GRID_SYSTEM.md。

实现四宫格系统：
- image_grid_service.py
- 先用占位图片模拟四宫格
- 使用 Pillow 切成4张
- 保存 image_grids 和 image_grid_items
- API：
  POST /api/listings/{id}/image-grid
  POST /api/image-grids/{id}/split
- 写测试
    ```
