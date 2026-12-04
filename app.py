#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Katalog Kartu Sakura — program web untuk mengelola katalog kartu.
Features:
  - Menampilkan katalog kartu lewat website
  - Tambah / edit / hapus data kartu
  - Filter pencarian (nama, fraksi, atribut, keyword, tipe teks)
  - Cek duplikat: mencegah penambahan kartu yang namanya sudah ada
  - Bisa dijalankan di lokal maupun VPS (bind 0.0.0.0)

Penjalanan:
  python3 app.py                    # otomatis menjalankan di http://0.0.0.0:8000
  HOST=0.0.0.0 PORT=3000 python3 app.py
Data disimpan di SQLite (files: cards.db), diisi otomatis dari cards_seed.json
pada pertama kali dijalankan.
"""

import json
import os
import re
import sqlite3
from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cards.db")
SEED_PATH = os.path.join(BASE_DIR, "cards_seed.json")

app = Flask(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    subtitle      TEXT DEFAULT '',
    cost          INTEGER,
    power         INTEGER,
    power_buff    INTEGER,
    faction       TEXT DEFAULT '',
    faction_desc  TEXT DEFAULT '',
    attribute     TEXT DEFAULT '',
    attribute_desc TEXT DEFAULT '',
    text_type     TEXT DEFAULT '',
    keyword       TEXT DEFAULT '',
    text          TEXT DEFAULT '',
    extra         TEXT DEFAULT '',
    created_at    TEXT DEFAULT (datetime('now', 'localtime')),
    updated_at    TEXT DEFAULT (datetime('now', 'localtime'))
);
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed=True):
    conn = get_db()
    try:
        conn.execute(SCHEMA)
        if seed:
            count = conn.execute("SELECT COUNT(*) AS c FROM cards").fetchone()["c"]
            if count == 0 and os.path.exists(SEED_PATH):
                with open(SEED_PATH, "r", encoding="utf-8") as f:
                    cards = json.load(f)
                for c in cards:
                    conn.execute(
                        """INSERT INTO cards
                           (name, subtitle, cost, power, power_buff, faction, faction_desc,
                            attribute, attribute_desc, text_type, keyword, text, extra)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            c.get("name", ""),
                            c.get("subtitle", ""),
                            c.get("cost"),
                            c.get("power"),
                            c.get("power_buff"),
                            c.get("faction", ""),
                            c.get("faction_desc", ""),
                            c.get("attribute", ""),
                            c.get("attribute_desc", ""),
                            c.get("text_type", ""),
                            c.get("keyword", ""),
                            c.get("text", ""),
                            c.get("extra", ""),
                        ),
                    )
                conn.commit()
                print(f"[seed] {len(cards)} kartu diimpor dari cards_seed.json")
    finally:
        conn.close()


def parse_number(value):
    """Ambil angka pertama dari string seperti '7 [Varian/Buff: 8]'."""
    if value is None:
        return None
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m else None


def normalize_name(name):
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def row_to_dict(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "subtitle": row["subtitle"] or "",
        "cost": row["cost"],
        "power": row["power"],
        "power_buff": row["power_buff"],
        "faction": row["faction"] or "",
        "faction_desc": row["faction_desc"] or "",
        "attribute": row["attribute"] or "",
        "attribute_desc": row["attribute_desc"] or "",
        "text_type": row["text_type"] or "",
        "keyword": row["keyword"] or "",
        "text": row["text"] or "",
        "extra": row["extra"] or "",
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def validate_card(data, conn, exclude_id=None):
    """Validasi input kartu. Mengembalikan (errors, normalized)."""
    errors = []
    name = (data.get("name") or "").strip()
    if not name:
        errors.append("Nama kartu wajib diisi.")
    else:
        # Cek duplikat nama (tidak sensitif huruf besar/kecil)
        if exclude_id is not None:
            row = conn.execute(
                "SELECT id FROM cards WHERE lower(name) = ? AND id != ? LIMIT 1",
                (name.lower(), exclude_id),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT id FROM cards WHERE lower(name) = ? LIMIT 1",
                (name.lower(),),
            ).fetchone()
        if row:
            errors.append(
                f"Kartu dengan nama \"{name}\" sudah ada di database (ID {row['id']}). "
                "Gunakan nama lain atau edit kartu yang sudah ada."
            )

    subtitle = (data.get("subtitle") or "").strip()
    cost = parse_number(data.get("cost"))
    power = parse_number(data.get("power"))
    power_buff = parse_number(data.get("power_buff")) if data.get("power_buff") not in (None, "") else None

    normalized = {
        "name": name,
        "subtitle": subtitle,
        "cost": cost,
        "power": power,
        "power_buff": power_buff,
        "faction": (data.get("faction") or "").strip(),
        "faction_desc": (data.get("faction_desc") or "").strip(),
        "attribute": (data.get("attribute") or "").strip(),
        "attribute_desc": (data.get("attribute_desc") or "").strip(),
        "text_type": (data.get("text_type") or "").strip(),
        "keyword": (data.get("keyword") or "").strip(),
        "text": (data.get("text") or "").strip(),
        "extra": (data.get("extra") or "").strip(),
    }
    return errors, normalized


# ---------------- Page ----------------

@app.route("/")
def index():
    return render_template("index.html")


# ---------------- API ----------------

@app.get("/api/cards")
def api_cards():
    q = (request.args.get("q") or "").strip()
    faction = (request.args.get("faction") or "").strip()
    attribute = (request.args.get("attribute") or "").strip()
    keyword = (request.args.get("keyword") or "").strip()
    text_type = (request.args.get("text_type") or "").strip()
    sort = (request.args.get("sort") or "name").strip()

    conn = get_db()
    try:
        sql = "SELECT * FROM cards WHERE 1=1"
        params = []
        if q:
            sql += " AND (lower(name) LIKE ? OR lower(subtitle) LIKE ? OR lower(text) LIKE ?)"
            like = f"%{q.lower()}%"
            params += [like, like, like]
        if faction:
            sql += " AND faction = ?"
            params.append(faction)
        if attribute:
            sql += " AND attribute = ?"
            params.append(attribute)
        if keyword:
            sql += " AND keyword LIKE ?"
            params.append(f"%{keyword}%")
        if text_type:
            sql += " AND text_type = ?"
            params.append(text_type)

        order_map = {
            "name": "name ASC",
            "cost": "cost ASC, name ASC",
            "power": "power DESC, name ASC",
        }
        sql += " ORDER BY " + order_map.get(sort, "name ASC")
        rows = conn.execute(sql, params).fetchall()
        return jsonify([row_to_dict(r) for r in rows])
    finally:
        conn.close()


@app.get("/api/filters")
def api_filters():
    conn = get_db()
    try:
        factions = [r["faction"] for r in conn.execute(
            "SELECT DISTINCT faction FROM cards WHERE faction != '' ORDER BY faction"
        ).fetchall()]
        attributes = [r["attribute"] for r in conn.execute(
            "SELECT DISTINCT attribute FROM cards WHERE attribute != '' ORDER BY attribute"
        ).fetchall()]
        keywords = [r["keyword"] for r in conn.execute(
            "SELECT DISTINCT keyword FROM cards WHERE keyword != '' ORDER BY keyword"
        ).fetchall()]
        text_types = [r["text_type"] for r in conn.execute(
            "SELECT DISTINCT text_type FROM cards WHERE text_type != '' ORDER BY text_type"
        ).fetchall()]
        return jsonify({
            "factions": factions,
            "attributes": attributes,
            "keywords": keywords,
            "text_types": text_types,
        })
    finally:
        conn.close()


@app.get("/api/cards/check")
def api_check():
    """Cek apakah nama kartu sudah ada di database."""
    name = (request.args.get("name") or "").strip()
    if not name:
        return jsonify({"exists": False, "name": ""})
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, name FROM cards WHERE lower(name) = ? LIMIT 1",
            (name.lower(),),
        ).fetchone()
        if row:
            return jsonify({"exists": True, "name": row["name"], "id": row["id"]})
        return jsonify({"exists": False, "name": name})
    finally:
        conn.close()


@app.post("/api/cards")
def api_create():
    data = request.get_json(silent=True) or {}
    conn = get_db()
    try:
        errors, card = validate_card(data, conn)
        if errors:
            return jsonify({"error": " ".join(errors), "errors": errors}), 409
        conn.execute(
            """INSERT INTO cards
               (name, subtitle, cost, power, power_buff, faction, faction_desc,
                attribute, attribute_desc, text_type, keyword, text, extra)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                card["name"], card["subtitle"], card["cost"], card["power"],
                card["power_buff"], card["faction"], card["faction_desc"],
                card["attribute"], card["attribute_desc"], card["text_type"],
                card["keyword"], card["text"], card["extra"],
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM cards WHERE name = ? ORDER BY id DESC LIMIT 1",
                           (card["name"],)).fetchone()
        return jsonify(row_to_dict(row)), 201
    finally:
        conn.close()


@app.put("/api/cards/<int:card_id>")
def api_update(card_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        if not row:
            return jsonify({"error": "Kartu tidak ditemukan."}), 404
        errors, card = validate_card(data, conn, exclude_id=card_id)
        if errors:
            return jsonify({"error": " ".join(errors), "errors": errors}), 409
        conn.execute(
            """UPDATE cards SET
                 name=?, subtitle=?, cost=?, power=?, power_buff=?,
                 faction=?, faction_desc=?, attribute=?, attribute_desc=?,
                 text_type=?, keyword=?, text=?, extra=?,
                 updated_at=datetime('now','localtime')
               WHERE id=?""",
            (
                card["name"], card["subtitle"], card["cost"], card["power"],
                card["power_buff"], card["faction"], card["faction_desc"],
                card["attribute"], card["attribute_desc"], card["text_type"],
                card["keyword"], card["text"], card["extra"], card_id,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        return jsonify(row_to_dict(row))
    finally:
        conn.close()


@app.delete("/api/cards/<int:card_id>")
def api_delete(card_id):
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM cards WHERE id = ?", (card_id,)).fetchone()
        if not row:
            return jsonify({"error": "Kartu tidak ditemukan."}), 404
        conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
        conn.commit()
        return jsonify({"success": True, "id": card_id})
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    print(f"Katalog Kartu dijalankan di http://localhost:{port}")
    app.run(host=host, port=port, debug=False)
