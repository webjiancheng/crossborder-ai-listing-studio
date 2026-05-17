    # 14 插件扩展系统

    ## 扩展类型

```text
平台插件
模型插件
导出模板插件
提示词插件
采集插件
会员策略插件
AI功能插件
```

## 基类

```text
PlatformAdapter
ExportTemplateAdapter
ModelProviderAdapter
PromptAdapter
MembershipPolicyAdapter
```

## 注册表

```text
PluginRegistry
```

## 预置

```text
TemuAdapter
SheinAdapter
MockPlatformAdapter
```

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/14_EXTENSION_PLUGIN_SYSTEM.md。

实现插件扩展基础结构：
- adapters/ 目录
- PlatformAdapter、ExportTemplateAdapter、ModelProviderAdapter 基类
- PluginRegistry
- TemuAdapter、SheinAdapter 占位类
- 写测试验证插件注册和获取
    ```
