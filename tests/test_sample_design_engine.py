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
"""Module to test sample_design_engine"""

import json

import pytest
import requests
from common.exceptions import PluginProcessException

from plugins.sample_design_engine.sample_design_engine import SampleDesignEngine


class TestSampleDesignEngine:
    """Test class for SampleDesignEngine"""

    def test_singleton_pattern(self, layout_apply_configs):
        """Test singleton pattern"""
        engine1 = SampleDesignEngine(layout_apply_configs)
        engine2 = SampleDesignEngine(layout_apply_configs)

        assert engine1 is engine2

    def test_initial_parameters(self, layout_apply_configs):
        """Test initial parameters"""
        engine = SampleDesignEngine(layout_apply_configs)

        assert engine.layout_apply_uri == "http://localhost:8013/cdim/api/v1"
        assert engine.layout_apply_timeout == 60

        assert engine.status == ""
        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.startedAt == ""
        assert engine.endedAt == ""
        assert engine.cause == ""
        assert engine.design == {}
        assert engine.conditions == {}
        assert engine.procedures == []

    def test_create_layout_design_normal_case(self, httpserver, layout_apply_configs):
        """Normal case for create_layout_design"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {"requestID": "", "targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}

        httpserver.expect_request("/cdim/api/v1/migration-procedures", method="POST").respond_with_json(
            {"procedures": [{"operationID": 1}]}, status=200
        )
        engine.create_layout_design(args)

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "COMPLETED"
        assert engine.design == {"nodes": []}
        assert engine.procedures == [{"operationID": 1}]
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    @pytest.mark.parametrize(
        "args",
        (
            {"serviceSetRequestResources": [], "resources": []},
            {"serviceSetRequestResources": [], "targetNodeIDs": []},
            {"resources": [], "targetNodeIDs": []},
        ),
        ids=("missing targetNodeIDs", "missing resources", "missing serviceSetRequestResources"),
    )
    def test_create_layout_design_error_case_invalid_request(self, layout_apply_configs, args):
        """Error case: invalid request body for create_layout_design"""
        engine = SampleDesignEngine(layout_apply_configs)

        engine.create_layout_design(args)

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == "Error was returned from design engine. Invalid request body for new design request."
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    def test_create_layout_design_error_case_create_design_failed(self, layout_apply_configs, mocker):
        """Error case: create design failed for create_layout_design"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        mo = mocker.patch(
            "plugins.sample_design_engine.sample_design_engine.SampleDesignEngine._create_design",
            side_effect=PluginProcessException("Create design failed", 500),
        )

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == "Create design failed"
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    @pytest.mark.parametrize(
        "status_code, error_message",
        (
            (400, "Bad Request"),
            (404, "Not Found"),
            (500, "Internal Server Error"),
        ),
    )
    def test_create_layout_design_error_case_HTTP_error(self, layout_apply_configs, mocker, status_code, error_message):
        """Error case: returned HTTP 500 by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        resp = requests.Response()
        resp.status_code = status_code
        resp.headers["Content-Type"] = "application/json"
        resp._content = json.dumps({"code": "E50001", "message": error_message}).encode("utf-8")
        mo = mocker.patch("common.api.BaseApiClient._post", return_value=resp)

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == f"E50001: {error_message}"
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    def test_create_layout_design_error_case_HTTP_502(self, layout_apply_configs, mocker):
        """Error case: returned HTTP 502 by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        resp = requests.Response()
        resp.status_code = 502
        resp.headers["Content-Type"] = "application/json"
        resp._content = json.dumps({"code": "E50001", "message": "Bad Gateway"}).encode("utf-8")
        mo = mocker.patch("common.api.BaseApiClient._post", return_value=resp)

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == "Error was returned from design engine. status_code: 502"
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    def test_create_layout_design_error_case_invalid_response(self, layout_apply_configs, mocker):
        """Error case: invalid response by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        resp = requests.Response()
        resp.status_code = 400
        resp.headers["Content-Type"] = "application/json"
        resp._content = json.dumps({"Invalid": "response"}).encode("utf-8")
        mo = mocker.patch("common.api.BaseApiClient._post", return_value=resp)

        engine.create_layout_design(args)

        assert mo.call_count == 1

    def test_create_layout_design_error_case_not_json(self, layout_apply_configs, mocker):
        """Error case: not JSON response by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        resp = requests.Response()
        resp.status_code = 500
        resp.headers["Content-Type"] = "text/html"
        resp._content = b"<html>Internal Server Error</html>"
        mo = mocker.patch("common.api.BaseApiClient._post", return_value=resp)

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == "Error was returned from design engine. status_code: 500"
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    def test_create_layout_design_error_case_connection_error(self, layout_apply_configs, mocker):
        """Error case: connection error by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        mo = mocker.patch(
            "common.api.BaseApiClient._post",
            side_effect=requests.exceptions.ConnectionError("Connection error"),
        )

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert (
            engine.cause
            == "Error was returned from design engine. Failed to connect to http://localhost:8013/cdim/api/v1"
        )
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    def test_create_layout_design_error_case_timeout(self, layout_apply_configs, mocker):
        """Error case: timeout by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        mo = mocker.patch(
            "common.api.BaseApiClient._post",
            side_effect=requests.exceptions.Timeout("Timeout error"),
        )

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == "Timeout error"
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    def test_create_layout_design_error_case_unexpected_exception(self, layout_apply_configs, mocker):
        """Error case: unexpected exception by RequestLayoutApply.request_migration_procedures"""
        engine = SampleDesignEngine(layout_apply_configs)

        args = {"targetNodeIDs": [], "resources": [], "serviceSetRequestResources": []}
        mo = mocker.patch(
            "common.api.BaseApiClient._post",
            side_effect=Exception("Unexpected error"),
        )

        engine.create_layout_design(args)

        assert mo.call_count == 1

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.cause == "Unexpected error"
        assert engine.design == {}
        assert engine.procedures == []
        assert engine.startedAt == ""
        assert engine.endedAt != ""

    @pytest.mark.parametrize(
        "args,expected_response",
        [
            (
                {
                    "serviceSetRequestResources": [],
                    "resources": [],
                    "targetNodeIDs": ["node1", "node2", "node3"],
                    "partialDesign": True,
                },
                {
                    "targetNodeIDs": ["node1", "node2", "node3"],
                    "desiredLayout": {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]},
                },
            ),
            (
                {
                    "serviceSetRequestResources": [],
                    "resources": [],
                    "targetNodeIDs": ["node1", "node2", "node3"],
                    "partialDesign": False,
                },
                {"desiredLayout": {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]}},
            ),
            (
                {"serviceSetRequestResources": [], "resources": [], "targetNodeIDs": [""], "partialDesign": True},
                {"targetNodeIDs": [""], "desiredLayout": {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]}},
            ),
            (
                {"serviceSetRequestResources": [], "resources": [], "targetNodeIDs": [""], "partialDesign": False},
                {"desiredLayout": {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]}},
            ),
            (
                {"serviceSetRequestResources": [], "resources": [], "targetNodeIDs": [], "partialDesign": True},
                {"targetNodeIDs": [], "desiredLayout": {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]}},
            ),
            (
                {"serviceSetRequestResources": [], "resources": [], "targetNodeIDs": [], "partialDesign": False},
                {"desiredLayout": {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]}},
            ),
        ],
    )
    def test_create_request_data_normal_case_target_node_id_pattern(
        self, layout_apply_configs, args, expected_response
    ):
        """Test _create_request_data with various targetNodeIDs patterns"""
        engine = SampleDesignEngine(layout_apply_configs)

        design = {"nodes": [{"device": {"cpu": {"deviceIDs": ["cpu1"]}}}]}
        response_data = engine._create_request_data(args.get("partialDesign"), args.get("targetNodeIDs"), design)

        assert expected_response == response_data

    def test_get_design_result_normal_case_completed(self, layout_apply_configs):
        """Normal case for get_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.status = "COMPLETED"
        engine.designID = "test_design_003"
        result = engine.get_design_result(engine.designID)

        expected_result = {
            "status": "COMPLETED",
            "requestID": "",
            "startedAt": "",
            "endedAt": "",
            "design": {},
            "conditions": {},
            "procedures": [],
        }

        assert result == expected_result

    def test_get_design_result_normal_case_failed(self, layout_apply_configs):
        """Normal case for get_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.status = "FAILED"
        engine.designID = "test_design_003"
        result = engine.get_design_result(engine.designID)

        expected_result = {
            "status": "FAILED",
            "requestID": "",
            "startedAt": "",
            "endedAt": "",
            "cause": "",
            "design": {},
            "conditions": {},
            "procedures": [],
        }

        assert result == expected_result

    def test_get_design_result_design_id_mismatch(self, layout_apply_configs):
        """Error case: design ID mismatch for get_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.designID = "existing_design"

        try:
            _ = engine.get_design_result("different_design")
        except PluginProcessException as err:
            assert str(err) == "Error was returned from design engine. Design ID not found."
            assert err.status_code == 404

    def test_get_design_result_empty_design_id(self, layout_apply_configs):
        """Error case: designID is empty for get_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.designID = ""

        try:
            _ = engine.get_design_result("")
        except PluginProcessException as err:
            assert str(err) == "Error was returned from design engine. Design ID not found."
            assert err.status_code == 404

    def test_get_all_design_result_normal_case_completed(self, layout_apply_configs):
        """Normal case for get_all_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.designID = "test_design_003"
        engine.status = "COMPLETED"
        result = engine.get_all_design_result()

        expected_result = {
            "count": 1,
            "totalCount": 1,
            "designs": [
                {
                    "id": engine.designID,
                    "status": "COMPLETED",
                    "requestID": "",
                    "startedAt": "",
                    "endedAt": "",
                    "design": {},
                    "conditions": {},
                    "procedures": [],
                }
            ],
        }

        assert result == expected_result

    def test_get_all_design_result_normal_case_failed(self, layout_apply_configs):
        """Normal case for get_all_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.designID = "test_design_003"
        engine.status = "FAILED"
        result = engine.get_all_design_result()

        expected_result = {
            "count": 1,
            "totalCount": 1,
            "designs": [
                {
                    "id": engine.designID,
                    "status": "FAILED",
                    "requestID": "",
                    "startedAt": "",
                    "endedAt": "",
                    "cause": "",
                    "design": {},
                    "conditions": {},
                    "procedures": [],
                }
            ],
        }

        assert result == expected_result

    def test_get_all_design_result_normal_case_empty_design_id(self, layout_apply_configs):
        """Normal case for get_all_design_result"""
        engine = SampleDesignEngine(layout_apply_configs)
        engine.designID = ""
        result = engine.get_all_design_result()

        expected_result = {"count": 0, "totalCount": 0, "designs": []}

        assert result == expected_result

    def test_set_design_in_progress_normal_case(self, layout_apply_configs):
        """Normal case for set_design_in_progress"""
        engine = SampleDesignEngine(layout_apply_configs)
        design_id = "test_design_id"
        request_id = "test_request_id"
        engine.set_design_in_progress(design_id, request_id)

        assert engine.status == "IN_PROGRESS"
        assert engine.designID == design_id
        assert engine.requestID == request_id
        assert engine.startedAt != ""
        assert engine.endedAt == ""
        assert engine.cause == ""
        assert engine.design == {}
        assert engine.conditions == {}
        assert engine.procedures == []

    def test_set_design_in_progress_error_case(self, layout_apply_configs):
        """Error case: design process already in progress"""
        engine = SampleDesignEngine(layout_apply_configs)
        design_id = "test_design_empty"
        request_id = "test_request_id"
        engine.set_design_in_progress(design_id, request_id)

        assert engine.status == "IN_PROGRESS"

        try:
            engine.set_design_in_progress(design_id, request_id)
        except PluginProcessException as err:
            assert (
                str(err)
                == "Error was returned from design engine. Concurrent execution of design processes is not allowed."
            )
            assert err.status_code == 500

    def test_set_design_failed_normal_case(self, layout_apply_configs):
        """Normal case for set_design_failed"""
        engine = SampleDesignEngine(layout_apply_configs)
        cause = "Test failure reason"
        engine._set_design_failed(cause)

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "FAILED"
        assert engine.startedAt == ""
        assert engine.endedAt != ""
        assert engine.cause == cause
        assert engine.design == {}
        assert engine.conditions == {}
        assert engine.procedures == []

    def test_set_design_completed_normal_case(self, layout_apply_configs):
        """Normal case for set_design_completed"""
        engine = SampleDesignEngine(layout_apply_configs)
        design = {"nodes": []}
        procedures = [{"operationID": 1}]
        engine._set_design_completed(design, procedures)

        assert engine.designID == ""
        assert engine.requestID == ""
        assert engine.status == "COMPLETED"
        assert engine.startedAt == ""
        assert engine.endedAt != ""
        assert engine.design == {"nodes": []}
        assert engine.conditions == {}
        assert engine.procedures == [{"operationID": 1}]

    def test_create_design_normal_case_service_set_request_resources_empty(self, layout_apply_configs):
        """Normal case for _create_design with empty serviceSetRequestResources"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": ["node1", "node2"],
            "resources": [{"device": {"deviceID": "cpu-001", "type": "CPU", "architecture": "x86"}}],
            "serviceSetRequestResources": [],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert design == {"nodes": []}

    def test_create_design_normal_case_append_node(self, layout_apply_configs):
        """Normal case for _create_design that successfully creates and appends nodes"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [
                {"device": {"deviceID": "cpu1", "type": "CPU"}},
                {"device": {"deviceID": "mem1", "type": "memory"}},
                {"device": {"deviceID": "mem2", "type": "memory"}},
                {"device": {"deviceID": "str1", "type": "storage"}},
                {"device": {"deviceID": "nic1", "type": "networkInterface"}},
                {"device": {"deviceID": "gpu1", "type": "GPU"}},
            ],
            "serviceSetRequestResources": [
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service1",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance1",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                        "storage": {"sizeGB": 100},
                                        "networkInterface": {"bitRate": 100},
                                        "gpu": [{"architecture": "x86"}],
                                    }
                                ]
                            },
                        }
                    ]
                }
            ],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert design == {
            "nodes": [
                {
                    "spec": 0,
                    "averageEnergyWatts": 0,
                    "constructTime": 0,
                    "destructTime": 0,
                    "services": [{"id": "service1", "requestInstanceID": "instance1"}],
                    "device": {
                        "cpu": {"deviceIDs": ["cpu1"]},
                        "memory": {"deviceIDs": ["mem1"]},
                        "storage": {"deviceIDs": ["str1"]},
                        "networkInterface": {"deviceIDs": ["nic1"]},
                        "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "instance1", "index": 0}]}],
                    },
                }
            ]
        }

    def test_create_design_multiple_service_set_request_resources(self, layout_apply_configs):
        """Test with multiple serviceSetRequestResources"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [
                {"device": {"deviceID": "cpu1", "type": "CPU"}},
                {"device": {"deviceID": "cpu2", "type": "CPU"}},
                {"device": {"deviceID": "cpu3", "type": "CPU"}},
                {"device": {"deviceID": "cpu4", "type": "CPU"}},
                {"device": {"deviceID": "mem1", "type": "memory"}},
                {"device": {"deviceID": "mem2", "type": "memory"}},
                {"device": {"deviceID": "mem3", "type": "memory"}},
                {"device": {"deviceID": "mem4", "type": "memory"}},
                {"device": {"deviceID": "str1", "type": "storage"}},
                {"device": {"deviceID": "str2", "type": "storage"}},
                {"device": {"deviceID": "str3", "type": "storage"}},
                {"device": {"deviceID": "str4", "type": "storage"}},
                {"device": {"deviceID": "nic1", "type": "networkInterface"}},
                {"device": {"deviceID": "nic2", "type": "networkInterface"}},
                {"device": {"deviceID": "nic3", "type": "networkInterface"}},
                {"device": {"deviceID": "nic4", "type": "networkInterface"}},
                {"device": {"deviceID": "gpu1", "type": "GPU"}},
                {"device": {"deviceID": "gpu2", "type": "GPU"}},
                {"device": {"deviceID": "gpu3", "type": "GPU"}},
                {"device": {"deviceID": "gpu4", "type": "GPU"}},
            ],
            "serviceSetRequestResources": [
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service1",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance1",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                    },
                                    {
                                        "requestInstanceID": "instance2",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                        "storage": {"sizeGB": 100},
                                        "networkInterface": {"bitRate": 100},
                                        "gpu": [{"architecture": "x86"}],
                                    },
                                ]
                            },
                        }
                    ]
                },
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service2",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance3",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                        "storage": {"sizeGB": 100},
                                        "networkInterface": {"bitRate": 100},
                                    }
                                ]
                            },
                        }
                    ]
                },
            ],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert len(design["nodes"]) == 3

        node1 = design["nodes"][0]  # instance1: cpu + memory
        node2 = design["nodes"][1]  # instance2: cpu + memory + storage + networkInterface + gpu
        node3 = design["nodes"][2]  # instance3: cpu + memory + storage + networkInterface

        assert node1["services"][0]["id"] == "service1"
        assert node1["services"][0]["requestInstanceID"] == "instance1"
        assert node1["device"] == {"cpu": {"deviceIDs": ["cpu1"]}, "memory": {"deviceIDs": ["mem1"]}}
        assert node2["services"][0]["id"] == "service1"
        assert node2["services"][0]["requestInstanceID"] == "instance2"
        assert node2["device"] == {
            "cpu": {"deviceIDs": ["cpu2"]},
            "memory": {"deviceIDs": ["mem2"]},
            "storage": {"deviceIDs": ["str1"]},
            "networkInterface": {"deviceIDs": ["nic1"]},
            "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "instance2", "index": 0}]}],
        }
        assert node3["services"][0]["id"] == "service2"
        assert node3["services"][0]["requestInstanceID"] == "instance3"
        assert node3["device"] == {
            "cpu": {"deviceIDs": ["cpu3"]},
            "memory": {"deviceIDs": ["mem3"]},
            "storage": {"deviceIDs": ["str2"]},
            "networkInterface": {"deviceIDs": ["nic2"]},
        }

    def test_create_design_multiple_service_set_request_resources_with_nonremovable_devices(self, layout_apply_configs):
        """Test with multiple serviceSetRequestResources including nonRemovable devices"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [
                {
                    "device": {
                        "deviceID": "cpu1",
                        "type": "CPU",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "str4"}]},
                    }
                },
                {
                    "device": {
                        "deviceID": "cpu2",
                        "type": "CPU",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "mem2"}, {"deviceID": "str2"}]},
                    }
                },
                {
                    "device": {
                        "deviceID": "cpu3",
                        "type": "CPU",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "mem3"}, {"deviceID": "str1"}]},
                    }
                },
                {"device": {"deviceID": "cpu4", "type": "CPU"}},
                {"device": {"deviceID": "mem1", "type": "memory"}},
                {
                    "device": {
                        "deviceID": "mem2",
                        "type": "memory",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    }
                },
                {
                    "device": {
                        "deviceID": "mem3",
                        "type": "memory",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu3"}]},
                    }
                },
                {"device": {"deviceID": "mem4", "type": "memory"}},
                {
                    "device": {
                        "deviceID": "str1",
                        "type": "storage",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu3"}]},
                    }
                },
                {
                    "device": {
                        "deviceID": "str2",
                        "type": "storage",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    }
                },
                {"device": {"deviceID": "str3", "type": "storage"}},
                {
                    "device": {
                        "deviceID": "str4",
                        "type": "storage",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    }
                },
                {"device": {"deviceID": "nic1", "type": "networkInterface"}},
                {"device": {"deviceID": "nic2", "type": "networkInterface"}},
                {"device": {"deviceID": "nic3", "type": "networkInterface"}},
                {"device": {"deviceID": "nic4", "type": "networkInterface"}},
                {"device": {"deviceID": "gpu1", "type": "GPU"}},
                {"device": {"deviceID": "gpu2", "type": "GPU"}},
                {"device": {"deviceID": "gpu3", "type": "GPU"}},
                {"device": {"deviceID": "gpu4", "type": "GPU"}},
            ],
            "serviceSetRequestResources": [
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service1",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance1",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                    },
                                    {
                                        "requestInstanceID": "instance2",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                        "storage": {"sizeGB": 100},
                                        "networkInterface": {"bitRate": 100},
                                        "gpu": [{"architecture": "x86"}],
                                    },
                                ]
                            },
                        }
                    ]
                },
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service2",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance3",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                        "storage": {"sizeGB": 100},
                                        "networkInterface": {"bitRate": 100},
                                    }
                                ]
                            },
                        }
                    ]
                },
            ],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert len(design["nodes"]) == 3

        node1 = design["nodes"][0]  # instance1: cpu + memory + storage
        node2 = design["nodes"][1]  # instance2: cpu + memory + storage + networkInterface + gpu
        node3 = design["nodes"][2]  # instance3: cpu + memory + storage + networkInterface

        # Node1: memory(mem1) is allocated as unrequested nonRemovableDevices, storage(str4) is allocated to fulfill required resources
        assert node1["services"][0]["id"] == "service1"
        assert node1["services"][0]["requestInstanceID"] == "instance1"
        assert node1["device"] == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": ["mem1"]},
            "storage": {"deviceIDs": ["str4"]},
        }

        # Node2: memory(mem2) and storage(str2) are allocated as nonRemovableDevices, networkInterface(nic4) and GPU(gpu4) are allocated to fulfill required resources
        assert node2["services"][0]["id"] == "service1"
        assert node2["services"][0]["requestInstanceID"] == "instance2"
        assert node2["device"] == {
            "cpu": {"deviceIDs": ["cpu2"]},
            "memory": {"deviceIDs": ["mem2"]},
            "storage": {"deviceIDs": ["str2"]},
            "networkInterface": {"deviceIDs": ["nic1"]},
            "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "instance2", "index": 0}]}],
        }

        # Node3: memory(mem3) and storage(str1) are allocated as nonRemovableDevices, networkInterface(nic3) is allocated to fulfill required resources
        assert node3["services"][0]["id"] == "service2"
        assert node3["services"][0]["requestInstanceID"] == "instance3"
        assert node3["device"] == {
            "cpu": {"deviceIDs": ["cpu3"]},
            "memory": {"deviceIDs": ["mem3"]},
            "storage": {"deviceIDs": ["str1"]},
            "networkInterface": {"deviceIDs": ["nic2"]},
        }

    def test_create_design_service_set_request_resources_with_nonremovable_devices(self, layout_apply_configs):
        """Test with serviceSetRequestResources including nonRemovable devices"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [
                {
                    "device": {
                        "deviceID": "mem1",
                        "type": "memory",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    }
                },
                {
                    "device": {
                        "deviceID": "mem2",
                        "type": "memory",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    }
                },
                {"device": {"deviceID": "mem3", "type": "memory"}},
                {
                    "device": {
                        "deviceID": "cpu1",
                        "type": "CPU",
                        "constraints": {"nonRemovableDevices": [{"deviceID": "mem1"}, {"deviceID": "mem2"}]},
                    }
                },
                {"device": {"deviceID": "mem4", "type": "memory"}},
                {"device": {"deviceID": "str1", "type": "storage"}},
                {"device": {"deviceID": "nic1", "type": "networkInterface"}},
                {"device": {"deviceID": "gpu1", "type": "GPU"}},
            ],
            "serviceSetRequestResources": [
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service1",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance1",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                        "storage": {"sizeGB": 100},
                                        "networkInterface": {"bitRate": 100},
                                        "gpu": [{"architecture": "x86"}],
                                    }
                                ]
                            },
                        }
                    ]
                }
            ],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert len(design["nodes"]) == 1

        node1 = design["nodes"][0]

        assert node1["services"][0]["id"] == "service1"
        assert node1["services"][0]["requestInstanceID"] == "instance1"
        assert node1["device"] == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": ["mem1"]},
            "storage": {"deviceIDs": ["str1"]},
            "networkInterface": {"deviceIDs": ["nic1"]},
            "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "instance1", "index": 0}]}],
        }

    def test_create_design_normal_case_not_service_id(self, layout_apply_configs):
        """Normal case for _create_design that successfully creates and appends nodes"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [{"device": {"deviceID": "cpu1", "type": "CPU"}}],
            "serviceSetRequestResources": [{"serviceRequestResources": [{"serviceID": ""}]}],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert design == {"nodes": []}

    def test_create_design_normal_case_not_resource(self, layout_apply_configs):
        """Normal case for _create_design that successfully creates and appends nodes"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [{"device": {"deviceID": "cpu1", "type": "CPU"}}],
            "serviceSetRequestResources": [{"serviceRequestResources": [{"serviceID": "service1", "resource": {}}]}],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert design == {"nodes": []}

    def test_create_design_normal_case_not_instances(self, layout_apply_configs):
        """Normal case for _create_design that successfully creates and appends nodes"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [{"device": {"deviceID": "cpu1", "type": "CPU"}}],
            "serviceSetRequestResources": [
                {"serviceRequestResources": [{"serviceID": "service1", "resource": {"instances": []}}]}
            ],
        }
        design = engine._create_design(args["serviceSetRequestResources"], args["resources"])

        assert design == {"nodes": []}

    def test_create_design_normal_case_exception(self, layout_apply_configs):
        """Normal case for _create_design that successfully creates and appends nodes"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [{"device": {"deviceID": "cpu1", "type": "CPU"}}],
            "serviceSetRequestResources": [
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service1",
                            "resource": {
                                "instances": [
                                    {
                                        "requestInstanceID": "instance1",
                                        "cpu": {"architecture": "x86"},
                                        "memory": {"sizeGB": 4},
                                    }
                                ]
                            },
                        }
                    ]
                }
            ],
        }
        try:
            engine._create_design(args["serviceSetRequestResources"], args["resources"])
            assert False
        except PluginProcessException as err:
            assert (
                str(err)
                == "Error was returned from design engine. Design request needs more available memory resources."
            )
            assert err.status_code == 500

    def test_extract_instances_normal_case_not_key(self, layout_apply_configs):
        """Normal case for _extract_instances with various invalid cases"""
        engine = SampleDesignEngine(layout_apply_configs)
        args = {
            "targetNodeIDs": [],
            "resources": [{"device": {"deviceID": "cpu1", "type": "CPU"}}],
            "serviceSetRequestResources": [
                {"serviceRequestResources": []},
                {"serviceRequestResources": [{"serviceID": ""}]},
                {"serviceRequestResources": [{"serviceID": "service1", "resource": {}}]},
                {"serviceRequestResources": [{"serviceID": "service1", "resource": {"instances": []}}]},
                {
                    "serviceRequestResources": [
                        {"serviceID": "service1", "resource": {"instances": [{"requestInstanceID": ""}]}}
                    ]
                },
                {
                    "serviceRequestResources": [
                        {
                            "serviceID": "service1",
                            "resource": {
                                "instances": [{"requestInstanceID": "instance1", "cpu": {"architecture": "x86"}}]
                            },
                        }
                    ]
                },
            ],
        }
        instances = list(engine._extract_instances(args["serviceSetRequestResources"]))

        assert instances == [
            ("service1", {"requestInstanceID": "instance1", "cpu": {"architecture": "x86"}}, "instance1")
        ]

    def test_create_node_from_instance_exception_not_cpu_resouces(self, layout_apply_configs):
        """Error case for _create_node_from_instance with missing CPU resources"""
        engine = SampleDesignEngine(layout_apply_configs)
        instance = {"requestInstanceID": "instance1", "cpu": {"architecture": "x86"}}
        resources = [{"device": {"deviceID": "mem1", "type": "memory"}}]
        try:
            engine._create_node_from_instance("service1", instance, "instance1", resources)
            assert False
        except PluginProcessException as err:
            assert (
                str(err) == "Error was returned from design engine. Design request needs more available cpu resources."
            )
            assert err.status_code == 500

    def test_create_node_from_instance_exception_not_nic_resources(self, layout_apply_configs):
        """Error case for _create_node_from_instance with missing NIC resources"""
        engine = SampleDesignEngine(layout_apply_configs)
        instance = {"requestInstanceID": "instance1", "networkInterface": {"bitRate": "1000"}}
        resources = [{"device": {"deviceID": "mem1", "type": "memory"}}]
        try:
            engine._create_node_from_instance("service1", instance, "instance1", resources)
            assert False
        except PluginProcessException as err:
            assert (
                str(err)
                == "Error was returned from design engine. Design request needs more available networkInterface resources."
            )
            assert err.status_code == 500

    def test_cleanup_empty_devices_normal_case_memory_and_gpu(self, layout_apply_configs):
        """Normal case for _cleanup_empty_devices with memory and gpu resources"""
        engine = SampleDesignEngine(layout_apply_configs)
        device_data = {
            "cpu": {"deviceIDs": ["id1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": ["id2"]},
            "networkInterface": {"deviceIDs": ["id3"]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        engine._cleanup_empty_devices(device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["id1"]},
            "storage": {"deviceIDs": ["id2"]},
            "networkInterface": {"deviceIDs": ["id3"]},
        }

    def test_allocate_cpu_normal_case_not_cpu_device(self, layout_apply_configs):
        """Normal case for _allocate_cpu with not CPU device available"""
        engine = SampleDesignEngine(layout_apply_configs)
        cpu_req = {"architecture": "x86"}
        device_data = {
            "cpu": {"deviceIDs": [""]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "cpu1", "type": "CPU"}},
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "", "type": "CPU"}},
            {"device": {"deviceID": None, "type": "CPU"}},
            {},
        ]
        engine._allocate_cpu(cpu_req, resources, device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        assert resources == [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "", "type": "CPU"}},
            {"device": {"deviceID": None, "type": "CPU"}},
            {},
        ]

    def test_allocate_cpu_error_case_not_cpu(self, layout_apply_configs):
        """Normal case for _allocate_cpu with not CPU resource"""
        engine = SampleDesignEngine(layout_apply_configs)
        cpu_req = {"architecture": "x86"}
        device_data = {
            "cpu": {"deviceIDs": [""]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "", "type": "CPU"}},
            {"device": {"deviceID": None, "type": "CPU"}},
            {},
        ]
        try:
            engine._allocate_cpu(cpu_req, resources, device_data)
            assert False
        except PluginProcessException as err:
            assert (
                str(err) == "Error was returned from design engine. Design request needs more available cpu resources."
            )
            assert err.status_code == 500

    def test_allocate_nonremovable_devices_normal_case(self, layout_apply_configs):
        """Normal case for _allocate_nonremovable_devices"""
        engine = SampleDesignEngine(layout_apply_configs)
        cpu_device = {
            "deviceID": "cpu1",
            "constraints": {
                "nonRemovableDevices": [
                    {"deviceID": "mem1"},
                    {"deviceID": ""},
                    {"deviceID": "str1"},
                    {"deviceID": "nic1"},
                    {"deviceID": "gpu1"},
                    {"deviceID": "fpga1"},
                ]
            },
            "type": "CPU",
        }
        resources = [
            {
                "device": {
                    "deviceID": "mem1",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    "type": "memory",
                }
            },
            {"device": {"deviceID": "mem2", "type": "memory"}},
            {
                "device": {
                    "deviceID": "str1",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    "type": "storage",
                }
            },
            {
                "device": {
                    "deviceID": "cpu1",
                    "constraints": {
                        "nonRemovableDevices": [
                            {"deviceID": "mem1"},
                            {"deviceID": ""},
                            {"deviceID": "str1"},
                            {"deviceID": "nic1"},
                            {"deviceID": "gpu1"},
                            {"deviceID": "fpga1"},
                        ]
                    },
                    "type": "CPU",
                }
            },
            {
                "device": {
                    "deviceID": "nic1",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    "type": "networkInterface",
                }
            },
            {
                "device": {
                    "deviceID": "gpu1",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    "type": "GPU",
                }
            },
            {
                "device": {
                    "deviceID": "fpga1",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    "type": "fpga",
                }
            },
            {},
        ]
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        engine._allocate_nonremovable_devices(cpu_device, resources, device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": ["mem1"]},
            "storage": {"deviceIDs": ["str1"]},
            "networkInterface": {"deviceIDs": ["nic1"]},
            "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        assert resources == [
            {"device": {"deviceID": "mem2", "type": "memory"}},
            {
                "device": {
                    "deviceID": "cpu1",
                    "constraints": {
                        "nonRemovableDevices": [
                            {"deviceID": "mem1"},
                            {"deviceID": ""},
                            {"deviceID": "str1"},
                            {"deviceID": "nic1"},
                            {"deviceID": "gpu1"},
                            {"deviceID": "fpga1"},
                        ]
                    },
                    "type": "CPU",
                }
            },
            {
                "device": {
                    "deviceID": "fpga1",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu1"}]},
                    "type": "fpga",
                }
            },
            {},
        ]

    def test_allocate_remaining_devices_normal_case(self, layout_apply_configs):
        """Normal case for _allocate_remaining_devices"""
        engine = SampleDesignEngine(layout_apply_configs)
        memory_req = {"sizeGB": 4}
        storage_req = {"sizeGB": 100}
        nic_req = {"bitRate": 1000}
        gpu_req = {"architecture": "x86"}
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {"device": {"deviceID": "nic1", "type": "networkInterface"}},
            {"device": {"deviceID": "gpu1", "type": "GPU"}},
            {},
        ]
        engine._allocate_remaining_devices(memory_req, storage_req, nic_req, gpu_req, resources, device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": ["mem1"]},
            "storage": {"deviceIDs": ["str1"]},
            "networkInterface": {"deviceIDs": ["nic1"]},
            "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        assert resources == [{}]

    def test_allocate_remaining_devices_no_req_case(self, layout_apply_configs):
        """Test _allocate_remaining_devices with no resource requirements"""
        engine = SampleDesignEngine(layout_apply_configs)
        memory_req = {}
        storage_req = {}
        nic_req = {}
        gpu_req = {}
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [{"device": {"deviceID": "nic1", "type": "networkInterface"}}, {}]
        engine._allocate_remaining_devices(memory_req, storage_req, nic_req, gpu_req, resources, device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        assert resources == [{"device": {"deviceID": "nic1", "type": "networkInterface"}}, {}]

    def test_allocate_device_type_normal_case(self, layout_apply_configs):
        """Normal case for _allocate_device_type"""
        engine = SampleDesignEngine(layout_apply_configs)
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {"device": {"deviceID": "nic1", "type": "networkInterface"}},
            {
                "device": {
                    "deviceID": "nic2",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    "type": "networkInterface",
                }
            },
            {"device": {"deviceID": "", "type": "networkInterface"}},
            {"device": {"deviceID": "gpu1", "type": "GPU"}},
            {},
        ]
        engine._allocate_device_type("networkInterface", resources, device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": ["nic1"]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        assert resources == [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {
                "device": {
                    "deviceID": "nic2",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    "type": "networkInterface",
                }
            },
            {"device": {"deviceID": "", "type": "networkInterface"}},
            {"device": {"deviceID": "gpu1", "type": "GPU"}},
            {},
        ]

    def test_allocate_device_type_error_case_not_available_resources(self, layout_apply_configs):
        """Error case for _allocate_device_type"""
        engine = SampleDesignEngine(layout_apply_configs)
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {
                "device": {
                    "deviceID": "nic2",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    "type": "networkInterface",
                }
            },
            {"device": {"deviceID": "", "type": "networkInterface"}},
            {"device": {"deviceID": "gpu1", "type": "GPU"}},
            {},
        ]
        try:
            engine._allocate_device_type("networkInterface", resources, device_data)
            assert False
        except PluginProcessException as err:
            assert (
                str(err)
                == "Error was returned from design engine. Design request needs more available networkInterface resources."
            )
            assert err.status_code == 500

    def test_allocate_gpu_device_normal_case(self, layout_apply_configs):
        """Normal case for _allocate_gpu_device"""
        engine = SampleDesignEngine(layout_apply_configs)
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "gpu1", "type": "GPU"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {
                "device": {
                    "deviceID": "gpu2",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    "type": "GPU",
                }
            },
            {"device": {"deviceID": "", "type": "GPU"}},
            {},
        ]
        engine._allocate_gpu_device(resources, device_data)

        assert device_data == {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "gpu1", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        assert resources == [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {
                "device": {
                    "deviceID": "gpu2",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    "type": "GPU",
                }
            },
            {"device": {"deviceID": "", "type": "GPU"}},
            {},
        ]

    def test_allocate_gpu_device_error_case(self, layout_apply_configs):
        """Error case for _allocate_gpu_device"""
        engine = SampleDesignEngine(layout_apply_configs)
        device_data = {
            "cpu": {"deviceIDs": ["cpu1"]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": "request_instance_id", "index": 0}]}],
        }
        resources = [
            {"device": {"deviceID": "mem1", "type": "memory"}},
            {"device": {"deviceID": "str1", "type": "storage"}},
            {
                "device": {
                    "deviceID": "gpu2",
                    "constraints": {"nonRemovableDevices": [{"deviceID": "cpu2"}]},
                    "type": "GPU",
                }
            },
            {"device": {"deviceID": "", "type": "GPU"}},
            {},
        ]
        try:
            engine._allocate_gpu_device(resources, device_data)
            assert False
        except PluginProcessException as err:
            assert (
                str(err) == "Error was returned from design engine. Design request needs more available gpu resources."
            )
            assert err.status_code == 500

    def test_key_check(self, layout_apply_configs):
        """Test _key_check method"""
        engine = SampleDesignEngine(layout_apply_configs)
        args_1 = {
            "targetNodeIDs": ["node1", "node2"],
            "resources": [{"device": {"deviceID": "cpu1", "type": "CPU", "architecture": "x86"}}],
            "serviceSetRequestResources": [],
        }
        args_2 = {"targetNodeIDs": ["node1", "node2"], "serviceSetRequestResources": []}

        engine._key_check(args_1)

        try:
            engine._key_check(args_2)
            # Test fails if no exception is raised
            assert False
        except PluginProcessException as err:
            assert str(err) == "Error was returned from design engine. Invalid request body for new design request."
            assert err.status_code == 400

    def test_status_transition_cycle(self, layout_apply_configs, httpserver):
        """Test status transitions"""
        engine = SampleDesignEngine(layout_apply_configs)
        design_id = "design_1"
        request_id = "req_1"
        args = {
            "requestID": request_id,
            "targetNodeIDs": ["node1", "node2"],
            "resources": [{"device": {"deviceID": "cpu-001", "type": "CPU", "architecture": "x86"}}],
            "serviceSetRequestResources": [],
        }

        httpserver.expect_request("/cdim/api/v1/migration-procedures", method="POST").respond_with_json(
            {"procedures": [{"operationID": 1}]}, status=200
        )

        # Initial state
        assert engine.status == ""

        # To IN_PROGRESS
        engine.set_design_in_progress(design_id, request_id)
        assert engine.status == "IN_PROGRESS"

        # To COMPLETED
        engine.create_layout_design(args)
        assert engine.status == "COMPLETED"

        # Connection Error
        httpserver.stop()

        # To IN_PROGRESS
        engine.set_design_in_progress(design_id, request_id)
        assert engine.status == "IN_PROGRESS"

        # To FAILED
        engine.create_layout_design(args)
        assert engine.status == "FAILED"
        assert engine.cause != ""
