    # 12 会员系统

    ## 会员等级

```text
free
basic
pro
team
private
```

## 权限维度

```text
每日采集数量
每日文本AI次数
每日生图次数
每日导出次数
轻量裂变数量
深度裂变权限
自定义Prompt权限
自定义模型API权限
本地模型权限
团队共享权限
批量任务权限
模板管理权限
```

## 权限服务

不要到处写 if plan == pro。

统一用：

```text
MembershipService
FeatureGate
UsageLimiter
```

## 默认套餐

免费版：每日采集20，文本AI50，生图5，轻量裂变2。  
基础版：采集200，文本AI500，生图50，轻量裂变5。  
专业版：批量处理，自定义Prompt，自定义模型，本地模型，深度裂变。  
团队版：成员权限、共享模板、共享Prompt。  
私有版：离线授权、私有部署。

    ## 通用开发约束

- 每次只实现当前文件描述的模块，不要主动扩展到其他模块。
- 不要写死平台、模型、提示词、会员规则、导出字段。
- 所有真实 AI API 第一阶段都用 MockProvider。
- 复杂结构第一阶段允许用 JSON Text 存储。
- 完成后必须说明：修改文件、新增文件、运行命令、测试命令、未完成 TODO。

    ## 给 Codex 的执行话术

    ```text
    请只执行 docs/12_MEMBERSHIP_SYSTEM.md。

实现会员系统基础结构：
- membership_plans
- users
- MembershipService
- FeatureGate
- 默认套餐配置
- 不接支付
- 写测试验证不同套餐权限不同
    ```
