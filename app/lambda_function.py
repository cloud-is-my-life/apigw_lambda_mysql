import json
from db import get_connection


def lambda_handler(event, context):
    method, resource, path_params = _resolve_request(event)

    routes = {
        ("GET", "/products"): get_products,
        ("GET", "/products/{id}"): get_product,
        ("POST", "/products"): create_product,
        ("PUT", "/products/{id}"): update_product,
        ("DELETE", "/products/{id}"): delete_product,
    }

    handler_fn = routes.get((method, resource))
    if handler_fn is None:
        return _resp(404, {"message": "Not found"})

    try:
        return handler_fn(event, path_params)
    except Exception as e:
        return _resp(500, {"message": str(e)})


# ── handlers ──────────────────────────────────────────────


def get_products(event, _):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM products ORDER BY id DESC")
        rows = cur.fetchall()
    return _resp(200, rows)


def get_product(event, path_params):
    product_id = path_params["id"]
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        row = cur.fetchone()
    if row is None:
        return _resp(404, {"message": "Product not found"})
    return _resp(200, row)


def create_product(event, _):
    body = _parse_body(event)
    name = body.get("name")
    price = body.get("price")
    stock = body.get("stock", 0)

    if not name or price is None:
        return _resp(400, {"message": "name and price are required"})

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO products (name, price, stock) VALUES (%s, %s, %s)",
                (name, price, stock),
            )
        conn.commit()
        product_id = cur.lastrowid
    except Exception:
        conn.rollback()
        raise

    return _resp(201, {"id": product_id, "name": name, "price": price, "stock": stock})


def update_product(event, path_params):
    product_id = path_params["id"]
    body = _parse_body(event)

    fields = {k: v for k, v in body.items() if k in ("name", "price", "stock")}
    if not fields:
        return _resp(400, {"message": "Nothing to update"})

    set_clause = ", ".join(f"{k} = %s" for k in fields)
    values = list(fields.values()) + [product_id]

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE products SET {set_clause} WHERE id = %s", values)
        conn.commit()
        if cur.rowcount == 0:
            return _resp(404, {"message": "Product not found"})
    except Exception:
        conn.rollback()
        raise

    return _resp(200, {"message": "Updated"})


def delete_product(event, path_params):
    product_id = path_params["id"]
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM products WHERE id = %s", (product_id,))
        conn.commit()
        if cur.rowcount == 0:
            return _resp(404, {"message": "Product not found"})
    except Exception:
        conn.rollback()
        raise

    return _resp(200, {"message": "Deleted"})


# ── helpers ───────────────────────────────────────────────


def _resp(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=str),
    }


def _parse_body(event):
    body = event.get("body") or "{}"
    if isinstance(body, str):
        return json.loads(body)
    return body


def _resolve_request(event):
    path_params = event.get("pathParameters") or {}
    method = event.get("httpMethod")
    resource = event.get("resource")

    if method and resource:
        return method, resource, path_params

    request_context = event.get("requestContext") or {}
    http_context = request_context.get("http") or {}

    if method is None:
        method = http_context.get("method")

    route_key = event.get("routeKey") or request_context.get("routeKey")
    raw_path = (
        event.get("rawPath")
        or event.get("path")
        or http_context.get("path")
        or request_context.get("path")
    )

    if route_key and route_key != "$default":
        route_parts = route_key.split(" ", 1)
        if len(route_parts) == 2:
            if method is None:
                method = route_parts[0]
            resource = route_parts[1]
        else:
            resource = route_key

    if resource is None and method and raw_path:
        resource, inferred_id = _infer_resource(method, raw_path)
        if inferred_id and "id" not in path_params:
            path_params["id"] = inferred_id

    if resource == "/products/{id}" and "id" not in path_params and raw_path:
        _, inferred_id = _infer_resource(method or "GET", raw_path)
        if inferred_id:
            path_params["id"] = inferred_id

    if not method or not resource:
        raise KeyError("httpMethod")

    return method, resource, path_params


def _infer_resource(method, raw_path):
    normalized_path = _normalize_path(raw_path)

    if normalized_path == "/products" and method in ("GET", "POST"):
        return "/products", None

    if normalized_path.startswith("/products/") and method in ("GET", "PUT", "DELETE"):
        product_id = normalized_path.rsplit("/", 1)[-1]
        return "/products/{id}", product_id

    return normalized_path, None


def _normalize_path(path):
    clean = (path or "").split("?", 1)[0].rstrip("/")

    if not clean:
        return "/"

    if not clean.startswith("/"):
        clean = "/" + clean

    parts = [segment for segment in clean.split("/") if segment]
    if "products" in parts:
        index = parts.index("products")
        return "/" + "/".join(parts[index:])

    return clean
