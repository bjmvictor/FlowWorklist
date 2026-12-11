# Architecture

## Processes

```text
Service manager (Windows service / systemd)
  |
  +-- FlowWorklist web interface (127.0.0.1:5000)
        |  autostart at boot + crash watchdog
        +-- MWL SCP  (worklist port)      --> HIS/RIS database (read)
        |     +-- virtual printer (optional)
        +-- MPPS SCP (MPPS port, optional) --> HTTP API / database (actions)
```

The service manager runs only the web interface. The web interface starts the worklist and MPPS as child processes, restarts them if they die, and leaves them stopped when an operator stops them. In packaged releases every process is the same `FlowWorklist` executable started with a different `--role`.

## Components

| File | Role |
|---|---|
| `webui/app.py` | Web interface: configuration, tests, logs, service control, autostart and watchdog. |
| `flow.py` | Process control (start/stop/status, locks, desired state) and command line. |
| `mwl_service.py` | Worklist SCP: answers C-FIND by running the configured SQL query. |
| `mpps_service.py` | MPPS SCP: receives N-CREATE/N-SET. |
| `mpps_actions.py` | Filters MPPS events and runs the configured API/SQL actions. |
| `flowworklist_db.py` | Single database connection layer (Oracle, PostgreSQL, MySQL) used by all of the above. |
| `flowworklist_paths.py` | Program and data folder locations for source, installed and portable runs. |
| `dicom_printer_service.py` | Optional virtual DICOM printer. |

Site data (`config.json`, `mpps-actions/`, logs, locks) lives in the data folder, separate from the program files, so upgrades never overwrite it.

## Worklist and MPPS flow

```text
1. Modality --C-FIND--> MWL SCP --SQL query--> database
2. MWL SCP --scheduled procedures--> Modality
3. Modality starts the exam  --N-CREATE--> MPPS SCP
4. Modality finishes/cancels --N-SET----> MPPS SCP
5. MPPS SCP --> matching actions --> HTTP API and/or SQL
```

MWL and MPPS are independent DICOM services: the modality links them through the accession number, patient ID and study identifiers it received in step 2.

Query results are shared between C-FIND requests for `database.cache_seconds`. MPPS placeholders are escaped for SQL and JSON so values sent by a modality cannot change a statement or a payload.

## Failure behaviour

- **Database down**: the worklist answers with an empty list and reconnects automatically on the next query; credentials are never sent to the modality.
- **Worklist or MPPS process dies**: restarted by the watchdog (back-off up to 10 minutes on repeated failure).
- **MPPS action fails**: the DICOM message is still accepted; the failure is logged. Actions must be idempotent because modalities can resend messages.
- **Virtual printer fails**: logged; it never blocks the worklist.
