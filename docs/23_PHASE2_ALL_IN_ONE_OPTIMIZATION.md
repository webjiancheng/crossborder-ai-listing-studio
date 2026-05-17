# 23 第二阶段功能优化总文档

> 文件名建议：`docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md`  
> 用途：基础架构、数据库、Mock流程、基础UI、API、会员、用量、导出等第一阶段 MD 执行完成后，继续让 Codex 做第二阶段功能优化。  
> 目标：文件少一点，内容集中一点，Codex 按章节逐步执行。

---

# 0. 第二阶段总目标

前面第一阶段已经完成：

```text
项目骨架
数据库模型
基础API
Mock AI Provider
ProductDNA
类目匹配
精细化优化
轻量裂变
四宫格切图
模型供应商抽象
会员基础结构
用量统计
导出基础结构
UI占位页面
```

第二阶段要从“能跑通”升级为：

```text
可导出真实模板字段
字段可动态配置
类目ID来自模板类目树
包装清单VID可导入和匹配
AI标题Prompt完整
AI生图Prompt完整
AI输出能绑定到系统字段
精细化优化结果更可用
轻量裂变更可控
会员和用量真正生效
UI流程能完整操作
测试验收补齐
```

---

# 1. Codex 执行方式

## 1.1 不能一次性全部实现

虽然内容放在一个 MD 里，但 Codex 不能一次性实现全部章节。

正确方式：

```text
每次只执行一个章节
每次只改当前章节相关文件
每次执行后运行测试
测试通过后再执行下一章节
```

## 1.2 给 Codex 的总控话术

```text
前面的基础开发 MD 已经执行完成。

现在进入第二阶段功能优化。

请阅读：
docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md

注意：
1. 这是第二阶段总文档。
2. 本轮只执行我指定的章节。
3. 不要一次性实现全部章节。
4. 不要重写已有架构。
5. 不要删除已有模块。
6. 如果发现前置功能缺失，先说明缺失项，不要盲目重构。
7. 每次完成后必须运行测试，并说明修改文件、新增文件、测试命令、测试结果、下一步建议。
```

---

# 2. 执行章节顺序

建议按下面顺序执行：

```text
第1章：最终表格字段系统
第2章：动态导出字段配置
第3章：模板类目树与包装清单导入
第4章：商品识别准确度优化
第5章：类目匹配准确度优化
第6章：精细化优化功能优化
第7章：轻量裂变功能优化
第8章：默认AI标题Prompt
第9章：默认AI生图Prompt
第10章：Prompt输出结构与字段绑定
第11章：四宫格图片策略优化
第12章：模型供应商与真实AI接入准备
第13章：导出系统优化
第14章：会员与用量优化
第15章：UI工作流优化
第16章：质量测试与验收
```

---

# 第1章 最终表格字段系统

## 1.1 目标

系统最终一定要能生成平台导入表格字段，并支持后续动态配置字段、字段映射、字段校验和导出。

最终用户真正要的是：

```text
能导出平台可用 Excel 表格
```

所以系统必须明确：

```text
AI识别结果
→ 中间商品字段
→ 平台导出字段
→ Excel模板列
```

---

## 1.2 字段分层

### 原始证据字段 Raw Evidence

```text
source_platform
source_url
raw_title
raw_price
raw_images
raw_skus
raw_description
raw_attributes
page_screenshot
crawl_time
```

### 商品识别字段 ProductDNA

```text
product_name
product_type
material
colors
sizes
quantity_options
functions
scenes
target_users
category_keywords
title_facts
image_prompt_facts
sku_facts
risk_flags
confidence_scores
evidence_sources
```

### 标准上架商品字段 ListingProduct

```text
listing_id
raw_product_id
platform
category_id
category_path
spu_code
product_title_cn
product_title_en
product_description
delivery_time
main_sku_code
origin_place
external_product_url
carousel_images
material_image
is_customized
spec_name_1
spec_values_1
spec_name_2
spec_values_2
sensitive_flag
sensitive_values
package_list
source_links
status
```

### SKU字段 ListingSKU

```text
sku_id
listing_id
platform_sku
spec_value_1
spec_value_2
preview_image
declare_price_cny
suggested_price_cny
length_cm
width_cm
height_cm
weight_g
stock
sku_class_type
sku_class_quantity
sku_class_unit
is_independent_package
package_list_vid
package_list_quantity
```

### 图片字段 ProductImage

```text
image_id
listing_id
sku_id
image_type
image_url
local_path
prompt
grid_id
grid_position
sort_order
selected
```

---

## 1.3 Temu非服饰模板字段清单

最终导出字段需要覆盖：

```text
类目ID
主编号
产品标题
英文标题
产品描述
承诺发货时效
主货号
产地
站外产品链接
产品轮播图
产品素材图
定制品
规格名称1
规格属性值1
规格名称2
规格属性值2
预览图
申报价（CNY）
建议售价（CNY）
长（cm）
宽（cm）
高（cm）
重量（g）
库存
平台SKU
是否敏感属性
敏感属性值
储电容量
刀具长度
刀具尖度
液体容量
产品编码类型
产品编码
SKU分类类型
SKU分类数量
SKU分类单位
是否独立包装
包装清单
包装清单数量
主图视频
产品说明书
货源链接
```

---

## 1.4 新增 export_field_configs 表

```text
id
platform
template_code
field_key
field_label
source_entity
source_path
data_type
required
condition_required
default_value
transform_rule
validator_rule
display_order
enabled
created_at
updated_at
```

示例：

```json
{
  "platform": "temu",
  "template_code": "non_apparel",
  "field_key": "category_id",
  "field_label": "类目ID",
  "source_entity": "category_match",
  "source_path": "category_match.category_id",
  "data_type": "string",
  "required": false,
  "validator_rule": "must_exist_in_category_tree",
  "display_order": 1,
  "enabled": true
}
```

---

## 1.5 Codex执行话术：第1章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第1章 最终表格字段系统】。

目标：
补充最终导出字段系统，让平台模板字段可以动态配置、动态映射、动态校验。

要求：
1. 新增 export_field_configs 数据表。
2. 新增 ExportFieldConfig schema。
3. 新增 ExportFieldService。
4. 内置 Temu 非服饰模板字段配置。
5. 导出服务后续要从 export_field_configs 读取字段，不要写死Excel列。
6. 支持 required、default_value、source_path、validator_rule、display_order。
7. UI 增加导出字段配置页占位。
8. 写测试验证：
   - 能读取字段配置
   - 能根据source_path取值
   - 必填字段缺失会报错
   - 能按display_order排序
完成后运行测试，不要执行下一章。
```

---

# 第2章 动态导出字段配置

## 2.1 目标

后续用户可以自己配置：

```text
哪些字段导出
字段从哪里取
默认值是什么
是否必填
怎么转换
怎么校验
导出顺序是什么
```

系统不能写死：

```text
固定Temu字段
固定SHEIN字段
永远导出同一批列
```

---

## 2.2 字段配置结构

```json
{
  "field_key": "product_title_cn",
  "field_label": "*产品标题",
  "platform": "temu",
  "template_code": "non_apparel",
  "source_path": "listing.product_title_cn",
  "data_type": "text",
  "required": true,
  "default_value": "",
  "transform_rule": "trim|max_length:200",
  "validator_rule": "not_empty",
  "export_column_index": 4,
  "enabled": true
}
```

---

## 2.3 source_path规则

支持：

```text
raw.source_url
analysis.product_dna.material
category.category_id
category.category_path
listing.product_title_cn
listing.product_title_en
listing.description
listing.package_list
images.carousel_urls
images.material_image
sku.spec_name_1
sku.spec_value_1
sku.declare_price_cny
sku.suggested_price_cny
sku.weight_g
sku.length_cm
sku.width_cm
sku.height_cm
settings.origin_place
custom.xxx
```

---

## 2.4 transform_rule 示例

```text
trim
join_lines
join_comma
round_2
round_int
url_lines_max_10
default_if_empty:否
map_yes_no
max_length:200
```

---

## 2.5 validator_rule 示例

```text
not_empty
number_min:0
integer_min:1
url_required
max_images:10
must_exist_in_category_tree
required_if:sensitive_flag=是
required_if:sku_class_type=组合装
```

---

## 2.6 Codex执行话术：第2章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第2章 动态导出字段配置】。

目标：
实现动态导出字段配置，让用户后续可以配置导出字段、字段来源、默认值、校验规则和导出顺序。

要求：
1. ExportFieldConfig 支持 source_path、transform_rule、validator_rule。
2. ExportService 根据配置动态取值。
3. 实现 source_path 解析器。
4. 实现基础 transform：trim、join_lines、round_2、default_if_empty、url_lines_max_10。
5. 实现基础 validator：not_empty、number_min、integer_min、max_images、required_if。
6. UI 增加字段配置页基础表格。
7. 写测试覆盖 source_path、transform、validator。
完成后运行测试，不要执行下一章。
```

---

# 第3章 模板类目树与包装清单导入

## 3.1 目标

从上传的妙手Temu导入模板中读取：

```text
类目ID sheet
包装清单 sheet
```

建立本地类目树和包装清单库。

---

## 3.2 模板中的数据

类目ID sheet 示例：

```text
类目ID | 类目树
4      | CD和黑胶唱片>电子音乐、DJ舞曲>氛围音乐
```

包装清单 sheet 示例：

```text
Vid    | 单位 | 名称
222143 | 件   | 按摩仪
222158 | 件   | 宠物配饰
```

---

## 3.3 categories 表补充字段

```text
id
platform
template_code
category_id
category_path
category_name
level_1
level_2
level_3
level_4
level_5
keywords_json
enabled
created_at
updated_at
```

---

## 3.4 类目路径解析

把：

```text
厨房用品>厨房小工具>空气炸锅配件
```

解析为：

```text
level_1 = 厨房用品
level_2 = 厨房小工具
level_3 = 空气炸锅配件
category_name = 空气炸锅配件
```

---

## 3.5 package_items 表

```text
id
platform
template_code
vid
unit
name
keywords_json
enabled
created_at
updated_at
```

---

## 3.6 包装清单匹配

根据 ProductDNA 和 SKU 判断包装清单 VID。

例如：

```text
商品类型：宠物玩具
→ 搜索包装清单名称：宠物玩具
→ 返回 vid
```

如果找不到：

```text
need_manual_review = true
```

---

## 3.7 类目匹配原则

```text
ProductDNA
→ 生成 category_keywords
→ 本地 categories 搜索 Top 10
→ AI只能从Top 10候选中选择
→ 返回 category_id
```

AI不能凭空生成类目ID。

---

## 3.8 Codex执行话术：第3章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第3章 模板类目树与包装清单导入】。

目标：
从妙手Temu导入模板中导入 类目ID sheet 和 包装清单 sheet，建立本地类目树和包装清单库。

要求：
1. 新增 categories 字段：template_code、level_1~level_5、keywords_json。
2. 新增 package_items 表。
3. 实现 TemplateImportService。
4. 支持读取xlsx中的：
   - 类目ID sheet：类目ID、类目树
   - 包装清单 sheet：Vid、单位、名称
5. 类目路径按 > 拆分。
6. 包装清单支持按名称搜索。
7. 类目匹配只能从 categories 候选中选择。
8. UI 增加类目管理和包装清单管理占位。
9. 写测试：导入一个mock xlsx，能生成categories和package_items。
完成后运行测试，不要执行下一章。
```

---

# 第4章 商品识别准确度优化

## 4.1 目标

提升 ProductDNA 的准确性，让系统能够从采集商品页面截图、标题、SKU、详情中识别商品信息。

核心链路：

```text
原始证据
→ 结构化识别
→ 置信度
→ 证据来源
→ 下游字段可用
```

---

## 4.2 关键字段需要证据来源

ProductDNA 中每个关键字段都要记录来源：

```text
product_name
product_type
material
colors
sizes
quantity_options
functions
scenes
target_users
category_keywords
image_prompt_facts
title_facts
sku_facts
risk_flags
```

字段结构：

```json
{
  "value": "",
  "confidence": 0,
  "sources": ["raw_title", "sku", "main_image", "detail_image", "page_screenshot"]
}
```

---

## 4.3 置信度分级

```text
>= 85：自动使用
70-84：使用但提示确认
< 70：进入人工确认字段
```

---

## 4.4 识别结果分层

```text
视觉识别 visual_attributes
文本识别 text_attributes
SKU识别 sku_attributes
详情识别 detail_attributes
综合商品画像 product_dna
```

---

## 4.5 冲突检测

例如：

```text
标题写黑色
SKU写白色
图片识别为灰色
```

输出：

```json
{
  "conflicts": [
    {
      "field": "color",
      "values": ["黑色", "白色", "灰色"],
      "sources": ["raw_title", "sku", "image"],
      "need_manual_review": true
    }
  ]
}
```

---

## 4.6 UI优化

商品详情页增加：

```text
商品识别结果面板
证据来源标签
置信度颜色标记
冲突提示
人工确认按钮
重新识别按钮
```

---

## 4.7 API优化

```text
GET /api/products/{id}/analysis
POST /api/products/{id}/analysis/recheck
POST /api/products/{id}/analysis/confirm-field
```

---

## 4.8 Codex执行话术：第4章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第4章 商品识别准确度优化】。

目标：
优化 ProductDNA 商品识别结果，让每个关键字段都有 value、confidence、sources，并支持冲突检测和人工确认字段。

要求：
1. 不要重写已有 Product Intelligence Service。
2. 在现有 schema/service 上扩展。
3. 增加 manual_review_fields 和 conflicts。
4. 增加 API：
   - GET /api/products/{id}/analysis
   - POST /api/products/{id}/analysis/recheck
   - POST /api/products/{id}/analysis/confirm-field
5. UI 商品详情页增加识别结果面板。
6. 写测试：
   - 能生成带置信度的 ProductDNA
   - 能检测颜色冲突
   - 能确认字段
完成后运行测试，不要执行下一章。
```

---

# 第5章 类目匹配准确度优化

## 5.1 目标

提升平台类目ID匹配准确率。

AI不能凭空生成类目ID，只能从本地类目树候选中选择。

---

## 5.2 类目召回参考字段

```text
product_type
category_keywords
title_facts
image_prompt_facts
sku_facts
raw_title
raw_keywords
```

---

## 5.3 多策略召回

```text
关键词匹配
路径匹配
embedding相似度匹配
```

第一阶段 embedding 可以 mock，接口先预留。

---

## 5.4 Top N 候选

默认 Top 10。

用户可配置：

```text
Top 5 / Top 10 / Top 20
```

---

## 5.5 类目解释输出

```json
{
  "category_id": "",
  "category_path": "",
  "score": 92,
  "reason": "商品为空气炸锅硅胶垫，和厨房用品 > 空气炸锅配件匹配",
  "matched_keywords": ["空气炸锅", "硅胶垫", "厨房"],
  "risk": ""
}
```

---

## 5.6 UI优化

类目匹配面板显示：

```text
AI推荐类目
Top 10候选类目
匹配分数
匹配原因
匹配关键词
一键应用
手动搜索类目
```

---

## 5.7 API优化

```text
POST /api/products/{id}/match-category
GET /api/products/{id}/category-candidates
POST /api/products/{id}/confirm-category
GET /api/categories/search?q=
```

---

## 5.8 Codex执行话术：第5章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第5章 类目匹配准确度优化】。

目标：
优化类目匹配，让系统支持关键词召回、路径召回、embedding接口预留、Top10候选、人工确认。

要求：
1. 不要让AI直接生成类目ID。
2. 增加 matched_keywords、reason、score。
3. 增加类目搜索 API。
4. 增加 confirm-category API。
5. UI 增加候选类目面板。
6. 写测试验证：
   - 能召回Top10
   - confidence < 80 时需要人工确认
   - 用户可以确认类目
完成后运行测试，不要执行下一章。
```

---

# 第6章 采集产品精细化优化功能优化

## 6.1 目标

让“采集产品精细化优化”从 mock 结果变成真正可用的运营流程。

目标：

```text
一个采集商品
→ 一个高质量上架商品
```

---

## 6.2 前置检查

执行前检查：

```text
是否已有 ProductDNA
是否已有类目ID
是否有标题
是否有SKU
是否有图片
是否缺成本
是否存在低置信度字段
```

如果缺失：

```text
自动补跑前置步骤或提示用户确认
```

---

## 6.3 运营方案 operation_plan

先生成方案，不直接生成最终字段。

```json
{
  "title_action": "rewrite",
  "image_action": "four_grid",
  "sku_action": "normalize",
  "description_action": "short_rewrite",
  "price_action": "calculate",
  "need_user_confirm": false
}
```

---

## 6.4 标题优化

生成：

```text
中文标题候选 3 个
英文标题候选 3 个
推荐标题
主关键词
SEO关键词
```

---

## 6.5 SKU整理

基于原始SKU整理：

```text
颜色
尺寸
数量
款式
SKU编码
库存
预览图方向
```

---

## 6.6 描述优化

生成：

```text
产品简介
核心卖点
适用场景
规格说明
包装清单
注意事项
```

---

## 6.7 图片策略

生成：

```text
主图方向
四宫格提示词
轮播图结构
SKU图方向
尺寸图方向
```

---

## 6.8 UI优化

精细化优化页增加：

```text
一键生成运营方案
标题候选选择
SKU整理预览
描述预览
四宫格提示词预览
预计API消耗
确认生成
字段回退
```

---

## 6.9 Codex执行话术：第6章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第6章 采集产品精细化优化功能优化】。

目标：
优化精细化运营流程，让它有前置检查、运营方案、标题候选、SKU整理、描述、图片策略、AI草稿和用户确认。

要求：
1. 不要重写已有 FineOperationService。
2. 增加 operation_plan。
3. 增加 title_candidates。
4. 增加 sku_normalization。
5. 增加 image_strategy。
6. 增加 draft/final 状态。
7. UI 增加精细化优化详情页交互。
8. 写测试验证完整流程。
完成后运行测试，不要执行下一章。
```

---

# 第7章 轻量产品裂变功能优化

## 7.1 目标

让轻量裂变更可控、更省 API、更贴近实际铺货。

轻量裂变不是深度裂变。

默认：

```text
生成 3-5 个候选
用户勾选后再生成
优先复用四宫格
```

---

## 7.2 裂变候选字段

```text
裂变名称
裂变类型
差异点
变化字段
继承字段
是否需要新图
是否可复用四宫格
是否需要重算价格
推荐分
风险提示
```

---

## 7.3 裂变类型控制

支持：

```text
标题关键词裂变
主图角度裂变
SKU数量裂变
颜色款裂变
场景定位裂变
轻套装裂变
```

不默认做：

```text
深度裂变
大量新图片
大幅重写详情
重新创建几十个商品
```

---

## 7.4 图片复用策略

```text
只改标题 → 不需要新图
改场景 → 可用四宫格场景图
改数量 → 需要数量一致图片
改颜色 → 需要颜色一致图片
改套装 → 需要套装图
```

---

## 7.5 UI优化

轻量裂变页增加：

```text
候选生成按钮
候选勾选表
预计文本AI消耗
预计生图消耗
图片复用提示
批量生成按钮
生成后对比表
```

---

## 7.6 Codex执行话术：第7章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第7章 轻量产品裂变功能优化】。

目标：
优化轻量裂变，让它先生成候选，用户选择后再生成商品，并支持图片复用策略。

要求：
1. 不要做深度裂变。
2. 默认3-5个候选。
3. 候选要包含 changed_fields、inherited_fields、need_image_ai、can_use_four_grid_tile。
4. 生成商品时只处理 selected=true 的候选。
5. 每个裂变商品必须有 parent_listing_id。
6. UI 增加候选勾选和消耗预估。
7. 写测试验证只生成选中的候选。
完成后运行测试，不要执行下一章。
```

---

# 第8章 默认AI标题生成Prompt

## 8.1 标题生成原则

标题必须基于：

```text
ProductDNA
类目路径
原始标题
SKU属性
商品功能
商品材质
使用场景
平台规则
禁用词
```

---

## 8.2 中文标题生成 Prompt

```text
你是 Temu/SHEIN 跨境电商商品标题优化专家。

任务：
根据商品识别结果 ProductDNA、平台类目、SKU信息和原始标题，生成适合平台导入模板的中文商品标题。

重要规则：
1. 标题必须真实反映商品，不得虚构功能、材质、认证、品牌。
2. 标题必须包含核心品类词。
3. 如果SKU包含数量，如2件装/4件装，标题必须体现数量。
4. 如果SKU包含颜色，标题可以体现颜色，但不能和SKU冲突。
5. 如果商品有明确场景，可以加入场景词，如厨房、宠物、浴室、收纳、户外。
6. 不使用品牌词、侵权词、极限词、医疗功效词。
7. 不使用“官方、正品、第一、最强、爆款、全网最低”等违规词。
8. 标题长度建议 30-70 个中文字符。
9. 输出3个候选标题，并给出推荐标题。
10. 输出标题中使用了哪些关键词，以及这些关键词来自哪些证据字段。

输入：
原始标题：{raw_title}
商品画像 ProductDNA：{product_dna}
类目路径：{category_path}
SKU信息：{sku_info}
平台：{platform}
禁用词：{forbidden_words}
用户补充要求：{user_requirement}

输出JSON：
{
  "title_candidates": [
    {
      "title_cn": "",
      "keywords_used": [],
      "evidence_sources": [],
      "reason": "",
      "score": 0
    }
  ],
  "recommended_title_cn": "",
  "risk_notes": []
}
```

---

## 8.3 英文标题生成 Prompt

```text
You are a Temu/SHEIN cross-border e-commerce listing title expert.

Task:
Generate English product titles based on ProductDNA, category path, SKU information, and the original title.

Rules:
1. The title must be accurate and based on known product facts.
2. Put the core product keyword near the beginning.
3. Include important attributes such as material, function, quantity, size, color, and use case when available.
4. If SKU contains quantity such as 2PCS or 4PCS, the English title must include it.
5. Do not use brand names, trademarked terms, exaggerated claims, medical claims, or restricted words.
6. Keep the title natural, searchable, and suitable for Temu/SHEIN listing.
7. Generate 3 title options and recommend the best one.
8. Output keywords and evidence sources.

Input:
Original title: {raw_title}
ProductDNA: {product_dna}
Category path: {category_path}
SKU info: {sku_info}
Platform: {platform}
Forbidden words: {forbidden_words}
User requirement: {user_requirement}

Output JSON:
{
  "title_candidates": [
    {
      "title_en": "",
      "main_keyword": "",
      "keywords_used": [],
      "evidence_sources": [],
      "reason": "",
      "score": 0
    }
  ],
  "recommended_title_en": "",
  "seo_keywords": [],
  "risk_notes": []
}
```

---

## 8.4 标题精细化优化 Prompt

```text
你是跨境电商标题精修专家。

任务：
在不改变商品真实属性的前提下，优化当前商品标题，使其更适合平台搜索和导出模板。

输入：
当前中文标题：{current_title_cn}
当前英文标题：{current_title_en}
ProductDNA：{product_dna}
类目路径：{category_path}
SKU信息：{sku_info}
需要强调的卖点：{selling_points}
平台：{platform}

要求：
1. 保留商品核心品类词。
2. 不改变SKU数量、颜色、尺寸含义。
3. 增强搜索词覆盖，但不要关键词堆砌。
4. 输出优化前后差异说明。
5. 输出3个优化版本。

输出JSON：
{
  "optimized_titles": [
    {
      "title_cn": "",
      "title_en": "",
      "changes": [],
      "score": 0
    }
  ],
  "recommended": {
    "title_cn": "",
    "title_en": ""
  }
}
```

---

## 8.5 轻量裂变标题 Prompt

```text
你是跨境电商轻量裂变标题专家。

任务：
基于同一个 ProductDNA，为轻量裂变商品生成差异化标题。

轻量裂变方向：
{mutation_direction}

规则：
1. 每个标题只能围绕一个明确差异点变化。
2. 默认继承原商品类目、材质、基础属性。
3. 如果是数量裂变，标题必须体现数量。
4. 如果是场景裂变，标题必须体现场景。
5. 如果是功能裂变，标题必须突出该功能。
6. 不生成和基础标题高度重复的标题。
7. 不虚构商品没有的功能。

输入：
基础标题：{base_title}
ProductDNA：{product_dna}
类目路径：{category_path}
SKU信息：{sku_info}
裂变方向：{mutation_direction}
禁用词：{forbidden_words}

输出JSON：
{
  "mutation_title": {
    "title_cn": "",
    "title_en": "",
    "main_keyword": "",
    "difference_point": "",
    "changed_terms": [],
    "inherited_terms": []
  },
  "risk_notes": []
}
```

---

## 8.6 Codex执行话术：第8章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第8章 默认AI标题生成Prompt】。

目标：
把默认标题生成提示词落地到 prompts/ 目录和 PromptTemplate 系统。

要求：
1. 新增 prompts/title_cn.md。
2. 新增 prompts/title_en.md。
3. 新增 prompts/title_refine.md。
4. 新增 prompts/light_mutation_title.md。
5. 每个Prompt支持变量：
   raw_title, product_dna, category_path, sku_info, platform, forbidden_words, user_requirement。
6. PromptRenderer 能加载这些模板。
7. UI提示词设置页能看到这些默认Prompt。
8. 写测试验证模板变量渲染。
完成后运行测试，不要执行下一章。
```

---

# 第9章 默认AI生图Prompt

## 9.1 生图提示词原则

生图 Prompt 必须来自结构化字段，不允许孤立生成。

必须关联：

```text
ProductDNA
商品外观
颜色
材质
SKU数量
SKU颜色
类目路径
平台风格
图片用途
裂变方向
包装清单
```

---

## 9.2 主图 Prompt

```text
生成一张适合 {platform} 跨境电商平台的商品主图。

商品信息：
{product_dna}

类目路径：
{category_path}

SKU信息：
{sku_info}

图片要求：
1. 白色或浅灰色干净背景。
2. 商品居中，占画面70%-80%。
3. 商品颜色、数量、材质必须与SKU一致。
4. 如果SKU是2件装，画面必须展示2件商品。
5. 如果SKU指定颜色，画面必须展示该颜色。
6. 不添加品牌Logo、水印、商标、平台标识。
7. 不添加复杂文字。
8. 不生成不存在的配件。
9. 光线明亮，边缘清晰，适合平台主图。
10. 图片风格真实、干净、商业化。

负面要求：
no logo, no watermark, no brand name, no text, no extra products, no distorted object, no wrong quantity, no wrong color
```

---

## 9.3 四宫格 Prompt：当前商品轮播图模式

```text
生成一张 2x2 四宫格跨境电商1:1高清商品图，用于当前商品的轮播图。

商品信息：
{product_dna}

类目路径：
{category_path}

SKU信息：
{sku_info}

包装清单：
{package_list}

平台：
{platform}

整体要求：
1. 四个宫格必须展示同一个真实商品。
2. 商品颜色、数量、材质必须和SKU一致。
3. 每个宫格边界清晰，方便后续切分。
4. 商品主体不能跨越宫格边界。
5. 不出现品牌Logo、水印、商标。
6. 不生成不存在的配件。
7. 尽量不生成文字，文字由本地后期叠加。
8. 图片风格统一，明亮清晰，适合跨境电商。

四宫格内容：
左上：白底主图，商品居中，占画面70%-80%。
右上：使用场景图，展示商品在 {main_scene} 中的使用效果。
左下：功能/细节图，突出 {main_function}。
右下：SKU/数量/包装图，展示 {sku_summary} 或包装清单。

负面提示：
no logo, no watermark, no brand name, no unreadable text, no extra products, no wrong quantity, no wrong color, no distorted shape
```

---

## 9.4 四宫格 Prompt：轻量裂变主图模式

```text
生成一张 2x2 四宫格跨境电商1:1高清商品图，用于轻量裂变商品主图。

基础商品信息：
{product_dna}

类目路径：
{category_path}

SKU信息：
{sku_info}

裂变方向：
{mutation_directions}

平台：
{platform}

整体要求：
1. 四个宫格都必须基于同一个真实商品。
2. 不改变商品本质。
3. 不虚构不存在的功能或配件。
4. 每个宫格可单独切分为一个裂变商品主图。
5. 商品颜色、数量、材质必须和对应裂变方向一致。
6. 不添加Logo、水印、品牌词。
7. 不生成复杂文字。

四宫格内容：
左上：基础款白底主图。
右上：场景款主图，突出 {scene_mutation}。
左下：功能款主图，突出 {function_mutation}。
右下：数量/套装款主图，突出 {quantity_or_bundle_mutation}。

负面提示：
no logo, no watermark, no brand name, no extra products, no wrong quantity, no wrong color, no distorted object, no unreadable text
```

---

## 9.5 轮播图 Prompt

```text
为商品生成一张跨境1:1高清电商轮播图。

图片用途：
{carousel_image_type}

商品信息：
{product_dna}

SKU信息：
{sku_info}

卖点：
{selling_point}

场景：
{scene}

要求：
1. 图片必须围绕当前轮播图用途。
2. 商品外观、颜色、数量必须和SKU一致。
3. 不出现品牌Logo、水印。
4. 不生成不存在的配件。
5. 不直接生成复杂文字，如需文字交给本地后期叠加。
6. 画面清晰，适合平台轮播图。

轮播图类型说明：
main：商品主体展示
scene：使用场景展示
feature：核心功能展示
detail：细节特写
sku：SKU展示
package：包装清单展示
size：尺寸说明展示
```

---

## 9.6 SKU图 Prompt

```text
生成一张商品SKU预览图。

商品信息：
{product_dna}

当前SKU：
{current_sku}

要求：
1. 只展示当前SKU对应的颜色、尺寸、数量或款式。
2. 不展示其他SKU，避免误导。
3. 背景干净，商品主体清晰。
4. 如果是颜色SKU，必须展示正确颜色。
5. 如果是数量SKU，必须展示正确数量。
6. 如果是套装SKU，必须展示套装内全部物品。
7. 不添加Logo、水印、品牌。
8. 适合用作平台SKU预览图。

负面提示：
no wrong color, no wrong quantity, no extra sku, no logo, no watermark, no brand name
```

---

## 9.7 尺寸图 Prompt

```text
生成一张商品尺寸说明图的底图。

商品信息：
{product_dna}

尺寸信息：
{dimension_info}

要求：
1. 展示商品正面或侧面，便于标注尺寸。
2. 画面简洁，背景干净。
3. 不直接生成复杂文字和数字，尺寸文字由本地后期叠加。
4. 商品比例尽量真实。
5. 不添加Logo、水印、品牌。
6. 适合跨境电商详情页使用。

后期叠加文字：
{dimension_overlay_text}
```

---

## 9.8 详情SKU图 Prompt

```text
生成一张商品详情页SKU展示图。

商品信息：
{product_dna}

SKU列表：
{sku_list}

要求：
1. 展示所有主要SKU款式。
2. 每个SKU之间排列清晰。
3. 展示颜色、尺寸、数量或款式差异。
4. 背景干净，风格统一。
5. 不生成错误SKU。
6. 不添加品牌Logo、水印。
7. 如需SKU名称，交给本地后期叠加。

负面提示：
no wrong sku, no extra product, no logo, no watermark, no unreadable text
```

---

## 9.9 包装清单图 Prompt

```text
生成一张包装清单展示图。

商品信息：
{product_dna}

包装清单：
{package_list}

SKU信息：
{sku_info}

要求：
1. 画面展示包装清单中的所有物品。
2. 数量必须和包装清单一致。
3. 不生成包装清单之外的物品。
4. 背景干净，物品排列清晰。
5. 不添加Logo、水印、品牌。
6. 文字说明由本地后期叠加。

负面提示：
no extra items, no missing items, no wrong quantity, no logo, no watermark
```

---

## 9.10 Codex执行话术：第9章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第9章 默认AI生图Prompt】。

目标：
把默认AI生图提示词落地到 prompts/ 目录和 PromptTemplate 系统。

要求：
1. 新增 prompts/image_main.md。
2. 新增 prompts/image_four_grid_carousel.md。
3. 新增 prompts/image_four_grid_mutation.md。
4. 新增 prompts/image_carousel.md。
5. 新增 prompts/image_sku.md。
6. 新增 prompts/image_size.md。
7. 新增 prompts/image_detail_sku.md。
8. 新增 prompts/image_package.md。
9. 每个Prompt必须支持 product_dna、category_path、sku_info、platform、package_list、mutation_directions 等变量。
10. PromptRenderer 能加载这些模板。
11. UI提示词设置页能编辑这些默认Prompt。
12. 写测试验证模板变量渲染。
完成后运行测试，不要执行下一章。
```

---

# 第10章 Prompt输出结构与字段绑定

## 10.1 目标

AI生成标题、图片提示词、SKU、描述后，必须写入明确字段，不能只返回一段文本。

必须要求AI输出 JSON。

---

## 10.2 标题Prompt输出字段绑定

AI输出：

```json
{
  "recommended_title_cn": "",
  "recommended_title_en": "",
  "title_candidates": [],
  "main_keyword": "",
  "seo_keywords": [],
  "keywords_used": [],
  "evidence_sources": [],
  "risk_notes": []
}
```

字段写入：

| AI输出 | 系统字段 |
|---|---|
| recommended_title_cn | listing_products.product_title_cn |
| recommended_title_en | listing_products.product_title_en |
| main_keyword | listing_products.main_keyword |
| seo_keywords | listing_products.seo_keywords_json |
| risk_notes | listing_products.risk_notes_json |

---

## 10.3 图片Prompt输出字段绑定

AI输出：

```json
{
  "image_strategy": "",
  "main_image_prompt": "",
  "four_grid_prompt": "",
  "negative_prompt": "",
  "grid_items": [],
  "carousel_prompts": [],
  "sku_image_prompts": [],
  "size_image_prompt": "",
  "package_image_prompt": ""
}
```

字段写入：

| AI输出 | 系统字段 |
|---|---|
| main_image_prompt | product_images.prompt where image_type=main |
| four_grid_prompt | image_grids.prompt |
| negative_prompt | image_grids.negative_prompt |
| grid_items | image_grid_items.usage config |
| carousel_prompts | product_images.prompt where image_type=carousel |
| sku_image_prompts | skus.preview_image_prompt |
| size_image_prompt | product_images.prompt where image_type=size |
| package_image_prompt | product_images.prompt where image_type=package |

---

## 10.4 SKU整理输出字段绑定

```json
{
  "spec_name_1": "",
  "spec_values_1": [],
  "spec_name_2": "",
  "spec_values_2": [],
  "sku_items": []
}
```

字段写入：

| AI输出 | 系统字段 |
|---|---|
| spec_name_1 | skus.spec_name_1 |
| spec_value_1 | skus.spec_value_1 |
| spec_name_2 | skus.spec_name_2 |
| spec_value_2 | skus.spec_value_2 |
| sku_code | skus.platform_sku |
| preview_image_prompt | skus.preview_image_prompt |

---

## 10.5 描述输出字段绑定

```json
{
  "description": "",
  "selling_points": [],
  "package_list": [],
  "notes": []
}
```

字段写入：

| AI输出 | 系统字段 |
|---|---|
| description | listing_products.product_description |
| selling_points | listing_products.selling_points_json |
| package_list | listing_products.package_list_json |
| notes | listing_products.notes_json |

---

## 10.6 导出字段绑定

最终导出必须经过 export_field_configs。

```text
AI输出字段
→ listing/skus/images/category
→ export_field_configs.source_path
→ Excel列
```

---

## 10.7 Codex执行话术：第10章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第10章 Prompt输出结构与字段绑定】。

目标：
让AI Prompt输出结构化JSON，并把输出字段绑定到系统字段。

要求：
1. 为标题、图片、SKU、描述分别定义 Pydantic Output Schema。
2. Prompt调用后必须解析为结构化对象。
3. 增加字段写入服务：PromptOutputBinder。
4. 标题结果写入 listing_products。
5. 图片Prompt写入 product_images/image_grids。
6. SKU结果写入 skus。
7. 描述结果写入 listing_products。
8. 写测试验证AI mock输出能正确绑定字段。
完成后运行测试，不要执行下一章。
```

---

# 第11章 四宫格图片策略优化

## 11.1 目标

提升图片提示词质量，减少生图成本。

核心：

```text
ProductDNA
→ 图片策略
→ 四宫格提示词
→ 生图/占位图
→ 切图
→ 用途分配
```

---

## 11.2 图片策略先行

先生成 image_strategy，不直接生图。

```json
{
  "mode": "single_product_carousel",
  "main_image_direction": "",
  "grid_items": [
    {
      "position": "top_left",
      "usage": "main_image",
      "visual_direction": ""
    }
  ]
}
```

---

## 11.3 四宫格两种模式

```text
single_product_carousel
multi_mutation_main_images
```

---

## 11.4 提示词必须关联字段

提示词必须引用：

```text
商品类型
商品外观
颜色
材质
SKU数量
场景
平台
类目策略
图片用途
```

---

## 11.5 默认 negative prompt

```text
no logo, no watermark, no brand name, no extra products, no unreadable text, no distorted object, no wrong quantity
```

---

## 11.6 本地文字叠加

生图不生成复杂文字。

本地支持：

```text
卖点文字
数量标签
尺寸标注
包装清单标签
```

第一阶段可只预留配置。

---

## 11.7 切图后用途分配

每张切图可以：

```text
设为主图
加入轮播图
设为SKU图
分配给裂变商品
下载
删除
```

---

## 11.8 Codex执行话术：第11章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第11章 四宫格图片策略优化】。

目标：
优化图片策略和四宫格系统，让四宫格支持两种模式、提示词关联ProductDNA、切图后用途分配。

要求：
1. 增加 image_strategy。
2. 支持 single_product_carousel 和 multi_mutation_main_images。
3. 增加 negative_prompt。
4. 切图后 image_grid_items 支持 usage 和 assigned_listing_product_id。
5. UI 增加四宫格用途分配。
6. 写测试验证四宫格切图和用途分配。
完成后运行测试，不要执行下一章。
```

---

# 第12章 模型供应商与真实AI接入准备

## 12.1 目标

在 MockProvider 基础上，为真实 AI 接入做准备。

本章可以先实现配置和接口，不要求立刻接真实付费API。

---

## 12.2 Provider 配置字段

```text
provider_name
provider_type
base_url
api_key
model_name
is_free
is_local
supports_text
supports_vision
supports_image
supports_embedding
enabled
```

---

## 12.3 任务路由

```text
product_dna → vision/text
category_match → embedding/text
fine_operation → text
light_mutation → text
four_grid_image → image
```

---

## 12.4 Fallback

如果首选模型失败：

```text
preferred → fallback_1 → fallback_2 → mock
```

---

## 12.5 省钱模式

省钱模式下：

```text
优先本地 Ollama
优先免费模型
优先缓存
不自动深度裂变
不自动完整生图
```

---

## 12.6 API Key 安全

```text
不要打印 API Key
日志中隐藏 API Key
配置字段预留加密
```

---

## 12.7 模型测试按钮

用户配置模型后可以测试：

```text
文本模型测试
视觉模型测试
生图模型测试
embedding模型测试
```

---

## 12.8 Codex执行话术：第12章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第12章 模型供应商与真实AI接入准备】。

目标：
优化模型供应商系统，支持真实AI接入前的配置、任务路由、fallback、省钱模式和测试连接。

要求：
1. 不要求接真实付费API。
2. 完善 model_providers 字段。
3. 完善 ModelRouter。
4. 增加 fallback 机制。
5. 增加 provider test API。
6. UI 模型设置页增加配置和测试按钮。
7. API Key 不允许写入日志。
8. 写测试验证路由、fallback、省钱模式。
完成后运行测试，不要执行下一章。
```

---

# 第13章 导出系统优化

## 13.1 目标

让导出功能从 mock xlsx 变成真正可用的模板导出系统。

---

## 13.2 导出前校验

检查：

```text
类目ID
标题
英文标题
主图/轮播图
SKU规格
SKU价格
库存
包装清单
重量尺寸
货源链接
```

---

## 13.3 字段映射配置

导出字段不能写死。

```json
{
  "template_column": "类目ID",
  "source_path": "listing.category_id",
  "required": true,
  "default_value": ""
}
```

---

## 13.4 导出预览

导出前展示：

```text
商品数
SKU数
缺失字段
风险字段
将导出的列
```

---

## 13.5 错误定位

如果导出失败，要显示：

```text
哪个商品
哪个SKU
哪个字段
为什么失败
如何修复
```

---

## 13.6 模板管理

支持：

```text
上传模板
选择模板
字段映射
保存映射配置
```

第一阶段可以先只做配置文件，不做复杂UI。

---

## 13.7 Codex执行话术：第13章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第13章 导出系统优化】。

目标：
优化导出系统，支持字段映射、导出前校验、导出预览、错误定位和导出记录。

要求：
1. 不要写死 Temu 字段。
2. 使用字段映射配置。
3. 缺必填字段禁止导出。
4. 错误要定位到商品/SKU/字段。
5. UI 增加导出预览和错误列表。
6. 写测试验证：
   - 正常导出xlsx
   - 缺字段禁止导出
   - 错误信息准确
完成后运行测试，不要执行下一章。
```

---

# 第14章 会员与用量优化

## 14.1 目标

让会员系统真正参与功能控制，而不只是有表。

---

## 14.2 FeatureGate

控制功能：

```text
can_use_fine_operation
can_use_light_mutation
can_use_deep_mutation
can_custom_prompt
can_custom_model
can_use_local_model
can_batch_export
can_use_team_features
```

---

## 14.3 UsageLimiter

控制次数：

```text
采集数量
文本AI次数
视觉AI次数
生图次数
导出次数
裂变商品数
```

---

## 14.4 任务执行前检查

每个消耗功能执行前：

```text
检查会员权限
检查剩余额度
预估本次消耗
用户确认
执行后记录实际消耗
```

---

## 14.5 额度不足提示

```json
{
  "allowed": false,
  "reason": "今日生图次数已用完",
  "current_usage": 5,
  "limit": 5,
  "upgrade_suggestion": "升级基础版可获得每日50次生图"
}
```

---

## 14.6 自带API Key策略

如果用户使用自己的API Key：

```text
可以不消耗平台AI额度
但仍然记录本地调用次数
会员可限制是否允许自定义模型
```

---

## 14.7 UI优化

会员与用量页显示：

```text
当前套餐
功能权限
今日用量
剩余额度
升级建议
使用自己的API Key开关
省钱模式
```

---

## 14.8 Codex执行话术：第14章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第14章 会员与用量优化】。

目标：
优化会员和用量系统，让权限和额度真正控制功能执行。

要求：
1. 实现 FeatureGate。
2. 实现 UsageLimiter。
3. 在精细化优化、轻量裂变、四宫格、导出前加入权限/额度检查。
4. 支持自带API Key不扣平台AI额度的标记。
5. UI 显示用量和预计消耗。
6. 写测试验证超额度拦截和权限控制。
完成后运行测试，不要执行下一章。
```

---

# 第15章 UI工作流优化

## 15.1 目标

让 UI 从占位页面变成可操作流程。

重点打通：

```text
原始暂存表
→ 商品识别
→ 类目匹配
→ 精细化优化
→ 轻量裂变
→ 四宫格
→ 上架池
→ 导出
```

---

## 15.2 页面优化

### 工作台

显示：

```text
今日采集
待识别
待优化
待裂变
待导出
失败任务
会员额度
```

### 原始暂存表

增加：

```text
批量选择
批量AI识别
批量精细化优化
批量轻量裂变
状态筛选
失败原因
```

### 商品详情页

增加：

```text
原始证据
ProductDNA
类目匹配
标题候选
SKU方案
图片策略
四宫格预览
用量预估
校验结果
```

### 精细化优化页

增加：

```text
生成运营方案
选择标题候选
确认SKU
确认描述
生成四宫格
加入上架池
```

### 轻量裂变页

增加：

```text
生成候选
勾选候选
预估消耗
生成裂变商品
图片分配
```

### 导出中心

增加：

```text
选择商品
导出预览
错误列表
下载Excel
历史导出
```

---

## 15.3 状态统一

```text
raw
analyzed
category_matched
fine_operated
mutation_candidate_ready
mutated
ready_to_export
exported
failed
```

---

## 15.4 Codex执行话术：第15章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第15章 UI工作流优化】。

目标：
优化前端UI，让用户可以完成从原始商品到导出的完整mock流程。

要求：
1. 不追求高级美化，先追求流程可用。
2. 使用已有 API。
3. 增加状态展示和操作按钮。
4. 增加用量预估展示。
5. 增加错误提示。
6. 写基础前端类型和API client。
7. 不要接真实AI。
完成后运行测试，不要执行下一章。
```

---

# 第16章 质量测试与验收标准

## 16.1 目标

让项目进入可持续开发状态。

---

## 16.2 后端测试必须覆盖

```text
数据库建表
ProductDNA生成
类目匹配
精细化优化
轻量裂变候选
四宫格切图
模型路由
会员权限
用量限制
导出校验
```

---

## 16.3 前端基础检查

检查：

```text
页面能打开
表格能显示
按钮能调用API
错误能展示
状态能更新
```

---

## 16.4 端到端 mock 流程

必须跑通：

```text
创建 RawProduct
→ Analyze
→ Match Category
→ Fine Operation
→ Generate Four Grid
→ Split Images
→ Export Excel
```

---

## 16.5 验收样例商品

```json
{
  "raw_title": "2件装灰色硅胶空气炸锅垫厨房防油防粘可重复使用烘焙垫",
  "raw_price": 3.8,
  "raw_skus": [
    {"color": "灰色", "quantity": "1件装"},
    {"color": "灰色", "quantity": "2件装"},
    {"color": "黑色", "quantity": "1件装"}
  ],
  "raw_description": "适用于空气炸锅，硅胶材质，可重复使用。"
}
```

---

## 16.6 Codex执行话术：第16章

```text
请只执行 docs/23_PHASE2_ALL_IN_ONE_OPTIMIZATION.md 的【第16章 质量测试与验收标准】。

目标：
补充项目测试和验收流程。

要求：
1. 增加后端核心测试。
2. 增加端到端 mock 流程测试。
3. 增加 mock 商品 fixture。
4. 确保测试命令可以一键运行。
5. 不实现新业务功能，只补测试和验收。
完成后运行测试。
```

---

# 17. 每次执行后的自检话术

每章执行完后，你可以让 Codex 自检：

```text
请自检本轮实现：

1. 是否误改了无关模块？
2. 是否破坏已有测试？
3. 是否写死了平台、模型、会员或模板？
4. 类目ID是否只能来自类目树？
5. Prompt是否支持变量？
6. AI输出是否是JSON结构？
7. 是否有可运行的测试命令？
8. 下一步应该执行哪个章节？
```

---

# 18. 一句话总结

第二阶段优化的核心目标是：

```text
最终字段能导出
字段能动态配置
类目ID来自类目树
包装清单VID能导入
标题和生图Prompt完整
AI输出能绑定到字段
精细化和轻量裂变能真正使用
会员、用量、UI、导出能形成闭环
```

Codex 执行方式：

```text
一个MD
多个章节
每次只执行一个章节
每章执行后测试
测试通过再进入下一章
```
