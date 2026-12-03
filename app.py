import logging
import math
import os
from typing import Any

import speedtest
from flask import Flask, flash, redirect, render_template, url_for, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from wtforms.validators import ValidationError

csrf = CSRFProtect()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri=os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
)

def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        MAX_CONTENT_LENGTH=16 * 1024,
        WTF_CSRF_TIME_LIMIT=3600,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0") == "1",
        DEBUG=False,
        TESTING=False,
    )
    if test_config:
        app.config.update(test_config)

    # A secret is mandatory outside tests; never ship a fixed production secret.
    if not app.config.get("SECRET_KEY"):
        if app.config.get("TESTING"):
            app.config["SECRET_KEY"] = "test-only-secret"
        else:
            raise RuntimeError(
                "SECRET_KEY is missing. Copy .env.example to .env and set a random secret."
            )

    csrf.init_app(app)
    limiter.init_app(app)

    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    logger = logging.getLogger("speedtest")

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'self'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        if request_is_https(response):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.get("/")
    def home():
        return render_template("home.html", result=None)

    @app.post("/run-test")
    @limiter.limit("3 per minute")
    def run_test():
        try:
            result = perform_speed_test()
            return render_template("home.html", result=result)
        except (speedtest.SpeedtestException, OSError, TimeoutError) as exc:
            logger.warning("Speed test failed: %s", type(exc).__name__)
            flash("Le test n'a pas pu aboutir. Vérifie ta connexion puis réessaie.", "error")
            return redirect(url_for("home"))
        except Exception:
            logger.exception("Unexpected speed test failure")
            flash("Une erreur inattendue est survenue pendant le test.", "error")
            return redirect(url_for("home"))

    @app.errorhandler(429)
    def rate_limit_exceeded(_error):
        flash("Trop de tests ont été lancés. Attends une minute avant de réessayer.", "error")
        return render_template("home.html", result=None), 429

    @app.errorhandler(413)
    def request_too_large(_error):
        return "Requête trop volumineuse.", 413

    return app


def request_is_https(response: Any) -> bool:
    # Enable HSTS only when TLS is actually terminated in front of this app.
    return request.is_secure


def perform_speed_test() -> dict:
    tester = speedtest.Speedtest(timeout=20, secure=True)
    tester.get_servers()
    tester.get_best_server()
    download_bps = tester.download()
    upload_bps = tester.upload()
    data = tester.results.dict()
    client = data.get("client") or {}

    values = [download_bps, upload_bps, data.get("ping", 0)]
    if not all(isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
               for value in values):
        raise ValueError("Invalid measurement returned by speedtest-cli")

    return {
        "download": round(download_bps / 1_000_000, 2),
        "upload": round(upload_bps / 1_000_000, 2),
        "ping": round(float(data.get("ping", 0)), 1),
        "isp": str(client.get("isp") or "Non disponible")[:120],
        "country": str(client.get("country") or "")[:80],
        "server": str((data.get("server") or {}).get("name") or "Non disponible")[:120],
    }


app = create_app()

if __name__ == "__main__":
    # Local development only. For deployment, use Gunicorn (see README).
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
