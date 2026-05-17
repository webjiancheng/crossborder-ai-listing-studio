    # 11 免费和低成本模型策略

    ## 目标

让用户可以用低成本或免费模型。

## 推荐支持

### Ollama 本地模型
适合标题初稿、SKU整理、轻量裂变、embedding。

### Gemini 免费层
适合截图识别、多模态分析、标题生成。

### Groq 免费层
适合快速文本生成。

### OpenRouter 免费模型
可刷新免费模型列表，不要写死模型ID。

### ComfyUI / Stable Diffusion 本地生图
适合专业用户本地批量生图。

## 策略

免费版优先用户自己的API Key或本地模型。
专业版支持全部模型配置。
团队版支持共享模型配置。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/11_FREE_MODEL_STRATEGY.md。

实现免费模型策略基础结构：
- model_providers 增加 is_free、is_local、supports_vision、supports_image、supports_embedding
- 实现 savings_mode 配置
- mock OpenRouter free models
- mock Ollama provider
- 写测试验证省钱模式优先选择 free/local provider
    ```
