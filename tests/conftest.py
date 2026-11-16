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
"""Module to test conftest"""

import os
import shutil

import pytest

from plugins.sample_design_engine.config_loader import ConfigLoader
from plugins.sample_design_engine.sample_design_engine import SampleDesignEngine
from tests import common_tool

os.chdir(common_tool.run_dir())

CONFIG_FILE = "plugins/sample_design_engine/config_sample_design_engine.yaml"


@pytest.fixture()
def config_file_backup():
    """Fixture to backup and restore the configuration file"""
    # Backup configuration file
    shutil.copy2(common_tool.run_dir(CONFIG_FILE), common_tool.run_dir(CONFIG_FILE + ".backup"))

    yield

    # restore configuration file from backup
    shutil.move(common_tool.run_dir(CONFIG_FILE + ".backup"), common_tool.run_dir(CONFIG_FILE))


@pytest.fixture(autouse=True)
def setup_function():
    SampleDesignEngine.instance = None
    os.environ["NO_PROXY"] = "localhost"


@pytest.fixture(scope="session")
def layout_apply_configs():
    """Fixture to provide layout apply configurations"""
    test_configs = ConfigLoader(package="tests.config", file_name="config_normal_01.yaml")
    return test_configs.layout_apply_configs


@pytest.fixture(scope="session")
def httpserver_listen_address():
    """Fixture to set dummy server's address and port"""
    return "localhost", 8013
