# 直接使用 Django Command 同步网关

项目安装 SDK apigw-manager 后，可以直接执行 SDK 提供的 Django Command。

- 准备文件的样例 [examples/django/use-custom-script](../examples/django/use-custom-script)

## 步骤 1. 准备自定义同步脚本

创建一个 bash 脚本，如 `sync-apigateway.sh`，使用 SDK 提供的 Django Command 定义网关配置的同步脚本，样例如下：

```shell
#!/bin/bash

# 如果任何命令返回一个非零退出状态（错误），脚本将会立即终止执行
set -e

# 待同步网关名，需修改为实际网关名；
# - 如在下面指令的参数中，指定了参数 --gateway-name=${gateway_name}，则使用该参数指定的网关名
# - 如在下面指令的参数中，未指定参数 --gateway-name，则使用 Django settings BK_APIGW_NAME
gateway_name="bk-demo"

# 待同步网关、资源定义文件，需调整为实际的配置文件地址
definition_file="support-files/definition.yaml"
resources_file="support-files/resources.yaml"

echo "gateway sync definition start ..."

# 同步网关基本信息
echo "gateway sync definition start ..."
python manage.py sync_apigw_config --gateway-name=${gateway_name} --file="${definition_file}"

# 同步网关环境信息
python manage.py sync_apigw_stage --gateway-name=${gateway_name} --file="${definition_file}"

# 同步网关资源
#
# --delete: 当资源在服务端存在，却未出现在资源定义文件中时，指定本参数会强制删除这类资源，以保证服务端资源和文件内容完全一致。
#           如果未指定本参数，将忽略未出现的资源
# --doc_language: en/zh  是否生成接口文档(中文/英文)
python manage.py sync_apigw_resources --delete --gateway-name=${gateway_name} --file="${resources_file}"

# 可选，同步资源文档
python manage.py sync_resource_docs_by_archive --gateway-name=${gateway_name} --file="${definition_file}"

# 创建资源版本、发布；指定参数 --generate-sdks 时，会同时生成资源版本对应的网关 SDK  指定 --stage stage1 stage2 时会发布指定环境,不设置则发布所有环境
# 指定参数 --no-pub 则只生成版本，不发布
python manage.py create_version_and_release_apigw --gateway-name=${gateway_name} --file="${definition_file}"

# 可选：需要同步 MCP Server 时调用。
# 注意：前提是该 stage 有生效的版本且声明的 mcp tool 在生效版本的资源列表里且确认过请求参数
# 需在 definition.yaml 的 stages 中配置 mcp_servers 字段，详见 sync_apigateway.md「1.4 MCP Server 配置说明」
python manage.py sync_apigw_stage_mcp_servers --gateway-name=${gateway_name} --file="${definition_file}"

# 可选，为应用主动授权
python manage.py grant_apigw_permissions --gateway-name=${gateway_name} --file="${definition_file}"

# 获取网关公钥
python manage.py fetch_apigw_public_key --gateway-name=${gateway_name}

echo "gateway sync definition end"
```

如果需要更灵活的控制，也可以采用自定义 Django Command 的方案，例如：

```python
from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        if not getattr(settings, "SYNC_APIGATEWAY_ENABLED", True):
            return

        # 待同步网关名，需修改为实际网关名；直接指定网关名，则不需要配置 Django settings BK_APIGW_NAME
        gateway_name = "bk-demo"

        # 待同步网关、资源定义文件，需调整为实际的配置文件地址
        definition_path = "support-files/definition.yaml"
        resources_path = "support-files/resources.yaml"

        call_command("sync_apigw_config", f"--gateway-name={gateway_name}", f"--file={definition_path}")
        call_command("sync_apigw_stage", f"--gateway-name={gateway_name}", f"--file={definition_path}")
        call_command("sync_apigw_resources", f"--gateway-name={gateway_name}", "--delete", f"--file={resources_path}")
        call_command("sync_resource_docs_by_archive", f"--gateway-name={gateway_name}", f"--file={definition_path}")
        call_command("create_version_and_release_apigw", f"--gateway-name={gateway_name}", f"--file={definition_path}")
        call_command("sync_apigw_stage_mcp_servers", f"--gateway-name={gateway_name}", f"--file={definition_path}")
        call_command("grant_apigw_permissions", f"--gateway-name={gateway_name}", f"--file={definition_path}")
        call_command("fetch_apigw_public_key", f"--gateway-name={gateway_name}")
```

## 步骤 2. 添加 SDK apigw-manager

将 SDK apigw-manager 添加到项目依赖中，如 pyproject.toml 或 requirements.txt。

## 步骤 3. 将准备的网关配置文件，添加到项目

将准备的网关配置文件：definition.yaml, resources.yaml, apidocs (可选)，添加到项目

## 步骤 4. 更新 Django settings 配置

在 Django settings.py 中定义网关名称和接口地址模板：

```python
# 蓝鲸应用账号，用于访问网关 bk-apigateway 接口
BK_APP_CODE = "my-app"
BK_APP_SECRET = "my-app-secret"

# 使用全租户应用（tenant_mode=global）同步时，取消以下注释；单租户应用按部署要求配置所属租户 ID。
# BK_APP_TENANT_ID = "system"

# 待同步网关配置的网关名（如果需同步多个网关，可在同步命令中指定）
BK_APIGW_NAME = "my-gateway-name"

# 使用 generate_definition_yaml --render 渲染 SDK 内置模板时，使用 Python 布尔值配置是否为官方网关
# 生成的 definition.yaml 中对应 is_official: true/false
BK_APIGW_IS_OFFICIAL = False

# 需将 bkapi.example.com 替换为真实的云 API 域名；
# 在 PaaS 3.0 部署的应用，可从环境变量中获取 BK_API_URL_TMPL，不需要额外配置；
# 实际上，SDK 将调用网关 bk-apigateway 接口将数据同步到 API 网关
BK_API_URL_TMPL = "http://bkapi.example.com/api/{api_name}/" ## 例如：网关 host 是：`bkapi.example.com`，则对应的值为：http://bkapi.example.com/api/{api_name} 注意：{api_name} 这个是占位符。
```

也可以通过同名环境变量 `BK_APP_TENANT_ID` 配置租户 ID；如果 Django settings 已定义该项，则 settings 中的值优先。SDK 会自动将其写入请求头 `X-Bk-Tenant-Id`，无需修改同步脚本或网关定义文件。

如果运行环境存在 `BKPAAS_APP_TENANT_ID`，则优先使用该环境变量；空字符串映射为 `system`，非空字符串直接作为租户 ID。完整规则见 [同步应用的租户配置](./sync-apigateway-with-docker.md#同步应用的租户配置)。

SDK 默认校验 API 网关 HTTPS 服务端证书。如部署环境的证书无法通过校验，可在执行 Django 管理命令的进程环境中设置：

```shell
export BK_APIGW_MANAGER_ENABLE_SSL_VERIFY=false
```

这是环境变量配置，无需在 Django settings 中添加同名配置。仅 `false`（忽略大小写和首尾空白）关闭校验，未设置或其他值均保持校验；SDK 在创建管理 API 客户端时读取它。关闭校验会失去服务端证书及主机名验证，建议优先修复证书或配置可信 CA；完整说明见 [HTTPS 证书校验配置](./sync-apigateway-with-docker.md#https-证书校验配置)。

在 INSTALLED_APPS 中加入以下配置，SDK 将创建表 `apigw_manager_context` 用于存储一些中间数据：

```python
INSTALLED_APPS += [
    "apigw_manager.apigw",
]
```

## 步骤 5. 同步网关数据到 API 网关

chart 部署方案，可采用 K8S Job 同步，样例如下：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: "bk-demo-sync-apigateway"
spec:
  template:
    spec:
      containers:
      - command:
        - bash
        args:
        - support-files/bin/sync-apigateway.sh
        ## 自定义 Django Command 时，可直接执行 Command 指令
        # -c
        # "python manage.py sync_apigateway"
        image: "hub.bktencent.com/blueking/my-image:1.0.0"
        imagePullPolicy: "IfNotPresent"
        name: sync-apigateway
        # 使用全租户应用且未在 Django settings 中定义 BK_APP_TENANT_ID 时，取消以下注释。
        # env:
        #   - name: BK_APP_TENANT_ID
        #     value: "system"
```

二进制部署方案，在部署阶段直接执行 sync-apigateway.sh 脚本：

```shell
bash support-files/bin/sync-apigateway.sh
```

## 迁移资源路由

`sync_apigw_resources` 的 `--allow-route-change` 默认关闭。开启后，服务端允许按同名 `operationId` 原地修改请求方法或路径，并保留资源 ID。例如，将 `PUT /orders` 迁移到 `POST /v2/orders` 时，在 `resources.yaml` 中保留原有的 `operationId`，再运行以下命令。

```sh
python manage.py sync_apigw_resources --gateway-name=bk-demo --file=resources.yaml --allow-route-change
```

`--delete` 独立控制是否删除文件中未声明的资源，可以与 `--allow-route-change` 一起使用。同步命令会输出实际迁移的资源名及迁移前后的方法和路径，并标记资源需要发版。

先在目标环境部署支持 `allow_route_change` 请求字段和 `data.route_changes` 响应数组的服务端，再使用包含该功能的 apigw-manager 开启开关。同步命令在收到成功响应后检查该数组。若字段缺失，服务端可能已经修改了编辑态资源，SDK 会先标记待发版，再以错误退出。标准同步脚本随之停止。关闭开关重试并成功同步后，后续发版流程会根据该标记创建新资源版本。服务端契约见 [blueking-apigateway#3757](https://github.com/TencentBlueKing/blueking-apigateway/pull/3757)。

开启前请核对以下影响。

- **资源身份与已有授权。** 导入时，`operationId` 中的连字符会转成下划线，例如 `sync-orders` 会转成资源名 `sync_orders`。同名只用于查找候选资源，需确认新旧操作的业务含义和授权范围一致。资源级应用授权按资源 ID 查询，复用 ID 后，已有且有效的授权会延续到新操作。若业务含义或授权范围改变，沿用授权可能超出原来的授权意图，应创建新资源并重新授权。
- **路由归属与冲突。** 服务端先做整批精确匹配，再尝试按名称匹配。若新 `method + path` 已属于资源 B，而导入名称对应资源 A，或同批另一条记录已精确匹配 A，服务端会在写入前拒绝整批请求，即使同时使用 `--delete`。迁移冲突检查还考虑等价路径模板和 `ANY`。涉及环境变量渲染或子路径匹配时，需在目标环境核对实际路由是否重叠。
- **调用契约与后端配置。** 导入先更新编辑态资源。新版本发布后，目标环境中已有的路由 ID 保持不变，调用方需要使用新的请求方法和路径。普通资源显式配置 `backend.method` 和 `backend.path` 时，网关使用配置中的值。省略整个 `backend` 时，后端请求默认采用新的前端方法和路径。发布前应核对调用方和后端配置。

## 支持的 Django Command 列表

```bash
# 可选，为网关添加关联应用，关联应用可以通过网关 bk-apigateway 提供的接口管理网关数据
python manage.py add_related_apps --gateway-name=${gateway_name} --file="${definition_file}"

# 可选，申请网关权限
python manage.py apply_apigw_permissions --gateway-name=${gateway_name} --file="${definition_file}"

# 创建资源版本并发布；指定参数 --generate-sdks 时，会同时生成资源版本对应的网关 SDK 指定 --stage stage1 stage2 时会发布指定环境,不设置则发布所有环境
# 指定参数 --no-pub 则只生成版本，不发布
python manage.py create_version_and_release_apigw --gateway-name=${gateway_name} --file="${definition_file}"

# 可选：需要同步 MCP Server 时调用。
# 注意：前提是该 stage 有生效的版本且声明的 mcp tool 在生效版本的资源列表里且确认过请求参数
# 需在 definition.yaml 的 stages 中配置 mcp_servers 字段
# 支持字段: name(必选), title, description(必选), labels, resource_names(必选),
#   tool_names, is_public, status(必选), protocol_type, target_app_codes, oauth2_public_client_enabled,
#   oauth2_personal_client_enabled, raw_response_enabled, category_names
# 详见 sync_apigateway.md「1.4 MCP Server 配置说明」
python manage.py sync_apigw_stage_mcp_servers --gateway-name=${gateway_name} --file="${definition_file}"

# 获取网关公钥
python manage.py fetch_apigw_public_key --gateway-name=${gateway_name}

# 可选，获取 ESB 公钥（专用于同时接入 ESB 和网关的系统）
python manage.py fetch_esb_public_key

# 可选，为应用主动授权
python manage.py grant_apigw_permissions --gateway-name=${gateway_name} --file="${definition_file}"

# 同步网关基本信息
python manage.py sync_apigw_config --gateway-name=${gateway_name} --file="${definition_file}"

# 同步网关资源；--delete 将删除网关中未在 resources.yaml 存在的资源, 指定参数 --doc_language en/zh  是否生成接口文档(中文/英文)
python manage.py sync_apigw_resources --delete --gateway-name=${gateway_name} --file="${resources_file}"

# 同步网关环境信息
python manage.py sync_apigw_stage --gateway-name=${gateway_name} --file="${definition_file}"

# 可选，同步资源文档
python manage.py sync_resource_docs_by_archive --gateway-name=${gateway_name} --file="${definition_file}"
```
