    # 03 数据库设计

    ## 核心表

### raw_products
原始采集商品。

字段：
id, source_platform, source_url, raw_title, raw_price, raw_images_json, raw_skus_json, raw_description, raw_attributes_json, page_screenshot_path, status, created_at, updated_at

### product_analysis
ProductDNA 分析结果。

字段：
id, raw_product_id, product_dna_json, visual_attributes_json, text_attributes_json, sku_attributes_json, confidence_scores_json, evidence_sources_json, risk_flags_json, created_at, updated_at

### category_matches
类目匹配结果。

字段：
id, raw_product_id, platform, category_id, category_name, category_path, candidate_categories_json, confidence, reason, need_manual_review

### listing_products
最终上架商品，包括精细化商品和裂变商品。

字段：
id, raw_product_id, parent_listing_id, mode, mutation_type, platform, category_id, title_cn, title_en, description, selling_points_json, package_list_json, status

### skus
字段：
id, listing_product_id, sku_code, spec_name_1, spec_value_1, spec_name_2, spec_value_2, purchase_price, declare_price, suggested_price, stock, weight, length, width, height, preview_image_id, package_list_json

### product_images
字段：
id, listing_product_id, image_type, image_path, source_type, prompt, model_provider, grid_id, grid_position, sort_order, selected

### image_grids / image_grid_items
四宫格原图和切分图。

### mutation_candidates
轻量裂变候选。

### prompt_templates
提示词模板。

### model_providers
模型供应商。

### ai_generation_logs
AI调用日志。

### membership_plans / users / usage_records
会员和用量。

### export_jobs
导出任务。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/03_DATABASE_DESIGN.md。

实现 SQLAlchemy models：
raw_products, product_analysis, category_matches, listing_products, skus, product_images, image_grids, image_grid_items, mutation_candidates, prompt_templates, model_providers, ai_generation_logs, membership_plans, users, usage_records, export_jobs。

要求：
- SQLite
- 所有表有 created_at / updated_at
- JSON字段用 Text
- 写测试确保所有表能创建
    ```
