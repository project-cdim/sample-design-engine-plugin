# sample-design-engine-plugin

A sample design engine implementation and a plugin file for interacting with the sample design engine.

## Requirements

- Python 3.14+
- [layout-design](https://github.com/project-cdim/layout-design)
- [layout-design-compose](https://github.com/project-cdim/layout-design-compose)

## About Design Engine and Plugin

The design engine is a generic term for functions that calculate and manage the following information based on the specification information required for a service to run.
- A node layout plan calculated from the service definition information and the resource performance required by the service
- Conditions regarding the node load allowed when migrating from the current node layout at runtime to the generated node layout plan
- Procedures for migrating from the current node layout to the generated node layout plan

Layout Design can work with multiple design engines that differ in criteria such as resource selection policies.
Design engine plugin is a component that allows the layout design function to use each design engine.  
By implementing a corresponding plugin for each design engine, the layout design function can flexibly switch between multiple design engines.

Please refer to the [tutorial](https://github.com/project-cdim/docs/tree/main/tutorial) for instructions on how to use Layout Design.

When developing design engine plugin, refer to [Design Engine Plugin Development Guide](https://github.com/project-cdim/docs/tree/main/development-guide/design-engine-plugin).

## About the Sample Program in This Repository

At present, there is no design engine that provides all functions, so this sample program is published as a simplified design engine and design engine plugin.

This sample plugin / sample design engine supports the following functions:
- Calculates a simple node layout plan composed of the device types required by the service
- Creates migration procedures by calling the Migration Procedure Generation API for layout apply
- Executes the above processing asynchronously and retains the most recent design result in memory

For details of the specifications of this sample program, see the [Notes](#notes) below.

## Installation

The sample plugin / sample design engine is included in the layout design service by default when the layout design is built.

## Notes

### Layout plan generation policy

The sample plugin / sample design engine generates a layout plan that connects only the device types required by the service.

The generated layout plan focuses on structural connectivity and does not perform resource sizing based on device performance requirements (for example, CPU core count or memory capacity).
Also, any constraints provided as input regarding the number of device connections or device utilization are ignored.

Additionally, any constraints regarding service deployment on nodes are also ignored. The sample plugin / sample design engine generates a layout plan in which only one service is deployed on each node.

### Input handling behavior

The sample plugin / sample design engine does not support partial design or migration condition calculation.

Partial design is a design mode in which only a subset of the input nodes are redesigned while the remaining nodes retain their existing configuration. In the sample plugin / sample design engine, even when a partial design is requested, the output reflects a full reconstruction of all input nodes.

A migration condition defines the acceptable node load during node migration. The sample plugin / sample design engine does not implement migration condition calculation and outputs empty data for this field.

### Design result management behavior

The sample plugin / sample design engine stores only one design result in memory: the most recent execution.

When the layout design process restarts, the in-memory result is reinitialized.

The List Layout Design Results API returns this single retained result, and query parameters for this API are not applied in the sample plugin / sample design engine.

### Request processing model

The sample plugin / sample design engine processes one layout design request at a time.

If a request is already being processed (`IN_PROGRESS`), a new request is not accepted. Once the stored status transitions to `COMPLETED` or `FAILED`, a new request can be started.

| Stored design status | Can start a new request? |
| --- | --- |
| `IN_PROGRESS` | No |
| `COMPLETED` | Yes |
| `FAILED` | Yes |

### External API interaction

When the sample plugin / sample design engine receives a Layout Design Request API call, it invokes the Migration Procedure Generation API of the layout apply service.

The API destination is configured in the sample plugin / sample design engine configuration file of `layout-design-compose`: `layout-design-compose/layout-design/config/config_sample_design_engine.yaml`.
When the layout design is built, the sample plugin / sample design engine configuration file is overwritten with the configuration file stored at the above path.

### API support scope

In the sample plugin / sample design engine, the Cancel Layout Design API and the Delete Layout Design Result API are outside the supported operation scope and return an error response.

## Sample Plugin / Sample Design Engine Configuration File

The contents of the sample plugin / sample design engine configuration file are as follows.

- log: Section related to log output of the sample plugin / sample design engine
  - logging_level: Log level for output (default: `INFO`)
  - log_dir: Directory for log file output (default: `/var/log/cdim`)
  - file: Log file name (default: `sample_design_engine.log`)
  - file_body: Log file name for request/response payloads (default: `sample_design_engine_body.log`)
  - max_bytes: File size that triggers log file rotation (default: `300000000`)
  - backup_files: Maximum number of log files retained after rotation (default: `12`)
- layout_apply: Section related to the Layout Apply API
  - uri: Destination URI for the Layout Apply API (default: `http://localhost:8013/cdim/api/v1`)
  - timeout: Timeout duration for API calls in seconds (default: `60`)

## License

[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)