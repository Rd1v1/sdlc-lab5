"""Parameterized lookup of records from a small local catalog."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, request

LOOKUP_PATH = "/vulnerabilities/sqli_blind/"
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

    @app.get(LOOKUP_PATH)
    @app.get("/vulnerabilities/sqli/")
    def lookup():
        ids = request.args.getlist("id")
        if len(ids) != 1 or not ITEM_ID.fullmatch(ids[0]):
            return jsonify(error="Specify one numeric id."), 400

        uri = Path(database).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            item = db.execute("SELECT id, name FROM objects WHERE id = ?", (int(ids[0]),)).fetchone()

        if item is None:
            return jsonify(error="Object not found."), 404
        return jsonify(id=item[0], name=item[1])

    return app


if __name__ == "__main__":
    state = Path(__file__).with_name(".state")
    state.mkdir(exist_ok=True)
    create_app(state / "objects.sqlite3").run(host="127.0.0.1", port=8045)
