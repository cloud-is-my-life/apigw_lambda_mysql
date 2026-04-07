import os

import pymysql

_conn = None


def _ssl_connect_options(host: str) -> dict[str, object] | None:
    mode = os.environ.get("DB_SSL_MODE", "auto").strip().lower()

    if mode == "auto":
        mode = "required" if host.endswith(".rds.amazonaws.com") else "disabled"

    if mode in {"disabled", "off", "false", "0"}:
        return None

    ssl_options: dict[str, object] = {}
    ssl_ca = os.environ.get("DB_SSL_CA")
    if ssl_ca:
        ssl_options["ca"] = ssl_ca

    if mode == "verify_identity":
        ssl_options["verify_mode"] = "required"
        ssl_options["check_hostname"] = True
    elif mode == "verify_ca":
        ssl_options["verify_mode"] = "required"
        ssl_options["check_hostname"] = False
    else:
        ssl_options["verify_mode"] = "none"

    return ssl_options


def get_connection():
    global _conn

    if _conn is None or not _is_alive(_conn):
        host = os.environ["DB_HOST"]
        ssl_options = _ssl_connect_options(host)

        if ssl_options is not None:
            _conn = pymysql.connect(
                host=host,
                port=int(os.environ.get("DB_PORT", 3306)),
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"],
                database=os.environ.get("DB_NAME", "skills"),
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
                ssl=ssl_options,
            )
        else:
            _conn = pymysql.connect(
                host=host,
                port=int(os.environ.get("DB_PORT", 3306)),
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"],
                database=os.environ.get("DB_NAME", "skills"),
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
                ssl_disabled=True,
            )

    return _conn


def _is_alive(conn) -> bool:
    try:
        conn.ping(reconnect=False)
        return True
    except Exception:
        return False
