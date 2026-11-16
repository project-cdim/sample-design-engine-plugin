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
"""Load configuration file for plugin.
Define class to read configuration file.
"""

from common import config
from jsonschema import validate

from plugins.sample_design_engine.config_schema import config as config_schema

# default configurations
LOG_DEFAULT = "INFO"
LOG_DIR_DEFAULT = "/var/log/cdim"
LOG_FILE_DEFAULT = "sample_design_engine.log"
LOG_FILE_BODY_DEFAULT = "sample_design_engine_body.log"
LOG_BYTES_DEFAULT = 300000000
LOG_BACKUP_DEFAULT = 12
API_TIMEOUT_DEFAULT = 60


class ConfigLoader(config.BaseConfig):
    """Configuration file loading class"""

    def __init__(self, package: str, file_name: str):
        """Initialization.

        Args:
            package (str): package name.
            file_name (str): file name.
        """
        super().__init__(package, file_name)
        validate(self._config, config_schema)

        # Load logger configurations
        log_configs = self._config.get("log", dict())
        if log_configs is None:
            log_configs = dict()
        log_configs["logging_level"] = log_configs.get("logging_level", LOG_DEFAULT)
        log_configs["log_dir"] = log_configs.get("log_dir", LOG_DIR_DEFAULT)
        log_configs["file"] = log_configs.get("file", LOG_FILE_DEFAULT)
        log_configs["file_body"] = log_configs.get("file_body", LOG_FILE_BODY_DEFAULT)
        log_configs["max_bytes"] = log_configs.get("max_bytes", LOG_BYTES_DEFAULT)
        log_configs["backup_files"] = log_configs.get("backup_files", LOG_BACKUP_DEFAULT)
        self.log_configs = log_configs

        # Layout apply definition
        layout_apply_configs = self._config.get("layout_apply", dict())
        layout_apply_configs["uri"] = layout_apply_configs.get("uri", "")
        if layout_apply_configs["uri"] == "":
            raise Exception
        layout_apply_configs["timeout"] = layout_apply_configs.get("timeout", API_TIMEOUT_DEFAULT)
        if layout_apply_configs["timeout"] == 0:
            layout_apply_configs["timeout"] = None
        self.layout_apply_configs = layout_apply_configs
