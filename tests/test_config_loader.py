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
"""Module to test config_loader"""

import os
import shutil

import pytest
from jsonschema import validate

from plugins.sample_design_engine.config_loader import ConfigLoader
from plugins.sample_design_engine.config_schema import config as config_schema
from tests import common_tool

CONFIG_FILE = "plugins/sample_design_engine/config_sample_design_engine.yaml"
CONFIG_FILE_NAME = "config_sample_design_engine.yaml"

os.chdir(common_tool.run_dir())


class TestConfigLoader:
    """Test suite for ConfigLoader"""

    def test_init_normal_case(self, config_file_backup):
        # Testing default behavior when no explicit settings are provided
        # Replace config_sample_design_engine.yaml with dummy config file
        shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
        try:
            configs = ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
            assert True
        except Exception:
            # Verify that no exception occurred
            assert False

        assert configs.log_configs["logging_level"] == "INFO"
        assert configs.log_configs["log_dir"] == "."
        assert configs.log_configs["file"] == "sample_design_engine.log"
        assert configs.log_configs["file_body"] == "sample_design_engine_body.log"
        assert configs.log_configs["max_bytes"] == 300000000
        assert configs.log_configs["backup_files"] == 12
        assert configs.layout_apply_configs["uri"] == "http://localhost:8013/cdim/api/v1"
        assert configs.layout_apply_configs["timeout"] == 60

    def test_init_normal_case_not_specified_default(self, config_file_backup):
        # Testing behavior when non-default values are provided
        # Replace config_sample_design_engine.yaml with dummy config file
        shutil.copy2(common_tool.tests_dir("config/config_normal_02.yaml"), CONFIG_FILE)
        try:
            configs = ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
            assert True
        except Exception:
            # Verify that no exception occurred
            assert False

        assert configs.log_configs["logging_level"] == "DEBUG"
        assert configs.log_configs["log_dir"] == "/var"
        assert configs.log_configs["file"] == "sample_design_engine_1.log"
        assert configs.log_configs["file_body"] == "sample_design_engine_body_1.log"
        assert configs.log_configs["max_bytes"] == 300000001
        assert configs.log_configs["backup_files"] == 15
        assert configs.layout_apply_configs["uri"] == "http://localhost:8005/cdim/api/v1"
        assert configs.layout_apply_configs["timeout"] == 30

    def test_init_normal_case_only_required_parameter(self, config_file_backup):
        # Testing behavior when only required parameters are provided
        # Replace config_sample_design_engine.yaml with dummy config file
        shutil.copy2(common_tool.tests_dir("config/config_normal_03.yaml"), CONFIG_FILE)
        try:
            configs = ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
            assert True
        except Exception:
            # Verify that no exception occurred
            assert False

        # Check that default values are used for missing keys
        assert configs.log_configs["logging_level"] == "INFO"
        assert configs.log_configs["log_dir"] == "/var/log/cdim"
        assert configs.log_configs["file"] == "sample_design_engine.log"
        assert configs.log_configs["file_body"] == "sample_design_engine_body.log"
        assert configs.log_configs["max_bytes"] == 300000000
        assert configs.log_configs["backup_files"] == 12
        assert configs.layout_apply_configs["uri"] == "http://localhost:8013/cdim/api/v1"
        assert configs.layout_apply_configs["timeout"] == 60

    def test_init_normal_case_only_specified_properties(self, config_file_backup):
        # In case optional parameter is not set
        # Replace config_sample_design_engine.yaml with dummy config file
        shutil.copy2(common_tool.tests_dir("config/config_normal_04.yaml"), CONFIG_FILE)

        try:
            configs = ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
            assert True
        except Exception:
            # Verify that no exception occurred
            assert False

        # Check default value is set to optional parameter
        assert configs.log_configs["logging_level"] == "INFO"
        assert configs.log_configs["log_dir"] == "/var/log/cdim"
        assert configs.log_configs["file"] == "sample_design_engine.log"
        assert configs.log_configs["file_body"] == "sample_design_engine_body.log"
        assert configs.log_configs["max_bytes"] == 300000000
        assert configs.log_configs["backup_files"] == 12
        assert configs.layout_apply_configs["uri"] == "http://localhost:8013/cdim/api/v1"
        assert configs.layout_apply_configs["timeout"] == 60

    @pytest.mark.parametrize(
        "cate, key, data",
        [
            ("log", "logging_level", 1),  # Case: log.logging_level is not string
            ("log", "logging_level", "INFOERROR"),  # Case: log.logging_level is unexpected string
            ("log", "logging_level", None),  # Case: log.logging_level is None
            ("log", "log_dir", 1),  # Case: log.log_dir is not string
            ("log", "log_dir", None),  # Case: log.log_dir is None
            ("log", "file", 1),  # Case: log.file is not string
            ("log", "file", None),  # Case: log.file is None
            ("log", "file_body", 1),  # Case: log.file_body is not string
            ("log", "file_body", None),  # Case: log.file_body is None
            ("log", "max_bytes", "string"),  # Case: log.max_bytes is not integer
            ("log", "max_bytes", -1),  # Case: log.max_bytes is negative
            ("log", "max_bytes", None),  # Case: log.max_bytes is None
            ("log", "backup_files", "string"),  # Case: log.backup_files is not integer
            ("log", "backup_files", -1),  # Case: log.backup_files is negative
            ("log", "backup_files", None),  # Case: log.backup_files is None
            ("layout_apply", "uri", 1),  # Case: layout_apply.uri is not string
            ("layout_apply", "uri", None),  # Case: layout_apply.uri is None
            ("layout_apply", "timeout", "string"),  # Case: layout_apply.timeout is not integer
            ("layout_apply", "timeout", -1),  # Case: layout_apply.timeout is -1
            ("layout_apply", "timeout", None),  # Case: layout_apply.timeout is None
        ],
    )
    def test_validate_check(self, config_file_backup, cate, key, data):
        """Test behavior when configuration file does not match schema"""
        # Testing that there are no issues with config_schema.py
        # Replace config_sample_design_engine.yaml with dummy config file
        shutil.copy2(common_tool.tests_dir("config/config_normal_01.yaml"), CONFIG_FILE)
        try:
            configs = ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
        except Exception:
            # Verify that no exception occurred
            assert False

        config_data = configs._config
        config_data[cate][key] = data

        # Verify taht an exception is raised by 'config_schema' validation
        with pytest.raises(Exception):
            validate(config_data, config_schema)

    @pytest.mark.parametrize(
        "conf_name",
        [
            ("config/config_error_01.yaml"),  # Case: missing layout_apply
            ("config/config_error_02.yaml"),  # Case: missing layout_apply.uri
            ("config/config_error_03.yaml"),  # Case: layout_apply.uri is empty string
        ],
    )
    def test_init_error_case_invalid_parameter(self, config_file_backup, conf_name):
        # Replace config_sample_design_engine.yaml with dummy config file
        print(conf_name)
        shutil.copy2(common_tool.tests_dir(conf_name), CONFIG_FILE)

        with pytest.raises(Exception):
            ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)

    def test_init_normal_case_specified_timeout_0(self, config_file_backup):
        # Replace config_sample_design_engine.yaml with dummy config file
        shutil.copy2(common_tool.tests_dir("config/config_error_04.yaml"), CONFIG_FILE)
        try:
            configs = ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
        except Exception:
            # Verify that no exception occurred
            assert False

        assert configs.layout_apply_configs["timeout"] is None

    def test_init_error_case_not_exists_config_file(self, config_file_backup):
        """Test behavior when configuration file does not exist"""
        # Testing behavior when configuration file does not exist
        # Remove config_sample_design_engine.yaml with dummy config file
        os.remove(CONFIG_FILE)

        try:
            ConfigLoader(package="plugins.sample_design_engine", file_name=CONFIG_FILE_NAME)
            assert False
        except Exception as e:
            # Verify that exception occurred
            print(e)
            assert True
