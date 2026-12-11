# Configuration reference

All settings are stored in `config.json` in the data folder and are normally edited from the web interface. Edit the file by hand only for the advanced options marked *(file only)*, then restart the FlowWorklist service.

| Installation | Data folder |
|---|---|
| Windows installer | `C:\ProgramData\FlowWorklist` |
| Linux service | `/var/lib/flowworklist` |
| Portable package | `data` folder next to the executable |
| Source code | project folder |

`config.json` contains the database password: restrict its permissions, keep it out of version control and encrypt its backups.

## `server`: worklist (MWL)

Web interface: **Config**.

| Key | Default | Description |
|---|---|---|
| `aet` | — | AE title of the worklist (e.g. `FLOWMWL`). Configured on every modality. |
| `host` | `0.0.0.0` | Address to listen on (`0.0.0.0` = all interfaces). |
| `port` | `11112` | Worklist DICOM port. |
| `client_aet` | — | Value returned as *Scheduled Station AE Title* in each worklist item. It does **not** restrict who can query: use the firewall for that. |

## `database`

Web interface: **Config**.

| Key | Default | Description |
|---|---|---|
| `type` | `oracle` | `oracle`, `postgres` or `mysql`. |
| `dsn` | — | Oracle: `host:port/service_name` or a TNS alias. PostgreSQL/MySQL: `HOST:PORT/DBNAME` (port optional). |
| `user`, `password` | — | Database account. Read-only is enough for the worklist. |
| `query` | — | Worklist query; must return 17 columns in a fixed order. See the [SQL query guide](https://github.com/bjmvictor/FlowWorklist/blob/main/docs/SQL_QUERY_GUIDE.md). |
| `oracle_client_lib_dir` | — | Oracle Instant Client folder, needed only when the server requires *thick mode* (error `DPY-3015` or other `DPY-3xxx`). The `ORACLE_CLIENT_LIB_DIR` environment variable is also accepted. |
| `cache_seconds` | `10` | *(file only)* How long one query result is shared between modality queries. Protects the database when many modalities query at once; a new exam can take this long to appear. `0` disables the cache. |

The same connection settings are used by the worklist, by MPPS SQL actions and by the **Tests → Database** button, so a passing test means the services will connect too.

## `runtime`: web interface and service control

| Key | Default | Description |
|---|---|---|
| `autostart_services` | `true` | *(file only)* Start the worklist (and MPPS, if enabled) when FlowWorklist starts. Skipped with a log warning while the database settings are incomplete. |
| `watchdog_interval_seconds` | `30` | *(file only)* Interval of the crash check that restarts the worklist/MPPS if their process dies. Services stopped on purpose are left alone. `0` disables it. |
| `ui_host` | `127.0.0.1` | *(file only)* Web interface address. Keep it on localhost; use an authenticated HTTPS reverse proxy for remote access. |
| `ui_port` | `5000` | *(file only)* Web interface port. |
| `debug` | `false` | *(file only)* Flask development mode. Never enable in production. |

## `ui`

| Key | Default | Description |
|---|---|---|
| `language` | `en` | Interface language; changed from the language menu. |

## `mpps`

Web interface: **MPPS**. Actions are stored separately, one file per action, in `mpps-actions/`.

| Key | Default | Description |
|---|---|---|
| `enabled` | `false` | Enables the MPPS receiver and its actions. |
| `start_with_worklist` | `true` | Start MPPS whenever the worklist starts. Stopping the worklist always stops MPPS. |
| `debug_output` | `false` | Logs received payloads, datasets and the final SQL. Contains patient data: use only during validation. |
| `listener.aet` | `FLOWMPPS` | MPPS AE title. |
| `listener.host` / `listener.port` | `0.0.0.0` / `4101` | MPPS address and port. |
| `listener.accept_any_calling_aet` | `true` | When `false`, only `listener.calling_aet` is accepted. |
| `listener.calling_aet` | — | Allowed modality AE title when the filter above is active. |
| `test_payload_json` | example | Payload used by **Tests → MPPS**. |

Each action defines the events (N-CREATE, N-SET), statuses (`IN PROGRESS`, `COMPLETED`, `DISCONTINUED`), optional modality filter, and an HTTP API call and/or SQL statements. Placeholders `:Name` or `{{Name}}` (for example `:AccessionNumber`) are replaced by MPPS values, escaped for SQL or JSON automatically.

## `dicom_printer`

Web interface: **DICOM Printer**. Optional virtual DICOM printer (requires DCMTK; on Windows also SumatraPDF).

| Key | Default | Description |
|---|---|---|
| `enabled` | `false` | Enables the printer receiver and print worker. |
| `receiver.aet` / `receiver.port` | `VPRINTSCP` / `4100` | Printer AE title and port. |
| `receiver.dcmtk_bin` | `C:\dcmtk\bin` | DCMTK binaries folder. |
| `worker.printer_name` | — | Destination printer (empty = system default). |
| `worker.paper_size` / `worker.print_settings` | `A3` / `fit` | Paper and scaling. |
| `worker.sumatra_path` | SumatraPDF default path | SumatraPDF executable (Windows). |
| `worker.delete_after_success` | `false` | Delete intermediate files after printing. |

## Environment variables

Mainly for service definitions; they override `config.json`.

| Variable | Purpose |
|---|---|
| `FLOWWORKLIST_DATA_DIR` | Data folder (set by the Windows and Linux service installers). |
| `FLOWWORKLIST_AUTOSTART_SERVICES` | `1`/`0`: overrides `runtime.autostart_services`. |
| `FLOWWORKLIST_WATCHDOG_INTERVAL` | Overrides `runtime.watchdog_interval_seconds`. |
| `FLOWWORKLIST_UI_HOST`, `FLOWWORKLIST_UI_PORT` | Override the web interface address/port. |
| `ORACLE_CLIENT_LIB_DIR` | Oracle Instant Client folder. |
