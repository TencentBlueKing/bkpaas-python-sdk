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

import json
from io import StringIO

import pytest
import yaml
from django.core.management import call_command
from requests import Response

from apigw_manager.apigw.helper import ResourceSignatureManager
from apigw_manager.apigw.management.commands.sync_apigw_resources import Command


@pytest.fixture
def manager(mocker):
    return mocker.MagicMock()


@pytest.fixture
def resource_signature_manager(mocker):
    return mocker.MagicMock()


@pytest.fixture
def command(mocker, manager, resource_signature_manager):
    command = Command()
    command.manager_class = mocker.MagicMock(return_value=manager)
    command.ResourceSignatureManager = mocker.MagicMock(return_value=resource_signature_manager)

    return command


@pytest.mark.parametrize(
    ("added", "deleted", "dirty"),
    [
        ([{"id": 1}], [{"id": 2}], True),
        ([{"id": 1}], [], True),
        ([], [{"id": 2}], True),
        ([], [], False),
    ],
)
def test_do(mocker, configuration, command, manager, resource_signature_manager, added, deleted, dirty):
    manager.sync_resources_config.return_value = {"added": added, "deleted": deleted, "updated": [{"id": 3}]}
    definition = {}

    command.do(manager, definition, configuration, delete=True, doc_language="en")

    manager.sync_resources_config.assert_called_once_with(content=definition, delete=True, doc_language="en")
    resource_signature_manager.update_signature.assert_called_once_with(configuration.gateway_name, mocker.ANY)
    if dirty:
        resource_signature_manager.mark_dirty.assert_called_once_with(configuration.gateway_name)
    else:
        resource_signature_manager.mark_dirty.assert_not_called()


@pytest.fixture
def resources_file(tmp_path):
    path = tmp_path / "resources.yaml"
    path.write_text(
        "openapi: 3.0.3\npaths:\n  /v2/orders:\n    post:\n      operationId: orders\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def sync_command_args(resources_file, fake_gateway_name):
    return (
        "sync_apigw_resources",
        f"--file={resources_file}",
        f"--gateway-name={fake_gateway_name}",
        "--host=https://bkapi.example.com/api/bk-apigateway/prod",
    )


def make_response(body, status=200):
    response = Response()
    response.status_code = status
    response.headers["Content-Type"] = "application/json"
    response._content = json.dumps(body).encode("utf-8")
    return response


@pytest.fixture
def sync_result():
    return {"added": [], "deleted": [], "updated": [{"id": 1}]}


@pytest.fixture
def send(mocker, sync_result):
    return mocker.patch("requests.adapters.HTTPAdapter.send", return_value=make_response({"data": sync_result}))


@pytest.fixture
def saved_signatures(send, sync_command_args, fake_gateway_name):
    call_command(*sync_command_args)
    signatures = ResourceSignatureManager()
    signatures.reset_dirty(fake_gateway_name)
    send.reset_mock()
    return signatures


@pytest.mark.parametrize(
    ("flags", "expected_options"),
    [
        ((), {"delete": False}),
        (("--delete",), {"delete": True}),
        (("--allow-route-change",), {"delete": False, "allow_route_change": True}),
        (("--delete", "--allow-route-change"), {"delete": True, "allow_route_change": True}),
    ],
)
def test_request_body(
    send, sync_command_args, sync_result, resources_file, fake_gateway_name, flags, expected_options
):
    if "--allow-route-change" in flags:
        send.return_value = make_response({"data": {**sync_result, "route_changes": []}})

    call_command(*sync_command_args, *flags)

    send.assert_called_once()
    request = send.call_args.args[0]
    assert request.method == "POST"
    assert request.url.endswith(f"/api/v2/sync/gateways/{fake_gateway_name}/resources/")
    body = json.loads(request.body)
    assert yaml.safe_load(body.pop("content")) == yaml.safe_load(resources_file.read_text(encoding="utf-8"))
    assert body.keys() == expected_options.keys()
    for key, expected in expected_options.items():
        assert body[key] is expected


def test_route_change_marks_same_signature_dirty(
    send, sync_command_args, sync_result, saved_signatures, fake_gateway_name
):
    signature = saved_signatures.get_signature(fake_gateway_name)
    route_changes = [
        {
            "id": 1,
            "name": "orders",
            "old_method": "PUT",
            "old_path": "/orders",
            "new_method": "POST",
            "new_path": "/v2/orders",
        },
    ]
    send.return_value = make_response({"data": {**sync_result, "route_changes": route_changes}})
    stdout = StringIO()

    call_command(*sync_command_args, "--allow-route-change", stdout=stdout)

    assert saved_signatures.get(fake_gateway_name) == {"signature": signature, "is_dirty": True}
    assert "orders: PUT /orders -> POST /v2/orders" in stdout.getvalue()


@pytest.mark.parametrize("is_dirty", [True, False])
def test_empty_route_changes_keep_signature_state(
    send, sync_command_args, sync_result, saved_signatures, fake_gateway_name, is_dirty
):
    signature = saved_signatures.get_signature(fake_gateway_name)
    saved_signatures.set(fake_gateway_name, is_dirty, signature)
    send.return_value = make_response({"data": {**sync_result, "route_changes": []}})
    stdout = StringIO()

    call_command(*sync_command_args, "--allow-route-change", stdout=stdout)

    assert saved_signatures.get(fake_gateway_name) == {"signature": signature, "is_dirty": is_dirty}
    assert "route changed" not in stdout.getvalue()


def test_missing_route_changes_keeps_resource_version_pending_on_retry(
    send, sync_command_args, sync_result, saved_signatures, fake_gateway_name
):
    signature = saved_signatures.get_signature(fake_gateway_name)
    send.return_value = make_response({"data": {**sync_result, "deleted": [{"id": 2}]}})
    stderr = StringIO()

    with pytest.raises(SystemExit) as exc_info:
        call_command(*sync_command_args, "--delete", "--allow-route-change", stderr=stderr)

    assert exc_info.value.code == 1
    assert "Deploy a server that supports" in stderr.getvalue()

    send.return_value = make_response({"data": sync_result})
    call_command(*sync_command_args, "--delete")
    retry_state = saved_signatures.get(fake_gateway_name)

    existing_version = {"version": "0.0.1"}
    send.side_effect = [
        make_response({"data": existing_version}),
        make_response({"data": [existing_version]}),
        make_response({"data": {"version": "0.0.1+20261214120000"}}),
    ]
    call_command("create_version_and_release_apigw", *sync_command_args[1:], "--no-pub")

    request = send.call_args.args[0]
    assert request.method == "POST"
    assert request.url.endswith(f"/api/v2/sync/gateways/{fake_gateway_name}/resource_versions/")
    assert retry_state == {"signature": signature, "is_dirty": True}
    assert not saved_signatures.is_dirty(fake_gateway_name)


def test_route_change_conflict_stops_sync(send, sync_command_args, fake_gateway_name):
    send.return_value = make_response(
        {"error": {"code": "INVALID_ARGUMENT", "message": "Target route is already occupied"}}, status=400
    )
    stderr = StringIO()

    with pytest.raises(SystemExit) as exc_info:
        call_command(*sync_command_args, "--allow-route-change", stderr=stderr)

    assert exc_info.value.code == 1
    assert "code: INVALID_ARGUMENT, Target route is already occupied" in stderr.getvalue()
    assert ResourceSignatureManager().get(fake_gateway_name) == {}
    send.assert_called_once()
