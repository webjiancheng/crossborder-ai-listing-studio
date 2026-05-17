    # 10 模型供应商系统

    ## 目标

系统不能写死豆包，必须支持模型扩展。

## 模型类型

```text
text_model：标题、描述、SKU、裂变
vision_model：截图识别、图片理解
image_model：主图、四宫格、详情图
embedding_model：类目匹配、相似度检索
```

## Provider

预留：

```text
DoubaoProvider
GeminiProvider
GroqProvider
OpenRouterProvider
OllamaProvider
ComfyUIProvider
MockProvider
```

## ModelRouter

根据 task_type 选择模型。

## 省钱模式

优先本地、免费、缓存、四宫格。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/10_MODEL_PROVIDER_SYSTEM.md。

实现模型供应商抽象层：
- BaseModelProvider
- MockProvider
- ModelRouter
- 预留 Doubao/Gemini/Groq/OpenRouter/Ollama/ComfyUI Provider 文件
- 保存 ai_generation_logs
- 写测试验证路由
    ```
