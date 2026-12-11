# Changelog

All notable changes to FlowWorklist are documented here.

## Unreleased

- The worklist now starts automatically with the web interface (`runtime.autostart_services`, default on) and a watchdog restarts MWL/MPPS if they crash (`runtime.watchdog_interval_seconds`).
- Fixed installed packages not recognising their own MWL/MPPS processes (start reported a failure, stop could not find the process).
- Security: MPPS SQL and API placeholders are now escaped by position, preventing SQL and JSON injection from modality data.
- MWL: thread-safe database access, automatic reconnection, fresh data on MySQL/PostgreSQL long-lived connections, and a short shared result cache (`database.cache_seconds`).
- One database connection layer for MWL, MPPS actions and the database test.
- MPPS page fully translated (Portuguese and English); Oracle Instant Client folder can be set on Linux.
- Release packages are built and attached automatically when a GitHub Release is published.
- Documentation reorganised around a single step-by-step deployment guide.
- Added configuration-driven automatic MWL/MPPS startup for production services.
- Disabled Flask debug mode and the development reloader by default.
- Improved dashboard navigation and page-load performance.
- Added MPPS actions and optional DICOM Print support.
- Moved local configuration and runtime artifacts out of version control.
- Added an English operations wiki and NSSM deployment guide.

## 2.0 - 2025-12-18

- Added JSON lock files with PID, timestamp, hostname, and instance identity.
- Added stale-lock cleanup and duplicate-process prevention.
- Added grouped CLI lifecycle commands for the app and DICOM services.
- Improved shutdown, restart, status reporting, and orphan-process recovery.
- Added rotating logs and cross-platform process management through `psutil`.

## 1.1

- Added the web management dashboard, database diagnostics, DICOM tests, plugin management, and internationalization.
- Added Oracle, PostgreSQL, and MySQL support.

## 1.0

- Initial DICOM Modality Worklist SCP implementation.
