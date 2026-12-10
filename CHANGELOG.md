# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-10

### Fixed
- Resolved all type checker (ty) errors across source and test files
- Fixed argparse.FileType deprecation warnings in CLI
- Fixed Signal.from_dict to accept Mapping for covariance compliance
- Fixed CLI handlers to accept flexible argument types for test compatibility
- Fixed immutability test to properly verify frozen dataclass behavior

### Changed
- Bumped version to 1.0.0 for GA release
- Updated CLI file I/O to handle both file paths and file-like objects (StringIO)
- Improved type annotations for better static analysis compliance

### Compliance
- Zero ruff C901 complexity violations
- Zero radon cyclomatic complexity violations
- Zero xenon complexity violations
- Zero ty type errors
- Zero bandit security issues
- Zero gitleaks secrets
- Zero Unicode em-dash/en-dash violations