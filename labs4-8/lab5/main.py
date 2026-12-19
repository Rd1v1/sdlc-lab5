"""Parameterized lookup of records from a small local catalog."""

import logging
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, request

LOOKUP_PATH = "/vulnerabilities/sqli_blind/"
EXAMPLE_PATH = "/vulnerabilities/sqli/"
ITEM_ID = re.compile(r"[1-9][0-9]{0,8}")


def create_app(database):
    app = Flask(__name__)
    app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS objects (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        db.executemany(
            "INSERT INTO objects(id, name) VALUES (?, ?) ON CONFLICT(id) DO NOTHING",
            [(1, "Архив"), (2, "Отчёт")],
        )

    @app.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get(LOOKUP_PATH)
    @app.get(EXAMPLE_PATH)
    def lookup():
        args = request.args
        if any(len(args.getlist(key)) != 1 for key in args):
            return jsonify(error="Repeated parameter."), 400
        if set(args) in ({"id"}, {"id", "Submit"}) and args.get("Submit", "Submit") == "Submit":
            value = args["id"]
        elif (
            request.path == EXAMPLE_PATH
            and set(args) == {"username", "password", "user_token", "Login"}
            and args["Login"] == "Login"
            and args["password"] == args["user_token"] == ""
        ):
            # The handout also shows a login URL. Only reuse its field names.
            # This public catalog must not authenticate or accept credentials.
            value = args["username"]
        else:
            return jsonify(error="Invalid lookup parameters."), 400
        if not ITEM_ID.fullmatch(value):
            return jsonify(error="Specify one numeric id."), 400

        uri = Path(database).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            item = db.execute("SELECT id, name FROM objects WHERE id = ?", (int(value),)).fetchone()

        if item is None:
            return jsonify(error="Object not found."), 404
        return jsonify(id=item[0], name=item[1])

    return app


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    state = Path(__file__).with_name(".state")
    state.mkdir(exist_ok=True)
    create_app(state / "objects.sqlite3").run(host="127.0.0.1", port=8045)
