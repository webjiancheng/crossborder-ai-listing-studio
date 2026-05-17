# 22 完整功能阶段规划：UI、会员、导出、真实AI模型、真实生图

> 这个文件用于补充 `docs/00_MASTER_SPEC.md` 和 `docs/20_DEVELOPMENT_ROADMAP.md`。  
> 目标：提前把后续完整商业化功能写进规划里，但要求 Codex 按阶段开发，不能第一轮全部实现。

---

## 1. 总原则

本项目后续必须支持完整商业化功能，包括：

```text
UI界面
会员系统
导出系统
真实AI模型调用
真实生图模型调用
多平台模板
多模型配置
用量统计
团队共享
```

但是开发时必须分阶段。

第一阶段不能直接实现所有功能。

正确方式：

```text
先做骨架和抽象接口
再做 mock 流程
再接真实模型
再接真实生图
再完善 UI
再做会员限制
再做导出模板
```

---

## 2. 功能分阶段

### 阶段一：项目骨架

目标：项目能启动，目录清晰。

包含：

```text
FastAPI 后端
React + TypeScript 前端
Electron 桌面壳
SQLite 数据库
基础目录结构
AGENTS.md
docs 规范
```

不做：

```text
真实AI
真实生图
真实导出
真实会员支付
复杂UI
```

---

### 阶段二：数据库与基础模型

目标：所有核心数据能落库。

包含：

```text
原始商品
商品识别结果
类目匹配结果
上架商品
SKU
图片
四宫格
裂变候选
提示词模板
模型供应商
会员套餐
用量记录
导出任务
AI调用日志
```

---

### 阶段三：Mock AI 主流程

目标：完整业务链路先跑通，但不接真实 AI。

包含：

```text
Mock 商品识别
Mock 类目匹配
Mock 精细化优化
Mock 轻量裂变
Mock 图片策略
Mock 四宫格提示词
Mock SKU整理
Mock 导出字段校验
```

这样可以先验证：

```text
采集商品
→ ProductDNA
→ 类目匹配
→ 精细化优化
→ 轻量裂变
→ 四宫格
→ 上架池
→ 导出
```

是否跑得通。

---

## 3. UI 功能规划

### 3.1 UI 目标

UI 要服务两个核心流程：

```text
采集产品精细化优化
采集产品轻量裂变
```

### 3.2 页面列表

```text
1. 工作台首页
2. 原始暂存表
3. 商品详情页
4. AI精细化优化页
5. 轻量裂变页
6. 四宫格图片页
7. 上架池
8. 导出中心
9. 模型设置
10. 提示词设置
11. 会员与用量
12. 系统设置
```

### 3.3 工作台首页

显示：

```text
今日采集数量
待AI识别商品
待精细化优化商品
待轻量裂变商品
待导出商品
AI调用次数
生图次数
会员额度
失败任务
```

快捷入口：

```text
导入采集商品
批量AI识别
批量精细化优化
批量轻量裂变
批量生成四宫格
批量导出
```

### 3.4 原始暂存表

字段：

```text
商品ID
来源平台
商品链接
原始标题
原始价格
原始主图
采集时间
AI识别状态
类目匹配状态
优化状态
裂变状态
导出状态
```

按钮：

```text
AI识别
匹配类目
精细化优化
轻量裂变
查看详情
删除
加入上架池
```

### 3.5 商品详情页

布局：

```text
左侧：原始证据
中间：AI生成字段
右侧：图片预览
底部：SKU、价格、校验结果
```

左侧显示：

```text
页面截图
原始标题
原始SKU
原始价格
原始描述
原始图片
货源链接
```

中间显示：

```text
ProductDNA
类目ID
中文标题
英文标题
卖点
描述
包装清单
图片提示词
```

右侧显示：

```text
四宫格原图
切分图
主图
轮播图
SKU图
```

### 3.6 轻量裂变页

功能：

```text
生成裂变候选
用户勾选候选
展示继承字段
展示变化字段
展示是否需要生图
展示预计API消耗
生成裂变商品
```

裂变候选表字段：

```text
选择
裂变名称
裂变类型
差异点
变化字段
继承字段
是否需要图片AI
是否可复用四宫格
预计文本AI次数
预计生图次数
推荐分
风险提示
```

### 3.7 四宫格图片页

功能：

```text
生成四宫格提示词
调用生图模型
展示四宫格原图
一键切分4张
分配为主图/轮播图/SKU图
分配给轻量裂变商品
重新生成
下载图片
```

### 3.8 会员与用量页

显示：

```text
当前套餐
到期时间
今日采集数量
今日文本AI调用
今日视觉AI调用
今日生图调用
今日导出次数
轻量裂变数量
剩余额度
升级入口
```

---

## 4. 会员系统规划

### 4.1 会员等级

```text
free
basic
pro
team
private
```

### 4.2 权限维度

```text
每日采集数量
每日文本AI调用
每日视觉AI调用
每日生图调用
每日导出次数
轻量裂变数量
深度裂变权限
自定义Prompt权限
自定义模型API权限
本地模型权限
批量任务权限
团队共享权限
导出模板管理权限
```

### 4.3 套餐建议

#### 免费版

```text
每日采集：20
每日文本AI：50
每日视觉AI：10
每日生图：5
每日导出：3
轻量裂变：最多2个
不支持深度裂变
不支持团队共享
```

#### 基础版

```text
每日采集：200
每日文本AI：500
每日视觉AI：100
每日生图：50
每日导出：20
轻量裂变：最多5个
支持用户自己填API Key
支持Temu/SHEIN模板
```

#### 专业版

```text
批量处理
自定义Prompt
自定义模型API
Ollama本地模型
ComfyUI本地生图
深度裂变
批量导出
多平台模板
```

#### 团队版

```text
多成员
角色权限
团队共享Prompt
团队共享模型配置
团队共享模板
用量分配
操作日志
```

#### 私有部署版

```text
本地授权
离线运行
自定义品牌
自定义平台模板
私有数据库
企业级部署
```

### 4.4 会员服务

必须统一通过：

```text
MembershipService
FeatureGate
UsageLimiter
```

不要在业务代码里到处写：

```text
if user.plan == "pro"
```

---

## 5. 导出系统规划

### 5.1 目标

支持：

```text
Temu非服饰模板
Temu服饰模板
SHEIN模板
自定义Excel模板
后续Amazon/TikTok模板
```

### 5.2 导出流程

```text
选择上架商品
→ 选择平台
→ 选择模板
→ 字段映射
→ 必填字段校验
→ 生成Excel
→ 保存导出记录
→ 下载文件
```

### 5.3 导出字段来源

```text
类目ID ← CategoryMatch
产品标题 ← ListingProduct.title_cn
英文标题 ← ListingProduct.title_en
产品描述 ← ListingProduct.description
轮播图 ← ProductImages
SKU规格 ← Skus
申报价 ← Skus.declare_price
建议售价 ← Skus.suggested_price
库存 ← Skus.stock
包装清单 ← ListingProduct.package_list / Sku.package_list
货源链接 ← RawProduct.source_url
```

### 5.4 导出前校验

必须检查：

```text
类目ID是否存在
标题是否存在
主图是否存在
轮播图是否满足平台要求
SKU是否完整
价格是否完整
库存是否完整
包装清单是否完整
货源链接是否存在
是否有低置信度类目
是否有风险词
```

### 5.5 导出模板不能写死

必须通过配置映射：

```json
{
  "platform": "temu",
  "template_name": "non_apparel",
  "field_mapping": [
    {
      "template_column": "类目ID",
      "source_path": "listing.category_id",
      "required": true
    }
  ]
}
```

---

## 6. 真实AI模型规划

### 6.1 不要写死模型

系统必须通过 ModelProviderAdapter 调用模型。

模型类型：

```text
text_model
vision_model
image_model
embedding_model
```

### 6.2 支持的模型供应商

后续支持：

```text
豆包
OpenAI
Gemini
通义千问
智谱
Groq
OpenRouter
Ollama
```

### 6.3 真实AI接入顺序

不要一开始就全部接。

推荐顺序：

```text
1. MockProvider
2. OllamaProvider
3. GeminiProvider
4. GroqProvider
5. OpenRouterProvider
6. DoubaoProvider
7. OpenAIProvider
```

### 6.4 任务路由

不同任务可以使用不同模型：

```json
{
  "product_dna": {
    "preferred": "gemini",
    "fallback": ["ollama", "groq"]
  },
  "title_generation": {
    "preferred": "groq",
    "fallback": ["ollama"]
  },
  "category_match": {
    "preferred": "ollama_embedding",
    "fallback": ["gemini"]
  },
  "fine_operation": {
    "preferred": "doubao",
    "fallback": ["gemini", "groq"]
  }
}
```

### 6.5 模型设置页

用户可以配置：

```text
API Key
Base URL
模型名称
模型类型
是否启用
是否免费
是否本地
是否支持视觉
是否支持生图
是否支持embedding
默认任务路由
```

### 6.6 AI调用日志

每次调用记录：

```text
任务类型
模型供应商
模型名称
提示词版本
输入JSON
输出JSON
token消耗
图片消耗
费用估算
调用状态
错误信息
```

---

## 7. 真实生图规划

### 7.1 支持的生图方式

```text
豆包生图
Gemini Image
OpenAI Image
ComfyUI
Stable Diffusion WebUI
Flux本地
```

### 7.2 生图任务

```text
主图
四宫格
轮播图
SKU图
尺寸图
详情图
包装图
```

### 7.3 第一阶段策略

真实生图不要第一阶段接。

先做：

```text
四宫格提示词生成
占位图片模拟
Pillow切图
图片用途分配
```

再接：

```text
真实生图Provider
```

### 7.4 四宫格优先

默认用四宫格降低成本：

```text
1次生图
→ 1张2x2四宫格
→ 本地切成4张图
```

### 7.5 生图提示词原则

必须基于：

```text
ProductDNA
商品外观
颜色
材质
SKU数量
平台风格
类目策略
图片用途
```

不能孤立写：

```text
生成一张白底图
```

应该写：

```text
商品为灰色硅胶空气炸锅垫，2件装，圆形厨房空气炸锅配件。
生成适合Temu的白底主图，必须展示2个灰色硅胶垫。
不要文字、Logo、水印，不要生成额外配件。
```

### 7.6 图片文字处理

默认不要让生图模型生成复杂文字。

正确方式：

```text
AI生成无文字商品图
本地用 Pillow/Canvas 叠加卖点文字、尺寸、数量标签
```

---

## 8. Codex 开发顺序建议

### 第一轮

```text
02_PROJECT_ARCHITECTURE.md
03_DATABASE_DESIGN.md
```

只做骨架和数据库。

### 第二轮

```text
04_PRODUCT_INTELLIGENCE_MAPPING.md
05_CATEGORY_MATCHING_ENGINE.md
```

做 ProductDNA 和类目匹配。

### 第三轮

```text
06_FINE_OPERATION_ENGINE.md
07_LIGHT_MUTATION_ENGINE.md
08_PROMPT_SYSTEM.md
```

做精细化优化、轻量裂变、提示词系统。

### 第四轮

```text
09_IMAGE_FOUR_GRID_SYSTEM.md
```

做四宫格占位生图和切图。

### 第五轮

```text
10_MODEL_PROVIDER_SYSTEM.md
11_FREE_MODEL_STRATEGY.md
```

做模型抽象层和免费模型策略，但先不接真实API。

### 第六轮

```text
12_MEMBERSHIP_SYSTEM.md
13_USAGE_METER.md
```

做会员权限和用量统计。

### 第七轮

```text
15_EXPORT_TEMPLATE_SYSTEM.md
```

做导出系统。

### 第八轮

```text
17_UI_UX_DESIGN.md
18_API_DESIGN.md
```

做UI和API联调。

### 第九轮

```text
真实AI模型接入
真实生图模型接入
会员授权/支付
多平台模板
```

这些放最后做。

---

## 9. 给 Codex 的执行话术

```text
请阅读 docs/22_FULL_FEATURE_PHASE_PLAN.md。

这个文件是完整功能规划，里面包含 UI、会员、导出、真实AI模型、真实生图等后续功能。

注意：
1. 这些功能必须进入项目架构规划。
2. 但本轮不要全部实现。
3. 你只能按照我指定的 docs 文件逐步实现。
4. UI、会员、导出、真实AI模型、真实生图都必须预留接口和数据结构。
5. 真实AI和真实生图第一阶段必须使用 MockProvider 或占位图片。
6. 不要写死任何模型、平台、会员套餐、导出模板。
7. 每次完成后告诉我下一步应该执行哪个 docs 文件。
```

---

## 10. 一句话总结

本项目最终要做成：

```text
本地桌面端跨境商品AI运营平台
+
采集商品精细化优化
+
轻量产品裂变
+
四宫格低成本生图
+
多模型供应商
+
会员制
+
用量统计
+
多平台导出
+
后续插件扩展
```

但是 Codex 开发必须按阶段推进，不能一次性实现完整商业化系统。
