# Deployment guide

Step-by-step installation of FlowWorklist in production. Follow the sections in order.

## 1. Before you start

Collect this information first:

| Item | Example | Notes |
|---|---|---|
| Server that will run FlowWorklist | `pacs-gw01`, `10.0.0.20` | Windows or Linux x64, fixed IP |
| Worklist AE title and port | `FLOWMWL`, `11112` | Configured on every modality |
| Database type and DSN | `oracle`, `dbhost:1521/ORCL` | PostgreSQL/MySQL: `HOST:PORT/DBNAME` |
| Database account | `mwl_reader` | Read-only for MWL; see [MPPS](#7-optional-mpps) for writes |
| Worklist SQL query | — | Must return 17 columns in a fixed order: [SQL query guide](SQL_QUERY_GUIDE.md) |
| Modality IP addresses | `10.0.5.0/24` | Used in the firewall rule |

Network access required:

| From | To | Port | Purpose |
|---|---|---|---|
| Modalities | FlowWorklist | worklist port (`11112`) | C-ECHO / C-FIND |
| Modalities | FlowWorklist | MPPS port (`4101`), if enabled | N-CREATE / N-SET |
| FlowWorklist | Database | database port | Worklist query, MPPS SQL actions |
| FlowWorklist | API endpoint | HTTPS, if used | MPPS API actions |
| Administrators | FlowWorklist | `5000` (localhost only by default) | Web interface |

## 2. Install

Download the package from the [latest release](https://github.com/bjmvictor/FlowWorklist/releases/latest) and check it against `SHA256SUMS.txt` (`Get-FileHash <file>` on Windows, `sha256sum <file>` on Linux).

### Windows: installer (recommended)

1. Run `FlowWorklist-Setup-X.Y.Z-Windows-x64.exe` as administrator.
2. The installer:
   - installs the program in `C:\Program Files\FlowWorklist`;
   - stores configuration, logs and MPPS actions in `C:\ProgramData\FlowWorklist`;
   - registers the **FlowWorklist** Windows service (automatic start, restarts on failure);
   - adds the **Open FlowWorklist** shortcut to the Start menu.
3. Open the firewall for the modalities (adjust port and addresses):

   ```powershell
   New-NetFirewallRule -DisplayName "FlowWorklist MWL" -Direction Inbound -Protocol TCP -LocalPort 11112 -RemoteAddress 10.0.5.0/24 -Action Allow
   # Only if MPPS is enabled:
   New-NetFirewallRule -DisplayName "FlowWorklist MPPS" -Direction Inbound -Protocol TCP -LocalPort 4101 -RemoteAddress 10.0.5.0/24 -Action Allow
   ```

### Windows: portable

Extract `FlowWorklist-Portable-X.Y.Z-Windows-x64.zip` to a writable folder and run `FlowWorklist.exe`. Configuration and logs stay in the `data` folder next to it. It runs only while you are logged in, so use the installer for production.

### Linux

```bash
tar -xzf FlowWorklist-Portable-X.Y.Z-Linux-x64.tar.gz
cd FlowWorklist
sudo ./install-service.sh
```

This installs the program in `/opt/flowworklist`, creates the `flowworklist` system user, stores data in `/var/lib/flowworklist` and enables the `flowworklist` systemd service. Open the worklist port in your firewall (`firewalld`, `ufw`, …) for the modality network.

To try it without installing, run `./FlowWorklist` in the extracted folder (data stays in `./data`).

## 3. Configure

Open `http://127.0.0.1:5000` on the server (Start menu shortcut on Windows).

1. **Config → DICOM server**: AE title, port (`11112` is a good default; ports below 1024 need administrator rights on Linux) and bind address (`0.0.0.0` = all interfaces).
2. **Config → Database**: type, user, password, DSN and the worklist query. For Oracle databases that require *thick mode* (error `DPY-3015`), install the Oracle Instant Client and set its folder in *Oracle client lib dir*.
3. Save.

All settings live in `config.json` in the data folder; the [configuration reference](wiki/Configuration.md) lists every option. Restrict access to that file: it contains the database password.

## 4. Test

On the **Tests** page, run in this order and fix each failure before moving on:

1. **Database**: connection and credentials.
2. **C-ECHO**: the DICOM port answers.
3. **Worklist**: the query runs and returns 17 columns per row.
4. **C-FIND**: a full worklist query, as a modality would do it.

## 5. Start

Click **Start** on the **Home** page. From now on FlowWorklist manages the worklist by itself:

- **At boot**, the service starts the web interface, which starts the worklist (and MPPS, if enabled). An incomplete configuration is skipped with a warning in the log, so a fresh install always opens for setup.
- **If the worklist crashes**, it is restarted within 30 seconds; repeated failures (database down, port in use) are retried with increasing intervals up to 10 minutes.
- **If you stop it** (web interface or CLI), the crash watchdog leaves it stopped until you start it again or the server reboots.

These behaviours are controlled by `runtime.autostart_services` and `runtime.watchdog_interval_seconds`.

## 6. Connect the modalities

On each modality, add a worklist provider with the FlowWorklist **IP**, **port** and **AE title**, then run a worklist query from the modality console. Check that patient name, ID, accession number, date/time and modality are correct for a few real exams.

Worklist results are shared for `database.cache_seconds` (default 10 s) to protect the database when many modalities query at once; a newly scheduled exam may take up to that long to appear.

## 7. Optional: MPPS

MPPS lets FlowWorklist react when a modality starts or finishes an exam (for example, update the exam status in the RIS).

1. **MPPS** page: enable MPPS, set its AE title and port, save, and start it.
2. On the modality, configure the MPPS destination (IP, port, AE title).
3. First run it **without actions** and confirm on the Logs page that N-CREATE/N-SET are received.
4. Create an action: choose the events (N-CREATE, N-SET), the statuses (e.g. `COMPLETED`) and what to do (API call, SQL, or both). Use placeholders such as `:AccessionNumber` or `{{AccessionNumber}}`; values are escaped automatically.
5. Test against a non-production API/database first. Modalities can resend messages, so actions must be safe to run twice.

SQL actions need write permission: grant the database account only the exact `UPDATE` it needs. Turn **Debug output** off after validation; it logs patient data.

## 8. Go-live checklist

- [ ] Database, C-ECHO, Worklist and C-FIND tests pass with the production account.
- [ ] Real modalities receive correct worklist entries.
- [ ] Firewall allows only the modality network on the DICOM ports.
- [ ] Web interface reachable only from the server (or through an authenticated HTTPS proxy).
- [ ] MPPS (if used): events received, each action runs only for its events/statuses, debug output off.
- [ ] After a server reboot, the worklist comes back by itself.
- [ ] `config.json` and `mpps-actions/` are backed up.

## Update

1. Back up `config.json` and `mpps-actions/` (see below) and read the release notes.
2. **Windows installer**: run the new installer over the existing one. **Linux**: extract the new package and run `sudo ./install-service.sh` again. **Portable**: replace the program files, keep the `data` folder.
3. Repeat the tests of step 4.

Configuration, actions and logs are kept; only the program files are replaced.

## Backup and restore

| Back up | Location (Windows installer) | Location (Linux service) |
|---|---|---|
| `config.json` | `C:\ProgramData\FlowWorklist` | `/var/lib/flowworklist` |
| `mpps-actions/` | `C:\ProgramData\FlowWorklist\mpps-actions` | `/var/lib/flowworklist/mpps-actions` |

Encrypt the backup (it contains the database password). Logs, `instances/` (locks) and temporary files do not need backup. To restore, install the same version, stop the service, copy both items back and start the service.

## Uninstall

- **Windows**: *Settings → Apps → FlowWorklist → Uninstall*. The service is removed; `C:\ProgramData\FlowWorklist` is kept for recovery and can be deleted manually.
- **Linux**: `sudo systemctl disable --now flowworklist && sudo rm -rf /opt/flowworklist /etc/systemd/system/flowworklist.service && sudo systemctl daemon-reload`. Remove `/var/lib/flowworklist` and the `flowworklist` user if no longer needed.

## Running from source (advanced)

Use the release packages whenever possible. For a source deployment (Python 3.10+):

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
```

Run `webui/app.py` with the virtual environment's Python under a service manager (systemd, or NSSM on Windows), with the project folder as working directory. Point the service manager **only** at `webui/app.py`: it starts and supervises the worklist and MPPS itself, so do not register `mwl_service.py` or `mpps_service.py` as separate services. In source mode, `config.json` and the logs are stored in the project folder unless `FLOWWORKLIST_DATA_DIR` is set.

Next: [Operations and troubleshooting](wiki/Operations-and-Troubleshooting.md).
