
# 24 个人电商版商品处理与导出工作流重设计

> 目标用户：个人跨境电商卖家  
> 产品定位：本地桌面端“商品采集 → 表格查看 → AI处理 → 产品精细化/裂变 → 导出平台表格”的个人电商工具。  
> 核心原则：页面少、表格清楚、操作直接、图片可预览、AI生成可控、最终字段能准确导出到模板。

---

## 1. 产品重新定位

当前系统功能很多，容易变成复杂 ERP：

```text
页面很多
入口很多
功能很多
用户一进来不知道先看哪里
```

这个产品第一版应该服务个人电商卖家，不做复杂团队后台，不做大屏，不做复杂图表。

用户真正需要的是：

```text
1. 我采集了哪些商品？
2. 哪些商品可以处理？
3. 我要对某个商品做精细化上架。
4. 我要对某个商品做轻量裂变。
5. 我要针对主图、SKU图、详情图、尺寸图做AI生成。
6. 我要检查字段是否完整。
7. 我要导出平台表格。
```

所以产品第一版应该是：

```text
表格驱动的个人电商 AI 上架与导出工具
```

---

## 2. 主导航设计

左侧导航只保留：

```text
1. 原始数据
2. 产品精细化
3. 产品裂变
4. 图片处理
5. 导出表格
6. 设置
```

设置里放：

```text
模型设置
Prompt设置
类目树管理
包装清单管理
导出字段配置
会员与额度
```

不要把这些设置类功能放在主流程页面里。

---

## 3. 页面关系总览

主流程：

```text
原始数据表
→ 点击某个商品
→ 选择【产品精细化】或【产品裂变】
→ 在处理页查看标题、SKU、图片、尺寸、导出字段
→ 针对性生成主图/SKU图/详情图/尺寸图
→ 检查字段完整度
→ 加入导出表格
→ 导出 Excel
```

数据闭环：

```text
RawProduct 原始商品
→ ProductDNA AI识别
→ CategoryMatch 类目匹配
→ ListingProduct 标准上架商品
→ ListingSKU SKU行
→ ProductImage 图片资源
→ PackageItem 包装清单
→ ExportFieldConfig 字段映射
→ Excel导出
```

---

## 4. 表格组件库选择

第一版统一使用：

```text
Ant Design Table
```

配套使用：

```text
Ant Design Image
Ant Design Drawer
Ant Design Modal
Ant Design Tag
Ant Design Button
Ant Design Dropdown
Ant Design Popconfirm
Ant Design Space
```

原因：

```text
开箱即用
适合中文后台和电商工具
图片列容易做
行内操作容易做
批量选择容易做
状态标签容易做
详情抽屉容易做
分页、筛选、排序都有
React + TypeScript 支持成熟
开发速度快
```

第一版暂时不引入：

```text
AG Grid
TanStack Table
MUI Data Grid
```

---

## 5. 通用组件设计

建议新增：

```text
frontend/src/components/table/
  ProductImageCell.tsx
  ProductStatusTag.tsx
  ProductActionCell.tsx
  FieldCompletenessCell.tsx
  AiCostHint.tsx
  TableToolbar.tsx
  ImagePreviewModal.tsx
  ProductDetailDrawer.tsx
  ImageGenerationDrawer.tsx
  ImageTypeSelector.tsx
  PromptPreviewBox.tsx
  GeneratedImagePreview.tsx
  ApplyImageUsagePanel.tsx
  ExportErrorDrawer.tsx
  ExportPreviewModal.tsx
```

### 5.1 ProductImageCell

用于所有表格图片列。

功能：

```text
显示缩略图
点击预览大图
显示图片数量
显示图片来源：原图 / AI图 / 四宫格切图
加载失败显示占位图
```

### 5.2 ProductStatusTag

统一显示状态：

```text
未处理
已识别
已精细化
已裂变
待修复
可导出
导出失败
已导出
```

### 5.3 ProductActionCell

表格操作列不要堆太多按钮。

默认显示：

```text
查看
精细化
裂变
更多
```

更多菜单：

```text
AI识别
AI修复
生成图片
导出预览
删除
```

### 5.4 FieldCompletenessCell

展示字段完整度：

```text
80%
缺3项
```

点击后展示缺失字段：

```text
缺类目ID
缺英文标题
缺主图
缺SKU预览图
缺重量
缺包装清单
```

每项支持：

```text
AI修复
手动填写
忽略
```

### 5.5 AiCostHint

所有 AI 按钮都显示预计消耗：

```text
生成标题：文本AI 1次
生成主图：生图 1次
生成四宫格：生图 1次，可切4张
SKU图：每个SKU生图 1次
```

---

## 6. 页面一：原始数据表

### 6.1 页面作用

原始数据表用于查看采集插件同步回来的商品。

这个页面只做四件事：

```text
展示原始商品
查看采集详情
删除不需要的商品
进入产品精细化或产品裂变
```

### 6.2 表格字段

```text
勾选框
商品主图
原始标题
来源平台
采集时间
原始价格
SKU数量
图片数量
采集状态
AI识别状态
操作
```

示例：

| 选择 | 主图 | 原始标题 | 来源 | 价格 | SKU | 图片 | 状态 | 操作 |
|---|---|---|---|---:|---:|---:|---|---|
| □ | 图片 | Silicone Air Fryer Liner | 1688 | 3.8 | 6 | 8 | 未处理 | 查看 / 精细化 / 裂变 / 删除 |

### 6.3 行操作

每一行只展示：

```text
查看
产品精细化
产品裂变
删除
```

查看打开右侧 Drawer：

```text
原始页面截图
原始主图
原始轮播图
原始标题
原始SKU
原始价格
原始描述
来源链接
```

### 6.4 批量操作

第一版保留：

```text
批量删除
批量AI识别
```

后续再加：

```text
批量精细化
批量裂变候选
```

### 6.5 原始商品状态

```text
未处理
已识别
已精细化
已裂变
已导出
处理失败
```

---

## 7. 页面二：产品精细化处理页

### 7.1 页面作用

产品精细化针对单个商品。

目标：

```text
一个原始商品
→ 一个高质量可上架商品
```

它不是裂变，不生成多个商品。

### 7.2 页面布局

建议三栏布局：

```text
左侧：原始商品信息
中间：AI生成字段
右侧：图片处理区
```

### 7.3 左侧：原始商品信息

```text
原始标题
来源链接
原始价格
原始SKU
原始主图
原始轮播图
页面截图
原始描述
```

### 7.4 中间：AI生成字段

按 Tab 分组，避免页面混乱。

```text
基础信息
标题描述
SKU价格
导出字段
```

字段：

```text
类目ID
类目路径
中文标题
英文标题
产品描述
卖点
SKU规格
申报价
建议售价
重量
长宽高
包装清单
字段完整度
```

每个字段支持：

```text
重新生成
手动编辑
锁定
```

### 7.5 右侧：图片处理区

展示：

```text
主图
轮播图
SKU图
详情图
尺寸图
包装清单图
四宫格图
```

每张图都可点击预览。

### 7.6 主操作按钮

页面顶部保留少量主按钮：

```text
一键精细化
生成四宫格
AI修复
保存到上架池
```

高级操作放字段旁边：

```text
重新生成标题
重新生成英文标题
重新生成描述
整理SKU
生成图片Prompt
```

---

## 8. 页面三：产品裂变处理页

### 8.1 页面作用

产品裂变基于一个原始商品或精细化商品，生成多个轻量变体商品。

默认：

```text
先生成 3-5 个裂变候选
用户勾选后再生成正式裂变商品
```

### 8.2 裂变不是深度重做

轻量裂变只改少量字段：

```text
标题
主图方向
SKU数量
SKU颜色
场景定位
套装定位
价格
```

默认继承：

```text
类目ID
材质
来源链接
基础描述
基础SKU结构
```

### 8.3 页面布局

```text
上半部分：父商品信息
下半部分：裂变候选表
```

父商品信息：

```text
父商品主图
父商品标题
类目ID
SKU数量
当前图片
当前价格
来源链接
```

### 8.4 裂变候选表

字段：

```text
勾选框
裂变名称
裂变类型
差异点
标题方向
主图方向
SKU变化
是否需要新图
是否可复用四宫格
预计AI消耗
风险提示
操作
```

示例：

| 选择 | 裂变名称 | 类型 | 差异点 | 需要新图 | 操作 |
|---|---|---|---|---|---|
| □ | 2件装厨房款 | 数量裂变 | 2PCS | 是 | 查看 / 编辑 |
| □ | 烘焙场景款 | 场景裂变 | 烘焙使用场景 | 可复用四宫格 | 查看 / 编辑 |
| □ | 基础白底款 | 标题裂变 | 关键词不同 | 否 | 查看 / 编辑 |

### 8.5 裂变流程

```text
进入产品裂变页
→ 点击生成裂变候选
→ 用户勾选候选
→ 点击生成裂变商品
→ 系统生成裂变商品表
→ 用户检查标题、SKU、主图
→ 保存到上架池
```

### 8.6 裂变商品表

字段：

```text
主图
裂变标题
英文标题
裂变类型
SKU变化
价格变化
图片来源
字段完整度
状态
操作
```

操作：

```text
查看
编辑
重新生成标题
重新生成主图Prompt
选择图片
AI修复
加入上架池
删除
```

---

## 9. 页面四：图片处理页

### 9.1 页面作用

图片处理页不是复杂中心，而是集中管理图片任务。

常规图片生成从商品表格触发。

图片处理页用于：

```text
查看所有图片任务
查看Prompt
重新生成失败图片
分配图片用途
批量下载图片
```

### 9.2 图片类型

```text
主图
轮播图
SKU图
详情图
尺寸图
包装清单图
四宫格图
```

### 9.3 图片处理表

字段：

```text
图片预览
图片类型
来源
Prompt
生成模型
用途
状态
操作
```

操作：

```text
查看大图
生成Prompt
AI生成
重新生成
设为主图
加入轮播图
设为SKU图
下载
删除
```

---

## 10. 表格驱动 AI 图片生成

### 10.1 核心结论

后续所有图片相关 AI 操作都围绕商品表格进行。

流程：

```text
商品表格
→ 选择商品
→ 选择图片类型
→ 生成Prompt
→ AI生成图片
→ 图片预览
→ 设置用途
→ 写回商品字段
```

包括：

```text
主图生成
SKU图生成
详情图生成
尺寸图生成
轮播图生成
包装清单图生成
四宫格生成
```

### 10.2 表格图片状态列

商品表格增加：

```text
主图状态
SKU图状态
详情图状态
尺寸图状态
轮播图数量
图片完整度
图片AI操作
```

示例：

| 商品 | 主图 | SKU图 | 详情图 | 尺寸图 | 操作 |
|---|---|---|---|---|---|
| 空气炸锅垫 | 已有 | 缺失 | 已有 | 缺失 | 生成图片 |

### 10.3 AI图片生成面板

从表格行点击“生成图片”打开 Drawer 或 Modal。

内容：

```text
当前商品信息
当前商品主图
当前SKU列表
图片类型选择
Prompt预览
生成模型选择
预计消耗
生成按钮
生成结果预览
应用到商品按钮
```

### 10.4 用户选择图片类型

用户勾选要生成的类型：

```text
□ 主图
□ 轮播图
□ SKU图
□ 详情图
□ 尺寸图
□ 包装清单图
□ 四宫格图
```

显示消耗：

```text
主图：生图1次
SKU图：每个SKU生图1次
详情图：生图1次
尺寸图：生图1次
四宫格：生图1次，可切4张
```

不能默认全部生成。

---

## 11. 主图、SKU图、详情图、尺寸图生成规则

### 11.1 主图

入口：

```text
产品精细化表
裂变商品表
图片处理表
商品详情页
```

操作：

```text
主图缺失 → 生成主图
主图不满意 → 重新生成主图
已有四宫格 → 从四宫格切图中选择主图
```

写回字段：

```text
product_images.image_type = main
listing_products.main_image_id
导出字段：产品素材图 / 产品轮播图
```

### 11.2 SKU图

SKU区域必须也是 Table：

```text
SKU编码
规格1
规格2
颜色
数量
价格
库存
预览图
操作
```

每个 SKU 行操作：

```text
生成SKU图
重新生成SKU图
选择已有图片
查看大图
```

SKU图要求：

```text
只展示当前SKU
颜色必须正确
数量必须正确
不展示其他SKU
不加Logo
不加文字
```

写回字段：

```text
skus.preview_image
product_images.image_type = sku
product_images.sku_id = 当前SKU
导出字段：预览图
```

### 11.3 详情图

详情图类型：

```text
功能卖点图
使用场景图
材质展示图
清洁/使用方法图
包装展示图
```

写回字段：

```text
product_images.image_type = detail
product_images.sort_order
listing_products.detail_images_json
```

### 11.4 尺寸图

尺寸图不要让生图模型直接生成文字和数字。

正确方式：

```text
AI生成无文字尺寸图底图
系统本地用 Canvas/Pillow 叠加尺寸线和尺寸文字
```

操作：

```text
生成尺寸图底图
编辑尺寸参数
本地叠加尺寸标注
预览尺寸图
应用尺寸图
```

写回字段：

```text
product_images.image_type = size
skus.length_cm
skus.width_cm
skus.height_cm
导出字段：长 / 宽 / 高
```

### 11.5 四宫格

四宫格是省生图成本的核心。

入口：

```text
商品表格操作列 → 生成四宫格
```

生成前选择用途：

```text
当前商品轮播图
裂变商品主图
```

切成4张后，每张图可以：

```text
设为主图
设为轮播图
设为SKU图
分配给裂变商品
设为详情图
删除
```

---

## 12. 页面五：导出表格页

### 12.1 页面作用

导出表格页用于把已经处理好的商品导出为平台模板。

导出不是“最后随便生成 Excel”，而是要把以下数据关联起来：

```text
原始采集数据
AI识别结果
类目树匹配结果
AI标题
AI图片
SKU
尺寸重量
包装清单
货源链接
最终模板字段
```

### 12.2 导出商品表字段

```text
勾选框
商品主图
商品标题
类目ID
SKU数量
图片完整度
字段完整度
错误数量
导出状态
操作
```

操作：

```text
导出预览
查看错误
AI修复字段
手动编辑
导出
```

---

## 13. 导出字段和系统字段关系

### 13.1 导出必须经过四层

```text
第一层：RawProduct 原始采集字段
第二层：ProductDNA AI识别字段
第三层：ListingProduct / ListingSKU / ProductImage 标准上架字段
第四层：ExportFieldConfig 模板导出字段
```

完整链路：

```text
采集插件数据
→ RawProduct
→ AI识别 ProductDNA
→ 类目树匹配 CategoryMatch
→ 精细化/裂变生成 ListingProduct
→ SKU整理 ListingSKU
→ 图片生成 ProductImage
→ 包装清单匹配 PackageItem
→ ExportFieldConfig字段映射
→ 导出Excel
```

### 13.2 RawProduct 原始商品

用途：

```text
保留原始证据
展示在原始数据表
给AI识别使用
给导出货源链接使用
```

字段：

```text
source_platform
source_url
raw_title
raw_price
raw_images_json
raw_skus_json
raw_description
raw_attributes_json
page_screenshot_path
```

### 13.3 ProductDNA AI识别结果

用途：

```text
类目匹配
标题生成
图片Prompt生成
SKU整理
描述生成
包装清单匹配
```

字段：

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

### 13.4 CategoryMatch 类目匹配结果

类目ID必须来自模板里的“类目ID”sheet。

字段：

```text
category_id
category_path
category_name
confidence
matched_keywords
need_manual_review
```

用途：

```text
导出字段：类目ID
前端展示：类目路径
AI生成：标题和图片Prompt参考类目
```

### 13.5 ListingProduct 标准上架商品

精细化商品和裂变商品都写入这个结构。

字段：

```text
raw_product_id
parent_listing_id
mode
platform
category_id
category_path
spu_code
main_sku_code
product_title_cn
product_title_en
product_description
delivery_time
origin_place
external_product_url
carousel_image_urls
material_image_urls
is_customized
sensitive_flag
sensitive_values
package_list_json
field_completeness
export_status
```

mode：

```text
fine_operation
light_mutation
```

### 13.6 ListingSKU 标准SKU

每个 SKU 最终导出一行。

字段：

```text
listing_product_id
platform_sku
spec_name_1
spec_value_1
spec_name_2
spec_value_2
preview_image_url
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
package_list_name
package_list_quantity
```

### 13.7 ProductImage 商品图片

AI生成图片、原始图片、四宫格切图都进入这里。

字段：

```text
listing_product_id
sku_id
image_type
image_url
local_path
source_type
prompt
grid_id
grid_position
usage
selected
sort_order
```

image_type：

```text
main
carousel
material
sku
detail
size
package
four_grid
```

### 13.8 PackageItem 包装清单库

来自模板里的“包装清单”sheet。

字段：

```text
platform
template_code
vid
unit
name
keywords_json
enabled
```

用途：

```text
导出字段：包装清单
导出字段：包装清单数量
```

---

## 14. 类目树和包装清单导入

### 14.1 类目ID来源

模板中有：

```text
Sheet：类目ID
字段：类目ID、类目树
```

示例：

```text
类目ID：4
类目树：CD和黑胶唱片>电子音乐、DJ舞曲>氛围音乐
```

### 14.2 categories 表

```text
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
```

### 14.3 类目路径解析

```text
厨房用品>厨房小工具>空气炸锅配件
```

拆成：

```text
level_1 = 厨房用品
level_2 = 厨房小工具
level_3 = 空气炸锅配件
category_name = 空气炸锅配件
```

### 14.4 类目匹配规则

AI不能直接生成类目ID。

正确流程：

```text
ProductDNA生成category_keywords
→ 本地categories搜索Top10候选
→ AI只能从Top10候选中选择
→ 返回category_id和category_path
→ 低置信度人工确认
```

如果没有类目ID：

```text
导出前校验失败
提示：缺少类目ID
操作：重新匹配类目 / 手动选择类目
```

### 14.5 包装清单来源

模板中有：

```text
Sheet：包装清单
字段：Vid、单位、名称
```

示例：

```text
Vid：222159
单位：件
名称：宠物玩具
```

### 14.6 包装清单匹配

根据以下信息匹配包装清单：

```text
ProductDNA.product_type
ProductDNA.category_keywords
ListingProduct.product_title_cn
SKU.spec_value
用户手动选择
```

最终导出：

```text
Excel字段：包装清单
来源：listing_skus.package_list_vid 或 package_items.vid
```

```text
Excel字段：包装清单数量
来源：listing_skus.package_list_quantity
```

如果匹配不到：

```text
导出前校验提示
允许用户手动选择包装清单VID
```

---

## 15. Temu非服饰模板字段映射

### 15.1 SPU级字段

| 模板字段 | 系统字段 | 来源 |
|---|---|---|
| 类目ID | category_match.category_id | 类目树匹配 |
| * 主编号 | listing.spu_code | 系统生成 |
| *产品标题 | listing.product_title_cn | AI标题生成 |
| *英文标题 | listing.product_title_en | AI英文标题生成 |
| 产品描述 | listing.product_description | AI描述生成 |
| *承诺发货时效 | settings.delivery_time | 用户默认设置 |
| 主货号 | listing.main_sku_code | 系统生成/用户编辑 |
| *产地 | settings.origin_place | 用户默认设置 |
| 站外产品链接 | raw.source_url | 采集数据 |
| * 产品轮播图 | images.carousel_image_urls | 主图/轮播图 |
| * 产品素材图 | images.material_image_urls | 主图/素材图 |
| *定制品 | listing.is_customized | 默认否 |
| * 是否敏感属性 | listing.sensitive_flag | AI识别/用户确认 |
| 敏感属性值 | listing.sensitive_values | AI识别/用户确认 |
| 主图视频 | listing.main_video_url | 可选 |
| 产品说明书 | listing.manual_url | 可选 |
| 货源链接 | raw.source_url | 采集数据 |

### 15.2 SKU级字段

| 模板字段 | 系统字段 | 来源 |
|---|---|---|
| * 规格名称1 | sku.spec_name_1 | AI整理SKU |
| * 规格属性值1 | sku.spec_value_1 | AI整理SKU |
| * 规格名称2 | sku.spec_name_2 | AI整理SKU |
| * 规格属性值2 | sku.spec_value_2 | AI整理SKU |
| * 预览图 | sku.preview_image_url | SKU图 |
| * 申报价（CNY） | sku.declare_price_cny | 利润/价格计算 |
| 建议售价（CNY） | sku.suggested_price_cny | 利润/价格计算 |
| * 长（cm） | sku.length_cm | AI识别/用户填写 |
| * 宽（cm） | sku.width_cm | AI识别/用户填写 |
| * 高（cm） | sku.height_cm | AI识别/用户填写 |
| * 重量（g） | sku.weight_g | AI识别/用户填写 |
| 库存 | sku.stock | 默认/用户填写 |
| 平台SKU | sku.platform_sku | 系统生成 |
| 产品编码类型 | sku.product_code_type | 可选 |
| 产品编码 | sku.product_code | 可选 |
| SKU分类类型 | sku.sku_class_type | 可选 |
| SKU分类数量 | sku.sku_class_quantity | 可选 |
| SKU分类单位 | sku.sku_class_unit | 可选 |
| 是否独立包装 | sku.is_independent_package | 用户设置 |
| 包装清单 | sku.package_list_vid | 包装清单匹配 |
| 包装清单数量 | sku.package_list_quantity | SKU数量/用户设置 |

---

## 16. 导出行生成规则

### 16.1 一个商品多个SKU

一个 ListingProduct 有多个 ListingSKU 时：

```text
一个 ListingProduct
→ 多个 ListingSKU
→ Excel 多行
```

每一行：

```text
SPU级字段重复写入
SKU级字段按当前SKU写入
图片字段按商品或SKU写入
```

### 16.2 精细化商品导出

```text
RawProduct
→ ListingProduct(mode=fine_operation)
→ ListingSKU
→ ProductImage
→ ExportRows
```

### 16.3 裂变商品导出

```text
RawProduct 或 父ListingProduct
→ ListingProduct(mode=light_mutation, parent_listing_id=xxx)
→ ListingSKU
→ ProductImage
→ ExportRows
```

裂变商品必须有独立：

```text
spu_code
product_title_cn
product_title_en
main_image
platform_sku
```

可以继承：

```text
category_id
category_path
material
origin_place
delivery_time
source_url
```

---

## 17. export_field_configs 动态配置

为了后续动态配置导出字段，新增：

```text
export_field_configs
```

字段：

```text
id
platform
template_code
field_key
field_label
source_scope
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
  "field_key": "product_title_cn",
  "field_label": "*产品标题",
  "source_scope": "listing",
  "source_path": "listing.product_title_cn",
  "data_type": "text",
  "required": true,
  "transform_rule": "trim|max_length:200",
  "validator_rule": "not_empty",
  "display_order": 4,
  "enabled": true
}
```

---

## 18. source_path 规则

支持：

```text
raw.source_url
raw.raw_title
analysis.product_dna.material
category.category_id
category.category_path
listing.spu_code
listing.product_title_cn
listing.product_title_en
listing.product_description
listing.delivery_time
listing.origin_place
images.carousel_urls
images.material_urls
sku.spec_name_1
sku.spec_value_1
sku.spec_name_2
sku.spec_value_2
sku.preview_image_url
sku.declare_price_cny
sku.suggested_price_cny
sku.length_cm
sku.width_cm
sku.height_cm
sku.weight_g
sku.stock
sku.platform_sku
sku.package_list_vid
sku.package_list_quantity
settings.delivery_time
settings.origin_place
```

---

## 19. transform_rule 和 validator_rule

### 19.1 transform_rule

```text
trim
join_lines
join_comma
round_2
round_int
url_lines_max_10
default_if_empty:否
map_bool_yes_no
max_length:200
```

### 19.2 validator_rule

```text
not_empty
number_min:0
integer_min:1
url_required
max_images:10
must_exist_in_category_tree
required_if:sensitive_flag=是
required_if:sku_class_type=组合装
required_if:is_independent_package=是
```

---

## 20. 导出前校验

导出前必须检查：

```text
类目ID是否存在
标题是否存在
英文标题是否存在
主编号是否存在
主图/轮播图是否存在
SKU规格是否完整
SKU预览图是否存在
申报价是否存在
长宽高重量是否存在
包装清单是否存在
货源链接是否存在
敏感属性字段是否完整
```

如果缺失：

```text
不允许直接导出
在导出表格页显示错误
允许用户点击AI修复或手动填写
```

---

## 21. 导出错误定位

点击错误数量，展示：

```text
商品ID
SKU ID
模板字段
系统字段
错误原因
修复方式
```

示例：

| 模板字段 | 错误原因 | 修复方式 |
|---|---|---|
| 类目ID | 缺失 | 重新匹配类目 |
| *英文标题 | 缺失 | AI生成英文标题 |
| *预览图 | SKU图缺失 | 生成SKU图 |
| *重量（g） | 缺失 | 手动填写/AI估算 |
| 包装清单 | 缺失 | 匹配包装清单 |

---

## 22. AI修复和导出的关系

AI修复不能泛泛地“重新生成整个商品”。

应该按字段修复：

```text
缺标题 → 调标题Prompt
缺英文标题 → 调英文标题Prompt
缺类目ID → 重新类目匹配
缺主图 → 生成主图/选择四宫格切图
缺SKU图 → 针对当前SKU生成SKU图
缺尺寸 → AI估算或用户填写
缺包装清单 → 从包装清单库匹配
```

修复后写回对应字段，再重新校验。

---

## 23. 第一版真正要做的范围

优先做：

```text
原始数据表
查看详情
删除
产品精细化入口
产品裂变入口
精细化商品表
裂变候选表
裂变商品表
图片预览
SKU表
针对性图片AI生成入口
导出表格页
导出字段校验
导出错误定位
类目树和包装清单关联
```

先不做：

```text
复杂首页统计
复杂团队协作
复杂会员后台
复杂图表
复杂运营分析
超大数据虚拟滚动
Excel级复杂单元格编辑
```

---

## 24. 给 Codex 的执行话术

```text
请新建或覆盖 docs/24_PERSONAL_ECOMMERCE_TABLE_EXPORT_WORKFLOW.md。

目标：
重新设计个人电商版前端工作流，把商品处理和最终导出统一成表格驱动流程。

核心要求：
1. 产品是个人电商卖家使用，不是复杂ERP。
2. 首页默认进入原始数据表。
3. 第一版统一使用 Ant Design Table。
4. 主导航只保留：
   - 原始数据
   - 产品精细化
   - 产品裂变
   - 图片处理
   - 导出表格
   - 设置
5. 原始数据表展示采集商品，每行提供：
   - 查看
   - 产品精细化
   - 产品裂变
   - 删除
6. 产品精细化页围绕单个商品：
   - 原始信息
   - AI标题
   - SKU Table
   - 价格
   - 主图
   - 轮播图
   - SKU图
   - 详情图
   - 尺寸图
   - 导出字段
7. 产品裂变页先生成裂变候选，再由用户勾选生成正式裂变商品。
8. 表格中增加图片状态列：
   - 主图状态
   - SKU图状态
   - 详情图状态
   - 尺寸图状态
   - 轮播图数量
   - 图片完整度
9. 所有图片都可以点击预览。
10. 主图、SKU图、详情图、尺寸图、轮播图、包装清单图都从表格触发AI生成。
11. 所有AI生成动作必须用户选择类型并确认，不允许自动全部生成。
12. SKU区域也必须用Table展示，并支持每个SKU行内生成SKU图、尺寸图。
13. 导出表格页要显示：
   - 商品主图
   - 商品标题
   - 类目ID
   - SKU数量
   - 图片完整度
   - 字段完整度
   - 错误数量
   - 导出状态
14. 导出字段必须和系统字段关联：
   - RawProduct
   - ProductDNA
   - CategoryMatch
   - ListingProduct
   - ListingSKU
   - ProductImage
   - PackageItem
   - ExportFieldConfig
15. 类目ID必须来自模板“类目ID”sheet导入后的类目树。
16. 包装清单必须来自模板“包装清单”sheet导入后的 package_items。
17. 一个 ListingProduct 多个 SKU 时，每个SKU导出一行，SPU字段重复写入。
18. 精细化商品和裂变商品都必须能导出。
19. 导出前必须做字段完整性校验。
20. 导出错误要能定位到商品、SKU、模板字段、系统字段、错误原因、修复方式。
21. 缺失字段支持AI修复：
   - 类目ID
   - 标题
   - 英文标题
   - 主图
   - SKU图
   - 尺寸重量
   - 包装清单
22. 不要做复杂统计大屏，不要做团队后台，不要做复杂图表。
23. 使用现有 mock 数据和现有 API，先把前端流程和导出关系做清楚。

需要新增或优化组件：
- ProductImageCell
- ProductStatusTag
- ProductActionCell
- FieldCompletenessCell
- AiCostHint
- ImagePreviewModal
- ProductDetailDrawer
- ImageGenerationDrawer
- ImageTypeSelector
- PromptPreviewBox
- GeneratedImagePreview
- ApplyImageUsagePanel
- ExportErrorDrawer
- ExportPreviewModal

完成后输出：
- 修改了哪些页面
- 新增了哪些组件
- 每个表格展示哪些列
- 用户如何从原始数据走到精细化/裂变/导出
- 用户如何从表格触发AI生成主图/SKU图/详情图/尺寸图
- 导出字段如何和系统字段关联
- 类目ID和包装清单如何关联
- 导出错误如何展示和修复
- 运行命令和测试结果
```

---

## 25. 一句话总结

这个产品第一版应该是：

```text
个人电商卖家使用的表格驱动式 AI 上架与导出工具
```

核心体验：

```text
原始数据表
→ 点一行商品
→ 选择产品精细化或产品裂变
→ 表格里查看图片/SKU/字段状态
→ 针对性生成标题/主图/SKU图/详情图/尺寸图
→ 检查导出字段完整度
→ 类目ID和包装清单正确关联
→ 导出平台Excel
```

最终重点：

```text
前端表格看得清
AI生成操作可控
字段关系能闭环
Excel导出能对上模板
```
