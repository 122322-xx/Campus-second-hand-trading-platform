"""Initialize only missing local keys. Optionally align the original synthetic students."""
import argparse
import base64
import csv
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

from cryptography.exceptions import InvalidTag
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.config import ENV_FILE, db_options, jwt_options, phone_keys
from app.db import transaction
from app.security import read_phone
from generate_demo_data import SEED, generate_records


def initialize():
    if not ENV_FILE.is_file():
        raise SystemExit("Copy backend/.env.example to backend/.env and fill in DB_PASSWORD first.")
    env = dotenv_values(ENV_FILE, interpolate=False)
    text = ENV_FILE.read_text("utf-8")
    for key in ("JWT_SECRET", "PHONE_ENC_KEY", "PHONE_HMAC_KEY"):
        value = os.getenv(key, env.get(key))
        if value and not value.startswith("replace_with_"):
            continue
        if key in os.environ:
            raise SystemExit(f"Please unset the empty environment override for {key}.")
        new = base64.b64encode(secrets.token_bytes(32)).decode() if key == "PHONE_ENC_KEY" else secrets.token_urlsafe(40)
        lines = text.splitlines()
        matches = [i for i, line in enumerate(lines) if line.strip().startswith(key + "=")]
        if len(matches) > 1 or (not matches and key in env):
            raise SystemExit(f"Please check {key} in backend/.env.")
        if matches:
            lines[matches[0]] = f"{key}={new}"
        else:
            lines.append(f"{key}={new}")
        text = "\n".join(lines) + "\n"
        print(f"Generated {key} locally.")
    if text != ENV_FILE.read_text("utf-8"):
        # Preserve the file's existing NTFS permissions.
        ENV_FILE.write_text(text, encoding="utf-8")
    jwt_options()
    phone_keys()
    print("Backend keys ready (values hidden).")


def align():
    if db_options()["host"] != "127.0.0.1":
        raise SystemExit("Only run on the local demo database.")
    path = ROOT / "data/students.csv"
    manifest = json.loads((ROOT / "data/demo_manifest.json").read_text("utf-8"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["files"][path.name]["sha256"]:
        raise SystemExit("Original students.csv required.")
    with path.open(encoding="utf-8", newline="") as infile:
        original = list(csv.DictReader(infile))
    local = generate_records(SEED, *phone_keys())[path.name]
    if len(original) != len(local) or len(local) != 240:
        raise SystemExit("Unexpected demo dataset.")
    changed = 0
    with transaction() as db:
        for src, regen in zip(original, local, strict=True):
            identity = ("user_id", "student_no", "phone_tail", "password_hash")
            if any(str(regen[k]) != src[k] for k in identity):
                raise SystemExit("Seed generator mismatch. Rolling back.")
            row = db.one("""SELECT user_id,student_no,phone_tail,password_hash,phone_cipher,phone_fingerprint
                            FROM student_user WHERE user_id=%s FOR UPDATE""", (regen["user_id"],))
            if not row or any(str(row[k]) != src[k] for k in identity):
                raise SystemExit("Missing or changed demo account. Rolling back.")
            cipher, mac = row["phone_cipher"], row["phone_fingerprint"]
            try:
                if read_phone(cipher, mac)[-4:] == row["phone_tail"]:
                    continue
            except (InvalidTag, ValueError):
                pass
            if bytes(cipher).hex() != src["phone_cipher"] or mac != src["phone_fingerprint"]:
                raise SystemExit("Changed phone data, refusing to overwrite. Rolling back.")
            cipher = bytes.fromhex(regen["phone_cipher"])
            mac = regen["phone_fingerprint"]
            if read_phone(cipher, mac)[-4:] != row["phone_tail"]:
                raise SystemExit("Phone verification failed.")
            db.execute("""UPDATE student_user SET phone_cipher=%s,phone_fingerprint=%s,updated_at=updated_at
                          WHERE user_id=%s""", (cipher, mac, regen["user_id"]))
            changed += 1
    print(f"Verified {len(local)} synthetic users, aligned {changed} phone pairs. No CSV modified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--align-demo", action="store_true", help="Only for local original seed data")
    args = parser.parse_args()
    initialize()
    if args.align_demo:
        align()
