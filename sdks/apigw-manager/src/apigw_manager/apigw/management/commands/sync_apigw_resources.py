# -*- coding: utf-8 -*-
# TencentBlueKing is pleased to support the open source community by making
# 蓝鲸智云 - PaaS 平台 (BlueKing - PaaS System) available.
# Copyright (C) Tencent. All rights reserved.
# Licensed under the MIT License (the "License"); you may not use this file except
# in compliance with the License. You may obtain a copy of the License at
#
#     http://opensource.org/licenses/MIT
#
# Unless required by applicable law or agreed to in writing, software distributed under
# the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the License for the specific language governing permissions and
# limitations under the License.
#
# We undertake not to change the open source license (MIT license) applicable
# to the current version of the project delivered to anyone in the future.

import hashlib
import json

from apigw_manager.apigw.command import SyncCommand
from apigw_manager.apigw.helper import ResourceSignatureManager
from apigw_manager.core.exceptions import ApiResponseError


class Command(SyncCommand):
    """Synchronous API Gateway resources"""

    ResourceSignatureManager = ResourceSignatureManager

    def add_arguments(self, parser):
        super(Command, self).add_arguments(parser)

        parser.add_argument(
            "--delete",
            default=False,
            action="store_true",
            help="delete extraneous resources from existing resources",
        )

        parser.add_argument(
            "--allow-route-change",
            action="store_true",
            help="allow changing the method or path of an existing resource with the same operationId",
        )

        parser.add_argument(
            "--doc_language",
            type=str,
            default=None,
            help="language for gen api doc: en/zh",
        )

    def _update_signature(self, gateway_name, definition, has_server_changes):
        signature = hashlib.md5(json.dumps(definition, sort_keys=True).encode("utf-8")).hexdigest()

        manager = self.ResourceSignatureManager()
        manager.update_signature(gateway_name, signature)

        # 服务端报告的资源增删或路由迁移可能发生在本地资源签名未变时。
        if has_server_changes:
            manager.mark_dirty(gateway_name)

    def do(self, manager, definition, configuration, *args, **kwargs):
        sync_args = {
            "content": definition,
            "delete": kwargs["delete"],
        }

        if kwargs["doc_language"]:
            sync_args["doc_language"] = kwargs["doc_language"]

        allow_route_change = kwargs.get("allow_route_change", False)
        if allow_route_change:
            sync_args["allow_route_change"] = True

        result = manager.sync_resources_config(**sync_args) or {}
        route_changes = result.get("route_changes")
        if not isinstance(route_changes, list):
            if allow_route_change:
                # 服务端可能已修改编辑态资源。保留待发版状态，避免关闭开关重试后漏发。
                self.ResourceSignatureManager().mark_dirty(configuration.gateway_name)
                raise ApiResponseError(
                    "Resource sync response is missing a valid route_changes array. "
                    "Deploy a server that supports --allow-route-change in the target environment before enabling it."
                )
            route_changes = []

        added_count = len(result["added"])
        deleted_count = len(result["deleted"])
        updated_count = len(result["updated"])

        has_server_changes = added_count > 0 or deleted_count > 0 or bool(route_changes)
        self._update_signature(configuration.gateway_name, definition, has_server_changes)

        print(
            "API gateway resources synchronization completed, added %s, updated %s, deleted %s"
            % (added_count, updated_count, deleted_count)
        )
        for change in route_changes:
            self.stdout.write(
                "API gateway resource route changed: {name}: {old_method} {old_path} -> {new_method} {new_path}".format(
                    **change
                )
            )
