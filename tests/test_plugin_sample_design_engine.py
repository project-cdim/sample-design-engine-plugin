# Copyright (C) 2026 NEC Corporation.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
#  under the License.
"""Module to test plugin_sample_design_engine"""

import os
import shutil
import time
import uuid

from common.exceptions import PluginProcessException

from plugins.sample_design_engine.plugin_sample_design_engine import SampleDesignEnginePlugin
from tests import common_tool

os.chdir(common_tool.run_dir())

CONFIG_FILE = "plugins/sample_design_engine/config_sample_design_engine.yaml"


def test_request_design_normal_case_status_completed(config_file_backup, httpserver):
    """Test that request_design can be executed when status is COMPLETED"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {
        "requestID": "78f3423c-1b67-4080-9873-938f0fa63281",
        "targetNodeIDs": ["node1", "node2"],
        "resources": [{"device": {"deviceID": "cpu-001", "type": "CPU", "architecture": "x86"}}],
        "serviceSetRequestResources": [],
    }
    test_obj = SampleDesignEnginePlugin()
    httpserver.expect_request("/cdim/api/v1/migration-procedures", method="POST").respond_with_json(
        {"procedures": [{"operationID": 1}]}, status=200
    )
    test_obj.request_design(args)
    time.sleep(2)

    assert test_obj.request_engine.status == "COMPLETED"


def test_request_design_normal_case_get_requestid(config_file_backup):
    """Test the normal case for request_design with designID creation"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {
        "requestID": "78f3423c-1b67-4080-9873-938f0fa63281",
        "targetNodeIDs": ["node1", "node2"],
        "resources": [{"device": {"deviceID": "cpu-001", "type": "CPU", "architecture": "x86"}}],
        "serviceSetRequestResources": [],
    }
    test_obj = SampleDesignEnginePlugin()
    test_obj.request_design(args)
    assert test_obj.request_engine.requestID == "78f3423c-1b67-4080-9873-938f0fa63281"


def test_request_design_normal_case_get_requestid_empty(config_file_backup):
    """Test the normal case for request_design with designID creation"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {
        "targetNodeIDs": ["node1", "node2"],
        "resources": [{"device": {"deviceID": "cpu-001", "type": "CPU", "architecture": "x86"}}],
        "serviceSetRequestResources": [],
    }
    test_obj = SampleDesignEnginePlugin()
    test_obj.request_design(args)
    assert test_obj.request_engine.requestID == ""


def test_request_design_normal_case_empty_data(config_file_backup):
    """Test the normal case for request_design with empty data"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_obj.request_design(args)


def test_request_design_error_case_exception(config_file_backup):
    """Test that request_design raises PluginProcessException when set_design_in_progress fails"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_obj.request_engine.status = "IN_PROGRESS"

    try:
        test_obj.request_design(args)
        assert False
    except PluginProcessException as err:
        assert (
            str(err)
            == "Error was returned from design engine. Concurrent execution of design processes is not allowed."
        )
        assert err.status_code == 500


def test_request_design_normal_case_create_designid(config_file_backup):
    """Test the normal case for request_design with designID creation"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_design_id = test_obj.request_design(args)
    # If the value is not in UUID format, a ValueError will be raised and the result will be False.
    assert uuid.UUID(test_design_id)


def test_get_design_normal_case(mocker, config_file_backup):
    """Test the normal case for get_design method"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_design_id = test_obj.request_design(args)

    mocker.patch(
        "plugins.sample_design_engine.sample_design_engine." "SampleDesignEngine.get_design_result",
        return_value={
            "status": "COMPLETED",
            "requestID": 1234,
            "startedAt": "2023-01-01T00:00:00Z",
            "endedAt": "2023-01-01T01:00:00Z",
            "design": [{"id": "design1"}],
            "conditions": [],
            "procedures": {"operationID": 1},
        },
    )

    result = test_obj.get_design(test_design_id)
    assert result == {
        "status": "COMPLETED",
        "requestID": 1234,
        "startedAt": "2023-01-01T00:00:00Z",
        "endedAt": "2023-01-01T01:00:00Z",
        "design": [{"id": "design1"}],
        "conditions": [],
        "procedures": {"operationID": 1},
    }


def test_get_design_error_case_plugin_process_exception(config_file_backup):
    """Test the error case for get_design method"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_obj.request_design(args)
    dummy_design_id = "not_found"

    try:
        _ = test_obj.get_design(dummy_design_id)
    except PluginProcessException as err:
        assert str(err) == "Error was returned from design engine. " "Design ID not found."
        assert err.status_code == 404


def test_get_all_design_normal_case(mocker, config_file_backup):
    """Test the normal case for get_all_design method"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_design_id = test_obj.request_design(args)
    test_fields = None
    test_limit = None
    test_offset = None
    test_sort_by = None
    test_order_by = None
    test_status = None

    mocker.patch(
        "plugins.sample_design_engine.sample_design_engine." "SampleDesignEngine.get_all_design_result",
        return_value={
            "count": 1,
            "totalCount": 1,
            "designs": [
                {
                    "id": test_design_id,
                    "status": "COMPLETED",
                    "requestID": 1234,
                    "startedAt": "2023-01-01T00:00:00Z",
                    "endedAt": "2023-01-01T01:00:00Z",
                    "design": [{"id": "design1"}],
                    "conditions": [],
                    "procedures": {"operationID": 1},
                }
            ],
        },
    )

    result = test_obj.get_all_design(test_fields, test_limit, test_offset, test_sort_by, test_order_by, test_status)
    assert result == {
        "count": 1,
        "totalCount": 1,
        "designs": [
            {
                "id": test_design_id,
                "status": "COMPLETED",
                "requestID": 1234,
                "startedAt": "2023-01-01T00:00:00Z",
                "endedAt": "2023-01-01T01:00:00Z",
                "design": [{"id": "design1"}],
                "conditions": [],
                "procedures": {"operationID": 1},
            }
        ],
    }


def test_cancel_design_error_case_plugin_process_exception(config_file_backup):
    """Test the error case for cancel_design method"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_design_id = test_obj.request_design(args)

    try:
        test_obj.cancel_design(test_design_id)
    except PluginProcessException as err:
        assert (
            str(err) == "Error was returned from design engine. " "The function is not supported by the design engine."
        )
        assert err.status_code == 500


def test_delete_design_error_case_plugin_process_exception(config_file_backup):
    """Test the error case for delete_design method"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    args = {}
    test_obj = SampleDesignEnginePlugin()
    test_design_id = test_obj.request_design(args)

    try:
        test_obj.delete_design(test_design_id)
    except PluginProcessException as err:
        assert (
            str(err) == "Error was returned from design engine. " "The function is not supported by the design engine."
        )
        assert err.status_code == 500


def test__init__error_case_failed_load_config(mocker, config_file_backup):
    """Test the error case where the config file fails to load"""
    shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
    mocker.patch(
        "plugins.sample_design_engine.config_loader.ConfigLoader.__init__",
        side_effect=Exception("config load error."),
    )
    try:
        _ = SampleDesignEnginePlugin()
    except PluginProcessException as err:
        assert str(err) == "Failed to load the config file. Error: config load error."
        assert err.status_code == 500


def test_description_property_exists():
    assert hasattr(SampleDesignEnginePlugin, "description")


def test_description_property_matches_specification():
    assert SampleDesignEnginePlugin.description == "Sample design engine."


def test_description_property_is_non_empty_string():
    assert isinstance(SampleDesignEnginePlugin.description, str)
    assert SampleDesignEnginePlugin.description
