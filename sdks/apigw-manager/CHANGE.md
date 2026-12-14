## Change logs

### 5.0.4

#### Highlights

- [feat] `sync_apigw_resources` 新增默认关闭的 `--allow-route-change`，支持按同名 `operationId` 原地迁移资源的请求方法或路径，并保留资源 ID。同步命令会输出实际迁移并标记待发版。 [#320](https://github.com/TencentBlueKing/bkpaas-python-sdk/pull/320)

#### Improvements

- [feat] 新增 `BK_APIGW_MANAGER_ENABLE_SSL_VERIFY`，用于配置管理 API 客户端的 HTTPS 证书校验。默认开启，显式设置为 `false` 时关闭。 [#319](https://github.com/TencentBlueKing/bkpaas-python-sdk/pull/319)
- [feat] `generate_definition_yaml --render` 将 `BK_APIGW_IS_OFFICIAL` 渲染为布尔字段 `apigateway.is_official`。 [#311](https://github.com/TencentBlueKing/bkpaas-python-sdk/pull/311)
- [docs] 补充单租户和全租户的网关同步配置，并说明镜像 KMS 凭据解密要求 `spec_version: 2`。 [#315](https://github.com/TencentBlueKing/bkpaas-python-sdk/pull/315)

#### Fixes

- [fix] 服务端成功响应缺少 `route_changes` 时，开启路由迁移的同步命令会先标记待发版再退出，避免修正配置并重试后漏建资源版本。 [#320](https://github.com/TencentBlueKing/bkpaas-python-sdk/pull/320)
- [fix] 兼容新版 `packaging`，保留创建和查询资源版本时使用的 `-alpha`、`-beta`、`-rc` 版本号格式。 [#320](https://github.com/TencentBlueKing/bkpaas-python-sdk/pull/320)

#### Upgrade Guide

- 先在目标环境部署支持 `allow_route_change` 和 `data.route_changes` 的服务端，再开启路由迁移。使用 Docker 标准同步脚本并保留删除行为时，配置 `SYNC_APIGW_RESOURCES_ARGS="--delete --allow-route-change"`。 [服务端 #3757](https://github.com/TencentBlueKing/blueking-apigateway/pull/3757)
- 使用新版模板同步官方网关前，先部署支持 `apigateway.is_official` 的 Dashboard。读取生成文件的自定义工具应改读 `is_official`。 [Dashboard #3332](https://github.com/TencentBlueKing/blueking-apigateway/pull/3332)

### 5.0.3

- [feat] 镜像支持通过 `ENABLE_KMS` 开启应用凭据解密：读取环境变量中的私钥和挂载的信封文件，支持选择 `bkapp_id_secret` 下的应用条目，并将解密后的 `app_code` / `app_secret` 用于网关同步和定义模板；关闭 KMS 时保留原有环境变量配置方式
- [docs] 镜像同步文档新增 KMS 配置说明、信封明文结构和 Kubernetes 挂载示例

### 5.0.2

#### Improvements

- [feat] 支持 OAuth2 个人客户端（个人 token）配置同步：DRF 资源配置生成新增 `oauth2_personal_client_enabled` 参数，生成 API 资源的 `oauth2PersonalClientEnabled` 配置；MCP Server 定义模板新增 `oauth2_personal_client_enabled` 配置
- [docs] 补充 AI 网关自动化同步说明：新建 AI 网关需设置 `kind: "ai"`，并使用 `bkai-` 前缀的网关名称
- [docs] 明确资源配置 `allowApplyPermission` 允许申请权限的前提是开启应用认证

#### Fixes

- [fix] 资源版本存在性检查兼容分页响应，使用 `count` 判断是否存在，避免将 `count: 0` 的非空响应误判为已有版本；继续兼容数组响应

#### Upgrade Guide

- OAuth2 个人客户端配置要求 API 网关版本 >= 1.23.2；API 资源开启 `oauth2PersonalClientEnabled` 时，必须同时设置 `userVerifiedRequired: true`

### 5.0.1

- [fix] 修复 v2 API 响应解析逻辑，20x 响应直接返回 `data`，非 20x 响应从 `error` 中解析错误信息
- [fix] 适配 v2 资源版本接口返回结构，资源版本列表使用数组判断是否存在，发布时不再依赖资源版本响应中的 `comment`
- [fix] 修复同步环境 MCP Server 时重复读取 `data` 导致同步结果无法输出的问题
- [fix] `apply_apigw_permissions` 申请权限时补充 v2 接口必填的 `applicant` 字段

### 5.0.0

- [feat] generate_resources_yaml 命令支持合并手动配置的额外资源文件
  - 新增 `--extra-resource-file` 命令行参数，支持指定多个额外资源文件
  - 新增 `BK_APIGW_EXTRA_RESOURCE_FILES` Django 设置，支持配置默认额外资源文件列表
  - 合并时校验重复的 path+method 组合及组件名称，冲突时直接报错
  - 相对路径基于 `BASE_DIR` 解析
- [breaking change] drop support for python 3.8/3.9/3.10, request >=3.11 and < 3.15
- [breaking change] drop support for Django 3.x / 4.x, request Django >=5.2,<6.0 (LTS)
- [breaking change] 升级所有 bk-apigateway API 从 v1 到 v2 版本
  - 所有 API 调用改为使用 v2 版本（如 `v2_sync_gateway`、`v2_sync_stages` 等）
  - 路径参数从 `api_name` 改为 `gateway_name`
  - `grant_apigw_permissions` 与 `apply_apigw_permissions` 权限维度 `grant_dimension` 支持 `gateway` / `resource`，默认值从 `api` 改为 `gateway`，并继续兼容 `api`
  - 移除 `title` 参数支持（v2 API 不支持）
  - `add_related_apps` 接口参数从 `target_app_codes` 改为 `related_apps`（SDK 内部调用 v2 API 时自动转换为 `related_app_codes`）
  - 新增 `_call_v2` 和 `_call_v2_with_cache` 方法支持 v2 API 调用
- 更新所有相关测试用例，确保 v2 API 兼容性

### 4.2.4

- 完善 MCP Server 同步配置文档，新增「1.4 MCP Server 配置说明」章节，包含完整字段说明、分类枚举、配置样例
- definition.yaml 模板新增 `tool_names`、`oauth2_public_client_enabled`、`category_names` 字段支持
- 更新 sync-apigateway-with-docker.md 和 sync-apigateway-with-django.md 中的 MCP Server 注释说明
- README.md 新增 MCP Server 同步功能入口链接

### 4.2.3

- 支持同步网关环境 MCP Server 配置，新增 Django Command `sync_apigw_stage_mcp_servers`
- 基础镜像 sync-apigateway.sh 支持通过环境变量 `ENABLE_SYNC_MCP_SERVERS=true` 开启 MCP Server 同步
- DRF 集成支持 MCP Server 配置生成与同步（`gen_apigateway_resource_config` 新增 `enable_mcp`/`none_schema` 参数）
- 完善 examples 中的 definition.yaml 和 sync-apigateway.sh 样例，添加 MCP Server 配置示例

### 4.1.0

- [breaking change] 做了多租户改造的全租户应用必须显式设置 `BK_APP_TENANT_ID=system` (环境变量或django settings)

### 4.0.1

- 支持多租户

### 4.0.0

- [breaking change] drop support for python 3.6/3.7, request >=3.8 and < 3.13

### 3.1.2

- fix: fix apigw doc link by @Han-Ya-Jun in #194
- feat(apigw/sync_resource): support doc by @Han-Ya-Jun in #197
- fix(apigw/sync_resource): fix bug by @Han-Ya-Jun in #198
- feat(apigw_manager/drf): update to support multiple stages by @wklken in #196

### 3.1.1

- doc: opt apigw doc by @Han-Ya-Jun in #181
- feat: support no-pub by @Han-Ya-Jun in #182
- feat: update docker image version by @Han-Ya-Jun in #184

### 3.1.0

- add application drf for apigw-manager by @wklken in #178

### 3.0.5

- doc: fix image version by @Han-Ya-Jun in #175
- fix: fix esb jwt get iss by @Han-Ya-Jun in #177

### 3.0.4

- feat: apigw-manager support stages by @Han-Ya-Jun in #174

### 3.0.3

- 修复资源版本校验问题

### 3.0.2

- 更新依赖 future 版本

### 3.0.1

- 修复指令 fetch_esb_public_key 指令参数问题

### 3.0.0

- 添加指令 add_related_apps，支持为网关添加关联应用
- definition.yaml 添加 spec_version 字段，指定配置文件版本号
- Django Command 中，通过参数 --gateway-name 指定网关
- 基础镜像 apigw-manager 中，sync-apigateway.sh 中去除指令 apply_apigw_permissions
- 优化请求 bk-apigateway 接口失败时，打印的错误消息
- 优化 README.md，提供 examples

Breaking changes:

- 基础镜像 apigw-manager 中，调整指令名称
    - sync-apigateway 改为 sync-apigateway.sh
    - apigw-manager 改为 apigw-manager.sh
    - call_command 改为 call_command_or_warning
    - call_definition_command 改为 call_definition_command_or_warning
    - must_call_definition_command 改为 call_definition_command_or_exit
- 以下函数中的参数名 api_name 改为 gateway_name
    - ApiGatewayJWTUserMiddleware.get_user
    - UserModelBackend.authenticate
    - PublicKeyProvider.provide
    - SettingsPublicKeyProvider.provide
    - CachePublicKeyProvider.provide
- 以下函数中参数名 default_api_name 改为 default_gateway_name
    - CachePublicKeyProvider.__init__
    - DefaultJWTProvider.__init__
    - DummyEnvPayloadJWTProvider.__init__
    - JWTProvider.__init__
    - PublicKeyProvider.__init__
    - SettingsPublicKeyProvider.__init__

如果项目添加了自定义镜像，或自定义 Django 中间件，需要按照新的规则进行调整，或者锁定版本号

- 自定义镜像锁定基础镜像 apigw-manager 版本，版本号 < 3.0.0
- SDK 锁定版本号 < 3.0.0，如 poetry 可设置 `apigw-manager = "<3.0.0"`

### 2.0.1

- 修复镜像 sync-apigateway 中，同步任务失败时，脚本退出码为 0 的问题

### 2.0.0

- 恢复指令 sync_apigw_strategies，但其中仅打印告警日志

### 1.2.0

- 优化资源版本是否存在的校验
- 删除指令 sync_apigw_strategies，不再支持同步访问策略

### 1.1.7

- 修复 packaging 缺少 LegacyVersion 的问题

### 1.1.5

- 修复 JWT 解析时算法参数类型问题

### 1.1.4

- 修复 `PublicKeyProvider` 缺少 `default_api_name` 属性导致的问题

### 1.1.3

- 增加 `JWTProvider` 机制以方便本地开发调试
- 当网关管理员为空时，默认使用 admin
- 修复创建 SDK 的顺序问题

### 1.1.2

- 优化错误提示消息

### 1.1.1

- 完善创建网关版本命令默认参数

### 1.0.11

- 修复语义化版本(alpha/beta)转换导致的同步问题

### 1.0.2

- 兼容 Django 3.X 版本
- 优化错误提示消息

### 1.0.1

- Makefile 支持 publish 到 pypi 源
