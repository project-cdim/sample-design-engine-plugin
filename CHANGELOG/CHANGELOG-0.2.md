# Changelog 0.2

## [0.2.1](https://github.com/project-cdim/sample-design-engine-plugin/compare/v0.2.0...v0.2.1) - 2026-10-30

The changes from v0.2.0 are as follows:

### Breaking Changes

- Added a dedicated log file for request/response payloads.
- Main log messages for `post_design` and `create_layout_design` now record only the `requestID` instead of the full request payload; the full payload is now written to the new body log file instead.
- Added a `description` attribute to `SampleDesignEnginePlugin`.

### Bug Fixes

- Fixed a logging issue where a design failure was incorrectly logged as "Design Completed" instead of "Design Failed".
