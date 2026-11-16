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
"""Module of Sample Design Engine Plugin"""

import logging
import logging.handlers
import threading
import uuid
from http import HTTPStatus

from common.base import BaseDesignEnginePlugin
from common.exceptions import PluginProcessException
from common.request_params_enum import RequestParams

from plugins.sample_design_engine.config_loader import ConfigLoader
from plugins.sample_design_engine.sample_design_engine import SampleDesignEngine

logger = logging.getLogger("plugin_sample_engine")
logger.setLevel(logging.DEBUG)
logger_body = logging.getLogger("plugin_sample_engine_body")
logger_body.setLevel(logging.DEBUG)


class SampleDesignEnginePlugin(BaseDesignEnginePlugin):
    """Sample Design Engine plugin"""

    design_engine = "sample_design_engine"
    description = "Sample design engine."
    request_params = [
        RequestParams.TARGET_NODE_IDS,
        RequestParams.NODES,
        RequestParams.RESOURCES,
        RequestParams.REQUEST_ID,
        RequestParams.OPTION_FLAGS,
        RequestParams.SERVICE_SET_REQUEST_RESOURCES,
        RequestParams.SERVICES,
        RequestParams.POLICIES,
    ]

    def __init__(self) -> None:
        """Constructor"""
        # Load configuration file (Sample Design Engine logger)
        try:
            self.configs = ConfigLoader(
                package="plugins.sample_design_engine", file_name="config_sample_design_engine.yaml"
            )
        except Exception as e:
            raise PluginProcessException(f"Failed to load the config file. Error: {e}")

        # Logger setup
        def _setup_handler(file_name: str):
            """Create a rotating file handler for plugin logging.

            Args:
                file_name (str): Log file name defined in the plugin configuration.

            Returns:
                logging.handlers.RotatingFileHandler: Configured rotating file handler.
            """
            rfh = logging.handlers.RotatingFileHandler(
                filename=self.configs.log_configs["log_dir"] + "/" + file_name,
                maxBytes=self.configs.log_configs["max_bytes"],
                backupCount=self.configs.log_configs["backup_files"],
            )
            rfh.setLevel(self.configs.log_configs["logging_level"])
            formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(filename)s: %(message)s")
            rfh.setFormatter(formatter)
            return rfh

        logger.addHandler(_setup_handler(self.configs.log_configs["file"]))
        logger_body.addHandler(_setup_handler(self.configs.log_configs["file_body"]))

        self.request_engine = SampleDesignEngine(self.configs.layout_apply_configs)

        logger.info("Initial processing completed.")

    def request_design(self, args: dict):
        """Method to send design request

        Args:
            args (dict): Data to send to sample design engine

        Raises:
            PluginProcessException: If a design process is already running

        Returns:
            str: Design ID returned by sample design engine
        """
        logger.info(f"post_design() is called. requestID: {args.get('requestID', '')}")
        logger_body.info(f"post_design() is called. requestdata: {args}")

        design_id = str(uuid.uuid4())

        try:
            self.request_engine.set_design_in_progress(design_id, args.get("requestID", ""))
        except PluginProcessException as e:
            logger.error("Failed to set design in progress. Concurrent execution of design processes is not allowed.")
            raise e

        thread = threading.Thread(target=self.request_engine.create_layout_design, args=(args,), daemon=False)
        thread.start()

        return design_id

    def get_design(self, design_id: str):
        """Method to get design result

        Args:
            design_id (str): Design ID

        Raises:
            PluginProcessException: If the design ID is invalid or not found

        Returns:
            dict: Design results
        """
        logger.info(f"get_design is called. design_id: {design_id}")

        try:
            resp_dict = self.request_engine.get_design_result(design_id)
        except PluginProcessException as e:
            logger.error(f"Failed to get design result for design_id: {design_id}. Error: {e}")
            raise e

        return resp_dict

    def get_all_design(self, fields: list, limit: int, offset: int, sort_by: str, order_by: str, status: list):
        """Method to get all design result

        Args:
            fields (list): Fields to be included in design results. In case of None, all fields will be retrieved
            limit (int): Number of design results to be retrieved
            offset (int): Starting position for retrieving designs results. In case of None, default value will be used
            sort_by (str): FIeld to sort design results by. In case of None, default value will be used
            order_by (str): Order for sorting design results. In case of None, default value will be used
            status (list): List of statuses of design results to be retrieved

        Returns:
            dict: All design results
        """
        logger.info(
            f"get_all_design is called. fields: {fields}, limit: {limit}, offset: {offset}, "
            f"sort_by: {sort_by}, order_by: {order_by}, status: {status}"
        )

        resp_dict = self.request_engine.get_all_design_result()

        return resp_dict

    def cancel_design(self, design_id: str):
        """Method to cancel design result saved in Design Engine

        Args:
            design_id (str): Design ID

        Raises:
            PluginProcessException: If an unsupported function is executed
        """
        logger.info(f"cancel_design is called. design_id: {design_id}")

        message = self._log_and_create_message_other_error()
        raise PluginProcessException(message, HTTPStatus.INTERNAL_SERVER_ERROR.value)

    def delete_design(self, design_id: str):
        """Delete layout design results

        Args:
            design_id (str): Design ID

        Raises:
            PluginProcessException: If an unsupported function is executed
        """
        logger.info(f"delete_design is called. design_id: {design_id}")

        message = self._log_and_create_message_other_error()
        raise PluginProcessException(message, HTTPStatus.INTERNAL_SERVER_ERROR.value)

    def _log_and_create_message_other_error(self):
        """output log and create message when other error

        Returns:
            message (str): Error message for cases where an unsupported function is executed
        """
        logger.error("Error was returned from design engine. The function is not supported by the design engine.")

        message = "Error was returned from design engine. The function is not supported by the design engine."
        return message
