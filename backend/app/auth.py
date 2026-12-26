from typing import Annotated

import jwt
from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from . import security
from .config import ConfigError
from .db import DB
from .errors import fail

router = APIRouter(prefix="/auth", tags=["账号"])
bearer = HTTPBearer(auto_error=False)
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Phone = Annotated[str, Field(pattern=r"^1[3-9][0-9]{9}$")]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Body):
    student_no: str = Field(pattern=r"^[0-9]{4,20}$")
    password: SecretStr = Field(min_length=8, max_length=128)


class Registration(Login):
    nickname: Name
    campus: Name
    phone: Phone


class ProfileUpdate(Body):
    nickname: Name | None = None
    campus: Name | None = None
    phone: Phone | None = None


def profile(db, user_id):
    row = db.one("""SELECT user_id,nickname,campus,status,phone_cipher,phone_fingerprint,phone_tail
                    FROM student_user WHERE user_id=%s""", (user_id,))
    if not row or row.pop("status") != "ACTIVE":
        fail(403, "INACTIVE", "账号不可用")
    cipher, fingerprint = row.pop("phone_cipher"), row.pop("phone_fingerprint")
    tail = row.pop("phone_tail")
    try:
        phone = security.read_phone(cipher, fingerprint)
        row["phone_masked"] = phone[:3] + "****" + phone[-4:]
    except (ConfigError, InvalidTag, ValueError):
        # Imported demo records may have been created with another local key.
        row["phone_masked"] = "*******" + tail
    row["roles"] = [r["role_code"] for r in db.all(
        """SELECT r.role_code FROM user_role u JOIN sys_role r USING(role_id)
           WHERE u.user_id=%s ORDER BY r.role_code""", (user_id,))]
    return row


def current_user(db: DB, authorization: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if not authorization:
        fail(401, "LOGIN_REQUIRED", "请先登录")
    try:
        claims = security.decode_token(authorization.credentials)
        uid = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        fail(401, "INVALID_TOKEN", "登录已失效，请重新登录")
    if db.one("""SELECT 1 FROM operation_audit
                 WHERE object_type='SESSION' AND object_id=%s AND action='LOGOUT'
                   AND detail_json->>'$.jti'=%s LIMIT 1""", (uid, claims["jti"])):
        fail(401, "INVALID_TOKEN", "已退出登录")
    user = profile(db, uid)
    db.execute("SET @app_user_id=%s", (uid,))
    return user, claims["jti"]


Session = Annotated[tuple, Depends(current_user)]


def roles(*allowed, write=False):
    def check(session: Session):
        user, _ = session
        granted = set(user["roles"])
        if not granted.intersection(allowed) or (write and "AUDITOR" in granted):
            fail(403, "FORBIDDEN", "当前角色无权执行此操作")
        return user
    return check


Student = Annotated[dict, Depends(roles("STUDENT", write=True))]
Admin = Annotated[dict, Depends(roles("ADMIN", write=True))]
Auditor = Annotated[dict, Depends(roles("ADMIN", "AUDITOR"))]


@router.post("/register", status_code=201, summary="注册学生账号")
def register(data: Registration, db: DB):
    phone = security.protect_phone(data.phone)
    uid = db.insert("""INSERT INTO student_user
        (student_no,nickname,campus,password_hash,phone_cipher,phone_fingerprint,phone_tail)
        VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (data.student_no, data.nickname, data.campus,
         security.hasher.hash(data.password.get_secret_value()), *phone))
    if db.execute("""INSERT INTO user_role(user_id,role_id)
                   SELECT %s,role_id FROM sys_role WHERE role_code='STUDENT'""", (uid,)) != 1:
        fail(503, "SEED_MISSING", "请先导入角色数据")
    return profile(db, uid)


@router.post("/login", summary="使用学号登录并获取 Bearer 令牌")
def login(data: Login, db: DB):
    row = db.one("SELECT user_id,password_hash FROM student_user WHERE student_no=%s",
                 (data.student_no,))
    stored = row["password_hash"] if row else security.DUMMY_HASH
    if not security.verify_password(stored, data.password.get_secret_value()) or not row:
        fail(401, "LOGIN_FAILED", "学号或密码错误")
    user = profile(db, row["user_id"])
    return {**security.issue_token(row["user_id"]), "user": user}


@router.post("/logout", status_code=204, summary="注销当前令牌")
def logout(session: Session, db: DB):
    user, jti = session
    db.execute("""INSERT INTO operation_audit(user_id,action,object_type,object_id,detail_json)
                  VALUES (%s,'LOGOUT','SESSION',%s,JSON_OBJECT('jti',%s))""",
               (user["user_id"], user["user_id"], jti))


@router.get("/me", summary="查看个人资料和角色")
def me(session: Session):
    return session[0]


@router.patch("/me", summary="修改昵称、校区或手机号")
def update_profile(data: ProfileUpdate, user: Student, db: DB):
    uid = user["user_id"]
    if data.nickname or data.campus:
        db.execute("""UPDATE student_user SET nickname=COALESCE(%s,nickname),
                      campus=COALESCE(%s,campus) WHERE user_id=%s""",
                   (data.nickname, data.campus, uid))
    if data.phone:
        db.execute("""UPDATE student_user SET phone_cipher=%s,phone_fingerprint=%s,
                      phone_tail=%s WHERE user_id=%s""", (*security.protect_phone(data.phone), uid))
    return profile(db, uid)
