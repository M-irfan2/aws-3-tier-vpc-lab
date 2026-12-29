import os
import psycopg2
from http.server import BaseHTTPRequestHandler, HTTPServer


def get_conn():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        dbname="labdb",
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASS"],
        connect_timeout=5,
    )


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = 200, "app tier is up\n"

        if self.path == "/":
            try:
                conn = get_conn()
                cur = conn.cursor()
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS visits "
                    "(id SERIAL PRIMARY KEY, "
                    "visited_at TIMESTAMPTZ DEFAULT now(), client TEXT)"
                )
                cur.execute(
                    "INSERT INTO visits (client) VALUES (%s)",
                    (self.headers.get("X-Real-IP", self.client_address[0]),),
                )
                cur.execute("SELECT count(*) FROM visits")
                count = cur.fetchone()[0]
                conn.commit()
                conn.close()
                body = (
                    "Hello from the 3-tier lab!\n"
                    f"This page has been viewed {count} times (stored in RDS).\n"
                )
            except Exception as exc:
                status, body = 500, f"Database error: {exc}\n"
        elif self.path != "/health":
            status, body = 404, "not found\n"

        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body.encode())


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
