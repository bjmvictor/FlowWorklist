# Windows service

The Windows installer registers the **FlowWorklist** service itself; NSSM is not needed.

For a source deployment under NSSM, point the service only at `webui\app.py` with the virtual environment's Python and the project folder as working directory. The web interface starts and supervises the worklist and MPPS; do not register `mwl_service.py` or `mpps_service.py` as separate services. See [Running from source](https://github.com/bjmvictor/FlowWorklist/blob/main/docs/DEPLOYMENT.md#running-from-source-advanced).
