# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [3.0.1] - 2026-12-24

### Documentation

- The code is the same as in the previous version.
- `AGENTS.md` describes the layout, rules, checks and release of this package.
- Finished and outdated entries are gone from the planning files.

## [3.0.0]

### Changed
- **Breaking:** the public API is `ucache`, `clear_cache`, `get_cache_dir`, `set_cache_dir` and `__version__`.
- Two backends only: cachetools (memory) and diskcache (disk).
- Python 3.12 or newer. Runtime dependencies are cachetools, diskcache, platformdirs and `twat>=3.0.0`.
- The shared launcher preserves numeric folder names and checks all arguments before running a command. Use `--folder` in full. Unknown or repeated options exit with status 2. Help never clears the cache.
- Disk keys include the function's module and qualified name.

### Added
- `twat-cache` command with `version`, `info` and `clear`.
- `TWAT_CACHE_DIR` environment variable.

### Removed
- **Breaking:** the engine layer (aiocache, cachebox, joblib, klepto, functools), `bcache`/`mcache`/`fcache`, cache contexts, configuration objects, `twat_cache.utils` and `twat_cache.paths.get_cache_path`.
- pydantic and loguru dependencies.
