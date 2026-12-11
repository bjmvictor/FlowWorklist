"""Single database connection path shared by MWL, MPPS actions and the web UI.

Every component used to carry its own copy of the Oracle/PostgreSQL/MySQL
connection logic, which made the UI "Test database" button disagree with what
the services actually did. All of them now go through :func:`connect`.
"""

from __future__ import annotations

import os
import threading
from typing import Any, Dict, List, Optional, Tuple

SUPPORTED_DB_TYPES = ("oracle", "postgres", "postgresql", "mysql")
DEFAULT_PORTS = {"oracle": 1521, "postgres": 5432, "postgresql": 5432, "mysql": 3306}
DEFAULT_CONNECT_TIMEOUT = 10

# Instant Client folders probed when thick mode is required and no path is configured.
ORACLE_CLIENT_PROBES = (
    r"C:\oracle\instantclient_23_0",
    r"C:\oracle\instantclient_21_15",
    r"C:\oracle\instantclient_21_14",
    r"C:\oracle\instantclient_21_13",
    r"C:\oracle\instantclient_19_22",
    r"C:\instantclient_23_0",
    r"C:\instantclient_21_15",
    r"C:\instantclient_21_14",
    r"C:\instantclient_21_13",
    r"C:\instantclient_19_22",
    r"C:\ServidorWeb\OCI_19_6",
)

# init_oracle_client() switches the whole process to thick mode and may only
# succeed once, so it is guarded process-wide.
_thick_lock = threading.Lock()
_thick_initialized = False


class DatabaseConfigError(ValueError):
    """The database section of config.json is missing or malformed."""


def normalize_db_type(value: Any) -> str:
    """Lower-case DB type; empty means Oracle (historical default of every component)."""
    db_type = str(value or "").strip().lower() or "oracle"
    return "postgres" if db_type == "postgresql" else db_type


def parse_dsn(dsn: str, default_port: int) -> Tuple[str, int, str]:
    """Parse ``HOST[:PORT]/DBNAME`` used for PostgreSQL and MySQL."""
    try:
        host_part, dbname = str(dsn).split("/", 1)
        if ":" in host_part:
            host, port = host_part.split(":", 1)
            port_num = int(port)
        else:
            host, port_num = host_part, default_port
    except (ValueError, AttributeError) as exc:
        raise DatabaseConfigError(f"Invalid DSN '{dsn}'. Expected HOST:PORT/DBNAME") from exc
    host, dbname = host.strip(), dbname.strip()
    if not host or not dbname:
        raise DatabaseConfigError(f"Invalid DSN '{dsn}'. Expected HOST:PORT/DBNAME")
    return host, port_num, dbname


def missing_fields(db_cfg: Dict[str, Any], require_query: bool = False) -> List[str]:
    """Return the names of required database settings that are empty."""
    db_cfg = db_cfg if isinstance(db_cfg, dict) else {}
    missing = [name for name in ("dsn", "user", "password") if not str(db_cfg.get(name) or "").strip()]
    if require_query and not str(db_cfg.get("query") or "").strip():
        missing.append("query")
    db_type = normalize_db_type(db_cfg.get("type"))
    if db_type not in SUPPORTED_DB_TYPES:
        missing.append(f"type (unsupported: {db_type})")
    return missing


def oracle_client_candidates(configured: Optional[str] = None) -> List[str]:
    """Instant Client folders to try, in priority order, without duplicates."""
    candidates: List[str] = []

    def add(path: Optional[str]) -> None:
        path = str(path or "").strip()
        if path and path.lower() not in {c.lower() for c in candidates}:
            candidates.append(path)

    add(configured)
    add(os.environ.get("ORACLE_CLIENT_LIB_DIR"))
    for probe in ORACLE_CLIENT_PROBES:
        if os.path.isdir(probe):
            add(probe)
    return candidates


def _is_thin_mode_limitation(exc: Exception) -> bool:
    # DPY-3xxx errors mean "not supported in thin mode" (e.g. DPY-3015 password
    # verifier, DPY-3001 native network encryption): thick mode can fix them.
    return "DPY-3" in str(exc)


def _enable_oracle_thick_mode(oracledb_mod, configured_lib_dir: Optional[str]) -> None:
    global _thick_initialized
    with _thick_lock:
        if _thick_initialized:
            return
        last_err: Optional[Exception] = None
        for lib_dir in oracle_client_candidates(configured_lib_dir) + [""]:
            try:
                if lib_dir:
                    oracledb_mod.init_oracle_client(lib_dir=lib_dir)
                else:
                    oracledb_mod.init_oracle_client()  # PATH / system loader
                _thick_initialized = True
                return
            except Exception as exc:
                if "already initialized" in str(exc).lower():
                    _thick_initialized = True
                    return
                last_err = exc
        raise RuntimeError(
            "Oracle thick mode could not be initialized. Set database.oracle_client_lib_dir "
            "(or ORACLE_CLIENT_LIB_DIR) to an Oracle Instant Client folder."
        ) from last_err


def _connect_oracle(db_cfg: Dict[str, Any], user: str, password: str, dsn: str):
    try:
        import oracledb  # type: ignore
    except ImportError:
        oracledb = None

    if oracledb is None:
        try:
            import cx_Oracle  # type: ignore
        except ImportError as exc:
            raise RuntimeError("No Oracle driver available. Install python-oracledb.") from exc
        return "cx_Oracle", cx_Oracle.connect(user=user, password=password, dsn=dsn)

    try:
        return "oracledb", oracledb.connect(user=user, password=password, dsn=dsn)
    except Exception as thin_err:
        # Credential/network errors (ORA-01017, ORA-12541...) are not retried:
        # repeating a wrong password could lock the database account.
        if _thick_initialized or not _is_thin_mode_limitation(thin_err):
            raise
        try:
            _enable_oracle_thick_mode(oracledb, db_cfg.get("oracle_client_lib_dir"))
        except RuntimeError as thick_err:
            try:
                import cx_Oracle  # type: ignore
            except ImportError:
                raise thick_err from thin_err
            return "cx_Oracle", cx_Oracle.connect(user=user, password=password, dsn=dsn)
        return "oracledb", oracledb.connect(user=user, password=password, dsn=dsn)


def connect(db_cfg: Dict[str, Any], timeout: int = DEFAULT_CONNECT_TIMEOUT):
    """Open a DB-API connection from the ``database`` config section.

    Returns ``(driver_name, connection)``. Raises :class:`DatabaseConfigError`
    for configuration problems and the driver's own exception otherwise.
    """
    db_cfg = db_cfg if isinstance(db_cfg, dict) else {}
    missing = missing_fields(db_cfg)
    if missing:
        raise DatabaseConfigError(f"Database config incomplete: {', '.join(missing)}")

    db_type = normalize_db_type(db_cfg.get("type"))
    dsn = str(db_cfg.get("dsn")).strip()
    user = str(db_cfg.get("user")).strip()
    password = str(db_cfg.get("password"))

    if db_type == "oracle":
        return _connect_oracle(db_cfg, user, password, dsn)

    host, port, dbname = parse_dsn(dsn, DEFAULT_PORTS[db_type])
    if db_type == "postgres":
        import psycopg2  # type: ignore
        conn = psycopg2.connect(host=host, port=port, dbname=dbname, user=user,
                                password=password, connect_timeout=timeout)
        return "psycopg2", conn

    import pymysql  # type: ignore
    conn = pymysql.connect(host=host, port=port, database=dbname, user=user,
                           password=password, connect_timeout=timeout)
    return "PyMySQL", conn


def ping_sql(db_type: str) -> str:
    return "SELECT 1 FROM dual" if normalize_db_type(db_type) == "oracle" else "SELECT 1"


def close_quietly(conn) -> None:
    if conn is None:
        return
    try:
        conn.close()
    except Exception:
        pass
