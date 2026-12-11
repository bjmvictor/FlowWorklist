# Operations and troubleshooting

## Day-to-day control

The **Home** page shows the state of the worklist, MPPS and printer, with start/stop/restart buttons. The whole application runs as one service:

| Action | Windows installer | Linux service |
|---|---|---|
| Restart everything | `Restart-Service FlowWorklist` | `sudo systemctl restart flowworklist` |
| Service state | `Get-Service FlowWorklist` | `systemctl status flowworklist` |
| Stop everything | `Stop-Service FlowWorklist` | `sudo systemctl stop flowworklist` |

Source deployments also have a command line (`python flow.py <command>`; run `python flow.py install` once to get the shorter `flow` wrapper):

```text
python flow.py status                  state of app, worklist and MPPS
python flow.py start service           start the worklist (and MPPS if configured)
python flow.py stop service            stop the worklist and MPPS
python flow.py restart service
python flow.py start app | stop app    web interface
python flow.py start all | stop all    everything
python flow.py logs                    list recent log files
```

The worklist is restarted automatically if its process dies; see `runtime.watchdog_interval_seconds` in the [configuration reference](https://github.com/bjmvictor/FlowWorklist/wiki/Configuration).

## Default ports

| Component | Default |
|---|---|
| Web interface | `127.0.0.1:5000` |
| Worklist (MWL) | `0.0.0.0:11112` |
| MPPS | `0.0.0.0:4101`, AE `FLOWMPPS` |
| Virtual printer | `4100`, AE `VPRINTSCP` |

## Logs

Logs are in the data folder (`C:\ProgramData\FlowWorklist`, `/var/lib/flowworklist`, or `data/` for portable). They are also listed on the **Logs** page.

| File | Contents |
|---|---|
| `logs/app_YYYYMMDD.log` | Web interface: configuration changes, tests, autostart and watchdog messages |
| `logs/mwl_server.log` | Worklist: queries received, database errors |
| `logs/mpps_service.log` | MPPS: messages received, actions executed |
| `service_logs/mwls_*.log`, `mpps_*.log`, `printer_*.log` | Console output of each process; look here when a service does not start |
| `service_logs/FlowWorklist.*.log` | Windows service wrapper (installer only) |

Monitor free disk space and alert on repeated `Watchdog:` errors, database errors and MPPS action failures.

## Common problems

**The worklist does not start.** Open the newest `service_logs/mwls_*.log`. Usual causes: database unreachable or wrong credentials (run **Tests → Database**), port already in use or below 1024 without privileges, incomplete configuration (the app log says `Service autostart skipped: configuration incomplete (...)`).

**Database test fails.** Check DSN, port, firewall and credentials. Oracle `DPY-3015` (or another `DPY-3xxx`): the database needs *thick mode*; install Oracle Instant Client 64-bit and set *Oracle client lib dir* on the Config page.

**Modality gets an empty or wrong worklist.** Run **Tests → Worklist** and check the 17 columns and their order ([SQL query guide](https://github.com/bjmvictor/FlowWorklist/blob/main/docs/SQL_QUERY_GUIDE.md)). Check the date format (`YYYYMMDD`), the modality code and the filters the modality sends (`logs/mwl_server.log`). A just-scheduled exam can take up to `database.cache_seconds` (10 s) to appear.

**Modality cannot connect.** Run **Tests → C-ECHO** on the server, then check the firewall and that the modality uses the right IP, port and AE title.

**MPPS is received but no action runs.** The action must be enabled and its events, statuses, modality filter and calling AE must match the message. Enable **Debug output** on the MPPS page temporarily: `logs/mpps_service.log` then shows each action result and why it was skipped.

**MPPS action fails.** API: check URL, headers, HTTPS certificate and network path. SQL: check permissions and the placeholders. Enable **Debug output** temporarily to see the final SQL and payload, then disable it.

**The service keeps restarting.** The watchdog log lines in `logs/app_*.log` show the error of each attempt; fix the cause (usually the database) and it recovers by itself.

**Virtual printer prints nothing.** Check DCMTK and SumatraPDF paths, the printer name, the receiver port/AE title and the spool folder permissions.

**Interface looks unstyled or slow.** The interface loads Tailwind and Font Awesome from public CDNs; the browser needs internet access.

## Orphan processes

Process locks are stored in `instances/` inside the data folder. If a worklist process survives a crash and blocks the port, use **Home → service menu → Clear orphan processes** (or `python flow.py stop all` in source mode). Only kill processes after confirming that no other FlowWorklist installation on the same server owns them.
