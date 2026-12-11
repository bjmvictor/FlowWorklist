<div align="center">
  <img src="webui/static/brand/logo-lockup-white.png" alt="FlowWorklist" width="460">
</div>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/DICOM-MWL-16A34A" alt="DICOM MWL">
  <img src="https://img.shields.io/badge/MPPS-Optional-4F46E5" alt="Optional MPPS">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-2563EB" alt="Windows and Linux">
  <img src="https://img.shields.io/badge/License-HNCL%201.1-F59E0B" alt="HNCL 1.1 License">
</p>

<p align="center">
  A lightweight, vendor-neutral <strong>DICOM Modality Worklist (MWL)</strong> server with a web interface for configuration and control.
</p>

## What it does

- Answers MWL C-FIND queries from imaging modalities with the procedures scheduled in your HIS/RIS database (Oracle, PostgreSQL or MySQL).
- Optionally receives MPPS N-CREATE/N-SET and runs an HTTP API call and/or SQL statement when a procedure starts, completes or is discontinued.
- Optionally acts as a virtual DICOM printer.
- Runs as one service: the web interface starts the worklist automatically and restarts it if it crashes.

```text
HIS/RIS database --(SQL query)--> FlowWorklist MWL  <--(C-FIND)--  Modality
                                  FlowWorklist MPPS <--(N-CREATE/N-SET)-- Modality
                                        |
                                        +--> HTTP API and/or SQL action (optional)
```

## Deploy in 5 steps

1. **Download** the package for your platform from the [latest release](https://github.com/bjmvictor/FlowWorklist/releases/latest):

   | Platform | File | How to install |
   |---|---|---|
   | Windows (recommended) | `FlowWorklist-Setup-X.Y.Z-Windows-x64.exe` | Run as administrator. Installs a Windows service. |
   | Windows, no install | `FlowWorklist-Portable-X.Y.Z-Windows-x64.zip` | Extract and run `FlowWorklist.exe`. |
   | Linux | `FlowWorklist-Portable-X.Y.Z-Linux-x64.tar.gz` | Extract and run `sudo ./install-service.sh`. |

   Everything is bundled (Python, DICOM libraries, database drivers). Nothing is downloaded at runtime.

2. **Open** `http://127.0.0.1:5000` on the server.
3. **Configure** the **Config** page: DICOM AE title/port, database connection and the [worklist query](docs/SQL_QUERY_GUIDE.md).
4. **Test** on the **Tests** page: database → C-ECHO → Worklist → C-FIND.
5. **Start** the service on the **Home** page. From then on it starts with the server automatically.

Then open the DICOM port in the firewall for the modalities and point them at the server (AE title, IP, port).

The full step-by-step guide, including firewall, database permissions, MPPS, upgrades and backups, is in **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**.

## Documentation

| I want to… | Read |
|---|---|
| Install and put it in production | [Deployment guide](docs/DEPLOYMENT.md) |
| Write the worklist SQL query | [SQL query guide](docs/SQL_QUERY_GUIDE.md) · [Column mapping](docs/COLUMN_MAPPING_GUIDE.md) |
| Know every configuration option | [Configuration reference](docs/wiki/Configuration.md) |
| Operate, read logs, fix a problem | [Operations and troubleshooting](docs/wiki/Operations-and-Troubleshooting.md) |
| Understand the components | [Architecture](docs/wiki/Architecture.md) |
| Build packages or publish a release | [Build and release guide](docs/BUILD_GUIDE.md) |

## Run from source (development)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python flow.py start app        # opens http://127.0.0.1:5000
```

`config.json` is created on first run next to `flow.py` and must never be committed.

## Security and clinical use

FlowWorklist handles patient identifiers and can update downstream systems. Keep the web interface on localhost (or behind an authenticated HTTPS proxy), restrict DICOM ports to the modality network, use least-privilege database accounts and validate the installation on your site. It does not replace local regulatory, privacy or clinical safety review. See [Security](docs/wiki/Security.md).

## License

See [LICENSE.md](LICENSE.md).
