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
"""Sample Design Engine Module"""

import logging
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from typing import Iterator, Tuple

import requests
from common.exceptions import PluginProcessException

from plugins.sample_design_engine.layout_apply_consumer import RequestLayoutApply

logger = logging.getLogger("plugin_sample_engine")
logger_body = logging.getLogger("plugin_sample_engine_body")


class SampleDesignEngine:
    """Class for managing design results with singleton pattern"""

    instance = None
    _status_lock = threading.Lock()

    def __new__(cls, *args):
        """Create a new instance of the class"""
        with cls._status_lock:
            if cls.instance is None:
                cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self, layout_apply_configs) -> None:
        """Constructor

        Args:
            layout_apply_configs (object): Configuration file content data
        """
        if hasattr(self, "designID"):
            return

        self.layout_apply_uri = layout_apply_configs["uri"]
        self.layout_apply_timeout = layout_apply_configs["timeout"]

        self.status = ""
        self.requestID = ""
        self.startedAt = ""
        self.endedAt = ""
        self.cause = ""
        self.design = {}
        self.conditions = {}
        self.procedures = []
        self.designID = ""

    def create_layout_design(self, args: dict) -> None:
        """
        Execute design processing function

        Args:
            args (dict): Input information used for design processing

        """
        logger.info(f"create_layout_design is called. requestID: {args.get('requestID', '')}")
        logger_body.info(f"create_layout_design is called. args: {args}")

        try:
            self._key_check(args)
            design = self._create_design(args.get("serviceSetRequestResources"), args.get("resources"))
            layout_apply = RequestLayoutApply(logger, logger_body, self.layout_apply_uri, self.layout_apply_timeout)
            request_data = self._create_request_data(args.get("partialDesign"), args.get("targetNodeIDs"), design)
            resp_apply = layout_apply.request_migration_procedures(request_data)
            if resp_apply.status_code == HTTPStatus.OK.value:
                resp_apply_content = resp_apply.json()
                procedures = resp_apply_content["procedures"]
                self._set_design_completed(design, procedures)
            elif resp_apply.status_code in [
                HTTPStatus.BAD_REQUEST.value,
                HTTPStatus.NOT_FOUND.value,
                HTTPStatus.INTERNAL_SERVER_ERROR.value,
            ]:
                if "application/json" in resp_apply.headers["Content-Type"]:
                    resp_content = resp_apply.json()
                    if "code" in resp_content and "message" in resp_content:
                        self._set_design_failed(f"{resp_content['code']}: {resp_content['message']}")
                    else:
                        self._set_design_failed(
                            f"Error was returned from design engine. "
                            f"Code or message are null. status_code: {resp_apply.status_code}"
                        )
                else:
                    self._set_design_failed(
                        f"Error was returned from design engine. " f"status_code: {resp_apply.status_code}"
                    )
            else:
                self._set_design_failed(
                    f"Error was returned from design engine. " f"status_code: {resp_apply.status_code}"
                )
        except requests.ConnectionError as e:
            logger.error(f"ConnectionError: {e}")
            self._set_design_failed(
                f"Error was returned from design engine. " f"Failed to connect to {self.layout_apply_uri}"
            )
        except Exception as e:
            self._set_design_failed(str(e))

    def _create_request_data(self, partial_design: bool, target_node_ids: list, design: dict) -> dict:
        """Create request data for layout apply

        Args:
            partial_design (bool): Flag whether it is a partial design
            target_node_ids (list): List of target node IDs
            design (dict): Design data

        Returns:
            dict: Request data for layout apply
        """
        logger.info("_create_request_data is called.")

        if partial_design:
            return {"targetNodeIDs": target_node_ids, "desiredLayout": design}

        return {"desiredLayout": design}

    def get_design_result(self, design_id: str) -> dict:
        """
        Get design result

        Args:
            design_id (str): Design ID for retrieving design results

        Returns:
            dict: Design results

        """
        logger.info(f"get_design_result is called. design_id: {design_id}")

        with self._status_lock:
            if self.designID != design_id or self.designID == "":
                raise PluginProcessException(
                    "Error was returned from design engine. Design ID not found.",
                    HTTPStatus.NOT_FOUND.value,
                )

            result = {
                "status": self.status,
                "requestID": self.requestID,
                "startedAt": self.startedAt,
                "endedAt": self.endedAt,
                "cause": self.cause,
                "design": self.design,
                "conditions": self.conditions,
                "procedures": self.procedures,
            }

        if result["status"] != "FAILED":
            result.pop("cause")

        return result

    def get_all_design_result(self) -> dict:
        """
        Get all design results

        Returns:
            dict: All design results

        """
        logger.info("get_all_design_result is called.")

        with self._status_lock:
            if self.designID == "":
                return {"count": 0, "totalCount": 0, "designs": []}
            else:
                result = {
                    "count": 1,
                    "totalCount": 1,
                    "designs": [
                        {
                            "id": self.designID,
                            "status": self.status,
                            "requestID": self.requestID,
                            "startedAt": self.startedAt,
                            "endedAt": self.endedAt,
                            "cause": self.cause,
                            "design": self.design,
                            "conditions": self.conditions,
                            "procedures": self.procedures,
                        }
                    ],
                }

                if result["designs"][0]["status"] != "FAILED":
                    result["designs"][0].pop("cause")

                return result

    def set_design_in_progress(self, design_id: str, request_id: str = "") -> None:
        """
        Set design status to IN_PROGRESS when design request is made

        Raises:
            PluginProcessException: If the design process is already in progress

        """
        logger.info("set_design_in_progress is called.")

        with self._status_lock:
            if self.status == "IN_PROGRESS":
                raise PluginProcessException(
                    "Error was returned from design engine. Concurrent execution of design processes is not allowed.",
                    HTTPStatus.INTERNAL_SERVER_ERROR.value,
                )

            self.status = "IN_PROGRESS"
            self.designID = design_id
            self.requestID = request_id
            self.startedAt = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            self.endedAt = ""
            self.cause = ""
            self.design = {}
            self.conditions = {}
            self.procedures = []

        logger.debug(f"Design Started. designID: {self.designID}")
        logger_body.debug(
            f"Design Started. status: {self.status}, requestID: {self.requestID}, "
            f"startedAt: {self.startedAt}, endedAt: {self.endedAt}, "
            f"cause: {self.cause}, design: {self.design}, "
            f"conditions: {self.conditions}, procedures: {self.procedures}, designID: {self.designID}"
        )

    def _set_design_failed(self, cause: str) -> None:
        """Set design status to FAILED when design request fails

        Args:
            cause (str): Cause of failure
        """
        logger.info("set_design_failed is called.")

        with self._status_lock:
            self.status = "FAILED"
            self.cause = cause
            self.endedAt = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        logger.debug(f"Design Failed. designID: {self.designID}")
        logger_body.debug(
            f"Design Failed. status: {self.status}, requestID: {self.requestID}, "
            f"startedAt: {self.startedAt}, endedAt: {self.endedAt}, "
            f"cause: {self.cause}, design: {self.design}, "
            f"conditions: {self.conditions}, procedures: {self.procedures}, designID: {self.designID}"
        )

    def _set_design_completed(self, design: dict, procedures: list) -> None:
        """Set design status to COMPLETED when design request is completed

        Args:
            design (dict): Design result
            procedures (list): List of procedures
        """
        logger.info("set_design_completed is called.")

        with self._status_lock:
            self.design = design
            self.procedures = procedures
            self.status = "COMPLETED"
            self.endedAt = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        logger.debug(f"Design Completed. designID: {self.designID}")
        logger_body.debug(
            f"Design Completed. status: {self.status}, requestID: {self.requestID}, "
            f"startedAt: {self.startedAt}, endedAt: {self.endedAt}, "
            f"design: {self.design}, conditions: {self.conditions}, "
            f"procedures: {self.procedures}, designID: {self.designID}"
        )

    def _create_design(self, request_resources: list, resources: list) -> dict:
        """Create design dictionary

        Args:
            request_resources (list): List of request resources
            resources (list): List of resources

        Returns:
            dict: Created design dictionary
        """
        logger.info("_create_design is called.")

        if not request_resources:
            return {"nodes": []}

        node_list = []

        for service_id, instance, request_instance_id in self._extract_instances(request_resources):
            node = self._create_node_from_instance(service_id, instance, request_instance_id, resources)
            node_list.append(node)

        return {"nodes": node_list}

    def _extract_instances(self, request_resources: list[dict]) -> Iterator[Tuple[str, dict, str]]:
        """Extract valid instance information

        Args:
            request_resources (list): List of service set request resources

        Yields:
            tuple: Combination of (service_id, instance, request_instance_id)
        """
        logger.info("_extract_instances is called.")

        for service_set in request_resources:
            service_request_resources = service_set.get("serviceRequestResources", [])
            if not service_request_resources:
                continue

            for service_request in service_request_resources:
                yield from self._extract_instances_from_service_request(service_request)

    def _extract_instances_from_service_request(self, service_request: dict) -> Iterator[Tuple[str, dict, str]]:
        """Extract valid instances from a single service request

        Args:
            service_request (dict): Single service request

        Yields:
            tuple: Combination of (service_id, instance, request_instance_id)
        """
        service_id = service_request.get("serviceID", "")
        if not service_id:
            return

        resource = service_request.get("resource", {})
        if not resource:
            return

        instances = resource.get("instances", [])
        if not instances:
            return

        for instance in instances:
            request_instance_id = instance.get("requestInstanceID", "")
            if not request_instance_id:
                continue

            yield service_id, instance, request_instance_id

    def _create_node_from_instance(
        self, service_id: str, instance: dict, request_instance_id: str, resources: list
    ) -> dict:
        """Create a node from instance

        Args:
            service_id (str): Service ID
            instance (dict): Instance information
            request_instance_id (str): Request instance ID
            resources (list): List of available resources

        Returns:
            dict: Created node
        """
        logger.info("_create_node_from_instance is called.")

        cpu_req = instance.get("cpu", {})
        memory_req = instance.get("memory", {})
        storage_req = instance.get("storage", {})
        gpu_req = instance.get("gpu", [])
        nic_req = instance.get("networkInterface", {})

        device_data = {
            "cpu": {"deviceIDs": [""]},
            "memory": {"deviceIDs": [""]},
            "storage": {"deviceIDs": [""]},
            "networkInterface": {"deviceIDs": [""]},
            "gpu": [{"deviceID": "", "requests": [{"requestInstanceID": request_instance_id, "index": 0}]}],
        }

        self._allocate_cpu(cpu_req, resources, device_data)
        self._allocate_remaining_devices(memory_req, storage_req, gpu_req, nic_req, resources, device_data)

        self._cleanup_empty_devices(device_data)

        return {
            "spec": 0,
            "averageEnergyWatts": 0,
            "constructTime": 0,
            "destructTime": 0,
            "services": [{"id": service_id, "requestInstanceID": request_instance_id}],
            "device": device_data,
        }

    def _cleanup_empty_devices(self, device_data: dict) -> None:
        """Remove empty device types

        Args:
            device_data (dict): Device data dictionary
        """
        logger.info("_cleanup_empty_devices is called.")

        keys_to_delete = []
        for device_type, device_info in device_data.items():
            if device_type == "gpu":
                if device_info[0]["deviceID"] == "":
                    keys_to_delete.append(device_type)
            else:
                if device_info["deviceIDs"][0] == "":
                    keys_to_delete.append(device_type)

        for device_type in keys_to_delete:
            del device_data[device_type]

    def _allocate_cpu(self, cpu_req: dict, resources: list, device_data: dict) -> None:
        """Allocate CPU devices and their built-in devices

        Args:
            cpu_req (dict): CPU requirement information
            resources (list): List of available resources
            device_data (dict): Device data dictionary (stores allocation results)

        Raises:
            PluginProcessException: When no available CPU is found
        """
        logger.info("_allocate_cpu is called.")

        if not cpu_req:
            return

        for i, resource in enumerate(resources):
            device = resource.get("device")
            if device is None:
                continue

            device_id = device.get("deviceID")
            if device.get("type") == "CPU" and device_id is not None and device_id != "":
                device_data["cpu"]["deviceIDs"][0] = device_id
                resources.pop(i)
                self._allocate_nonremovable_devices(device, resources, device_data)

                return

        self._raise_resource_not_found_exception("cpu")

    def _allocate_nonremovable_devices(self, cpu_device: dict, resources: list, device_data: dict) -> None:
        """Allocate nonremovable devices

        Args:
            cpu_device (dict): CPU device information containing constraints
            resources (list): List of available resources
            device_data (dict): Device data dictionary (stores allocation results)
        """
        logger.info("_allocate_nonremovable_devices is called.")

        non_removable_devices = cpu_device.get("constraints", {}).get("nonRemovableDevices", [])

        if not non_removable_devices:
            return

        non_removable_device_ids = self._extract_nonremovable_device_ids(non_removable_devices)
        self._allocate_devices_by_ids(non_removable_device_ids, resources, device_data)

    def _extract_nonremovable_device_ids(self, non_removable_devices: list) -> list:
        """Extract device IDs from nonremovable devices list

        Args:
            non_removable_devices (list): List of nonremovable device information

        Returns:
            list: List of device IDs
        """
        non_removable_device_ids = []
        for non_removable in non_removable_devices:
            non_removable_device_id = non_removable.get("deviceID")
            if non_removable_device_id:
                non_removable_device_ids.append(non_removable_device_id)
        return non_removable_device_ids

    def _allocate_devices_by_ids(self, non_removable_device_ids: list, resources: list, device_data: dict) -> None:
        """Allocate devices by matching device IDs

        Args:
            non_removable_device_ids (list): List of nonRemovable deviceID to allocate
            resources (list): List of available resources
            device_data (dict): Device data dictionary (stores allocation results)
        """
        # When resources are deleted after allocation, subsequent resource references cause index numbers to shift.
        # Using reversed() prevents index shifting issues when deleting items during iteration.
        for i in reversed(range(len(resources))):
            resource = resources[i]
            device = resource.get("device")
            if device is None:
                continue

            if device.get("deviceID") in non_removable_device_ids:
                device_type = device.get("type")
                supported_device_types = ["memory", "storage", "GPU", "networkInterface"]
                if device_type in supported_device_types:
                    if device_type == "GPU":
                        device_data["gpu"][0]["deviceID"] = device.get("deviceID")
                    else:
                        device_data[device_type]["deviceIDs"][0] = device.get("deviceID")

                    resources.pop(i)

    def _allocate_remaining_devices(
        self, memory_req: dict, storage_req: dict, gpu_req: list, nic_req: dict, resources: list, device_data: dict
    ) -> None:
        """Allocate remaining devices (memory, storage, GPU, NIC) other than CPU and built-in devices

        Args:
            memory_req (dict): Memory requirement information
            storage_req (dict): Storage requirement information
            gpu_req (list): List of GPU requirement information
            nic_req (dict): Network interface requirement information
            resources (list): List of available resources
            device_data (dict): Device data dictionary (stores allocation results)

        Raises:
            PluginProcessException: When required devices are not found
        """
        logger.info("_allocate_remaining_devices is called.")

        if memory_req and device_data["memory"]["deviceIDs"][0] == "":
            self._allocate_device_type("memory", resources, device_data)

        if storage_req and device_data["storage"]["deviceIDs"][0] == "":
            self._allocate_device_type("storage", resources, device_data)

        if gpu_req and device_data["gpu"][0]["deviceID"] == "":
            self._allocate_gpu_device(resources, device_data)

        if nic_req and device_data["networkInterface"]["deviceIDs"][0] == "":
            self._allocate_device_type("networkInterface", resources, device_data)

    def _allocate_device_type(self, device_type: str, resources: list, device_data: dict) -> None:
        """Allocate non-built-in devices of the specified type

        Args:
            device_type (str): Device type to allocate
            resources (list): List of available resources
            device_data (dict): Device data dictionary

        Raises:
            PluginProcessException: When no available device of the specified type is found
        """
        logger.info(f"_allocate_device_type is called. device_type: {device_type}")

        for i, resource in enumerate(resources):
            device = resource.get("device")

            if device is None:
                continue

            if device.get("type") != device_type:
                continue

            constraints = device.get("constraints", {})
            non_removable_devices = constraints.get("nonRemovableDevices", [])
            other_device = not non_removable_devices

            if other_device:
                device_id = device.get("deviceID")
                if device_id:
                    device_data[device_type]["deviceIDs"][0] = device_id
                    resources.pop(i)
                    return

        self._raise_resource_not_found_exception(device_type)

    def _allocate_gpu_device(self, resources: list, device_data: dict) -> None:
        """Allocate GPU devices

        Args:
            resources (list): List of available resources
            device_data (dict): Device data dictionary

        Raises:
            PluginProcessException: When no available GPU is found
        """
        logger.info("_allocate_gpu_device is called.")

        for i, resource in enumerate(resources):
            device = resource.get("device")

            if device is None:
                continue

            if device.get("type") != "GPU":
                continue

            constraints = device.get("constraints", {})
            non_removable_devices = constraints.get("nonRemovableDevices", [])
            other_device = not non_removable_devices

            if other_device:
                device_id = device.get("deviceID")
                if device_id:
                    device_data["gpu"][0]["deviceID"] = device_id
                    resources.pop(i)
                    return

        self._raise_resource_not_found_exception("gpu")

    def _key_check(self, args: dict) -> None:
        """Check if required keys are present in the input arguments

        Args:
            args (dict): Input arguments to check
        """
        logger.info("_key_check is called.")

        if "serviceSetRequestResources" not in args or "resources" not in args or "targetNodeIDs" not in args:
            raise PluginProcessException(
                "Error was returned from design engine. Invalid request body for new design request.",
                HTTPStatus.BAD_REQUEST.value,
            )

    def _raise_resource_not_found_exception(self, device_type: str) -> None:
        """Raise exception for insufficient resources"""
        raise PluginProcessException(
            f"Error was returned from design engine. Design request needs more available {device_type} resources.",
            HTTPStatus.INTERNAL_SERVER_ERROR.value,
        )
