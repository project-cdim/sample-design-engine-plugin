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
"""Module for migration procedures and interaction with APIs."""

from common.api import BaseApiClient


class RequestLayoutApply(BaseApiClient):
    """Class that executes the API providing layout application.

    Args:
        BaseApiClient (class): Base class for API execution.
    """

    def __init__(
        self,
        logger: object,
        logger_body: object,
        layout_apply_uri: str,
        timeout_sec: int,
    ) -> None:
        """Constructor

        Args:
            logger (object): Logger object
            logger_body (object): Logger object for body
            layout_apply_uri (str): Layout apply URI
            timeout_sec (int): Timeout in seconds
        """
        super().__init__(logger, conn_retry_interval=0, conn_retry_max_count=0)
        self.uri = layout_apply_uri + "/migration-procedures"
        self.timeout_sec = timeout_sec
        self.logger_body = logger_body

    def request_migration_procedures(self, data: dict):
        """Method to retrieve migration procedures

        Returns:
            dict: Migration procedures obtained from the layout apply
        """
        self.logger.info(f"Start request. uri:[{self.uri}], method:[POST]")
        self.logger_body.info(f"Start request. uri:[{self.uri}], method:[POST], payload:[{data}]")
        return super()._post(uri=self.uri, params=None, data=data, timeout_sec=self.timeout_sec)
