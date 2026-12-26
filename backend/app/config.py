import base64
import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import dotenv_values

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class ConfigError(Exception):
    pass


def settings():
    values = dotenv_values(ENV_FILE, interpolate=False)
    return {**values, **os.environ}


def required(env, name):
    value = env.get(name)
    if not value or value == "change_me" or value.startswith("replace_with_"):
        raise ConfigError(name)
    return value


def _ai_value(env, name):
    """Return a usable AI setting, treating the example placeholders as empty."""
    value = (env.get(name) or "").strip()
    placeholders = {
        "change_me",
        "https://your-ai-api.example.com",
        "your_model",
    }
    if not value or value in placeholders or value.startswith("replace_with_"):
        return ""
    return value


def db_options():
    env = settings()
    if required(env, "DB_USER") != "cx_app" or required(env, "DB_NAME") != "bookcycle":
        raise ConfigError("DB_USER/DB_NAME")
    try:
        port = int(env.get("DB_PORT") or 3306)
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ConfigError("DB_PORT") from None
    return dict(
        host=required(env, "DB_HOST"), port=port, database="bookcycle", user="cx_app",
        password=required(env, "DB_PASSWORD"), connection_timeout=4,
        charset="utf8mb4", allow_local_infile=False, autocommit=False,
    )


def jwt_options():
    env = settings()
    secret = required(env, "JWT_SECRET").encode()
    try:
        minutes = int(env.get("JWT_EXPIRE_MINUTES") or 720)
        if len(secret) < 32 or not 1 <= minutes <= 10080:
            raise ValueError
    except ValueError:
        raise ConfigError("JWT_SECRET/JWT_EXPIRE_MINUTES") from None
    return secret, minutes


def phone_keys():
    env = settings()
    try:
        enc = base64.b64decode(required(env, "PHONE_ENC_KEY"), validate=True)
        mac = required(env, "PHONE_HMAC_KEY").encode()
        if len(enc) != 32 or len(mac) < 32 or enc == mac:
            raise ValueError
    except ValueError:
        raise ConfigError("PHONE_ENC_KEY/PHONE_HMAC_KEY") from None
    return enc, mac


def ai_options():
    """Read AI mode and provider settings; never log or return the API key."""
    env = settings()
    mode = (env.get("AI_MODE") or "mock").strip().lower()
    if mode not in {"mock", "real"}:
        raise ConfigError("AI_MODE")
    try:
        timeout = int(env.get("AI_TIMEOUT_SECONDS") or 20)
        if not 1 <= timeout <= 120:
            raise ValueError
    except (TypeError, ValueError):
        raise ConfigError("AI_TIMEOUT_SECONDS") from None
    options = {
        "mode": mode,
        "timeout": timeout,
        "base": "",
        "api_key": "",
        "model": "mock-rule-v1",
        "provider": "mock",
    }
    if mode == "real":
        explicit_key = _ai_value(env, "LLM_API_KEY")
        deepseek_key = _ai_value(env, "DEEPSEEK_API_KEY")
        base = _ai_value(env, "LLM_API_BASE")
        model = _ai_value(env, "LLM_MODEL")

        # Local preset: exporting DEEPSEEK_API_KEY should be enough. An explicit
        # LLM_API_KEY still selects the generic OpenAI-compatible configuration.
        if not explicit_key and deepseek_key:
            options.update(
                api_key=deepseek_key,
                base=(base or "https://api.deepseek.com").rstrip("/"),
                model=model or "deepseek-flash",
            )
        else:
            if not explicit_key:
                raise ConfigError("LLM_API_KEY/DEEPSEEK_API_KEY")
            if not base:
                raise ConfigError("LLM_API_BASE")
            if not model:
                raise ConfigError("LLM_MODEL")
            options.update(
                api_key=explicit_key,
                base=base.rstrip("/"),
                model=model,
            )

        host = (urlparse(options["base"]).hostname or "").lower()
        options["provider"] = (
            "deepseek" if host == "api.deepseek.com" or host.endswith(".deepseek.com")
            else "openai_compatible"
        )
    return options


def backup_options():
    """Local backup paths/login profile. Never read or return a DB password."""
    env = settings()
    root = Path(__file__).resolve().parents[2]
    login_path = (env.get("BACKUP_LOGIN_PATH") or "local").strip()
    if not login_path or any(ch.isspace() for ch in login_path):
        raise ConfigError("BACKUP_LOGIN_PATH")
    backup_dir = (env.get("BACKUP_DIR") or str(root / "backups")).strip()
    secure_dir = (env.get("MYSQL_SECURE_FILE_PRIV") or "").strip()
    return {"login_path": login_path, "backup_dir": backup_dir, "secure_dir": secure_dir}
