"""Auth and data-access tests. Needs: pip install pytest mongomock-motor
Run from backend/:  python -m pytest test_security.py
"""
import os
import re
import threading

import pytest
from mongomock_motor import AsyncMongoMockClient

os.environ["JWT_SECRET"] = "test-secret-that-is-longer-than-32-chars"
os.environ["MONGO_URI"] = "mongodb://localhost:1"
os.environ["GOOGLE_API_KEY"] = "not-a-real-key"

import dotenv  # noqa: E402
dotenv.load_dotenv = lambda *a, **k: False  # keep the real .env out of tests

import database  # noqa: E402
database.db = AsyncMongoMockClient()["test"]

import main  # noqa: E402
import security  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from google.auth.exceptions import TransportError  # noqa: E402

PW = "correct horse"


@pytest.fixture
def client(monkeypatch):
    fresh = AsyncMongoMockClient()["test"]
    for module in (main, security, database):
        monkeypatch.setattr(module, "db", fresh)

    async def skip_connect():
        return None

    monkeypatch.setattr(main, "connect_to_mongo", skip_connect)
    monkeypatch.setattr(main, "get_llama_clinical_analysis", lambda message, history: {"emotion_tag": "Calm"})
    for name in ("auth_ip_limit", "failed_login_limit", "chat_minute_limit", "chat_day_limit", "greeting_limit"):
        getattr(security, name)._hits.clear()
    with TestClient(main.app) as c:
        c.db = fresh
        c.contexts = []

        def fake_reply(message, history):
            c.contexts.append(" ".join(turn["user"] for turn in history))
            return f"reply to {message}"

        monkeypatch.setattr(main, "generate_llama_response", fake_reply)
        yield c


def signup(client, email):
    r = client.post("/auth/signup", json={"email": email, "password": PW, "full_name": "T"})
    assert r.status_code == 200, r.text
    return r.json(), {"Authorization": f"Bearer {r.json()['token']}"}


def run(client, coro_fn):
    return client.portal.call(coro_fn)


def google(monkeypatch, **claims):
    info = {"sub": "g1", "email": "g@x.com", "email_verified": True, "name": "G", **claims}
    monkeypatch.setattr(main, "verify_google_token", lambda token: info)


def test_every_data_route_needs_a_token(client):
    public = {"/auth/signup", "/auth/signin", "/auth/google"}
    checked = 0
    for route in main.app.routes:
        if getattr(route, "dependant", None) is None or route.path in public:
            continue
        for method in route.methods:
            path = re.sub(r"{.*?}", "x", route.path)
            body = {"json": {"message": "hi"}} if method == "POST" else {}
            assert client.request(method, path, **body).status_code == 401, route.path
            checked += 1
    assert checked == 8


def test_bad_and_expired_tokens_are_refused(client, monkeypatch):
    user, headers = signup(client, "a@x.com")
    assert client.get("/sessions", headers=headers).status_code == 200
    assert client.get("/sessions", headers={"Authorization": "Bearer nope"}).status_code == 401
    monkeypatch.setattr(security, "TOKEN_DAYS", -1)
    old = security.create_token(user["user_id"])
    assert client.get("/sessions", headers={"Authorization": f"Bearer {old}"}).status_code == 401


def test_users_cannot_read_or_delete_each_others_chats(client):
    _, a = signup(client, "a@x.com")
    _, b = signup(client, "b@x.com")
    assert client.post("/chat", json={"message": "private", "session_id": "s1"}, headers=a).status_code == 200
    assert client.get("/session/s1", headers=b).json() == []
    assert client.get("/history", headers=b).json() == []
    assert client.delete("/session/s1", headers=b).json()["deleted"] == 0
    assert len(client.get("/session/s1", headers=a).json()) == 1
    assert client.delete("/session/s1", headers=a).json()["deleted"] == 1


def test_anonymous_chat_is_not_stored_or_shared(client):
    _, a = signup(client, "a@x.com")
    _, b = signup(client, "b@x.com")
    client.post("/chat", json={"message": "secret-a", "anonymous": True}, headers=a)
    client.post("/chat", json={"message": "hi", "anonymous": True,
                               "recent": [{"message": "mine-b", "ai_reply": "ok"}]}, headers=b)
    assert "secret-a" not in client.contexts[-1] and "mine-b" in client.contexts[-1]
    assert run(client, lambda: client.db.sessions.count_documents({})) == 0


def test_passwords_are_hashed_and_old_ones_upgraded(client):
    signup(client, "A@X.com")
    user = run(client, lambda: client.db.users.find_one({"email": "a@x.com"}))
    assert security.is_hashed(user["password"])
    run(client, lambda: client.db.users.insert_one(
        {"email": "Old@x.com", "password": "123", "auth_provider": "email"}))
    ok = client.post("/auth/signin", json={"email": "Old@x.com", "password": "123"})
    assert ok.status_code == 200
    old = run(client, lambda: client.db.users.find_one({"email": "Old@x.com"}))
    assert security.is_hashed(old["password"])
    assert client.post("/auth/signin", json={"email": "Old@x.com", "password": "123"}).status_code == 200


def test_failed_logins_do_not_create_accounts_and_are_limited(client):
    signup(client, "a@x.com")
    for _ in range(10):
        assert client.post("/auth/signin", json={"email": "a@x.com", "password": "wrong"}).status_code == 401
    assert client.post("/auth/signin", json={"email": "a@x.com", "password": PW}).status_code == 429
    assert client.post("/auth/signin", json={"email": "no@x.com", "password": "wrong"}).status_code == 401
    assert run(client, lambda: client.db.users.count_documents({})) == 1


@pytest.mark.parametrize("body", [
    {"email": "not-an-email", "password": PW},
    {"email": "a@x.com", "password": "short"},
    {"email": "a@x.com", "password": "é" * 40},
])
def test_signup_validation(client, body):
    assert client.post("/auth/signup", json=body).status_code == 422


def test_duplicate_signup_is_refused(client):
    signup(client, "a@x.com")
    assert client.post("/auth/signup", json={"email": "A@x.com", "password": PW}).status_code == 409


def test_chat_limits(client):
    _, a = signup(client, "a@x.com")
    assert client.post("/chat", json={"message": "x" * 4001}, headers=a).status_code == 422
    codes = [client.post("/chat", json={"message": "hi"}, headers=a).status_code for _ in range(16)]
    assert codes == [200] * 15 + [429]


def test_google_creates_then_reuses_the_account(client, monkeypatch):
    google(monkeypatch)
    first = client.post("/auth/google", json={"token": "t"}).json()
    google(monkeypatch, email="renamed@x.com")
    second = client.post("/auth/google", json={"token": "t"}).json()
    assert first["user_id"] == second["user_id"]
    assert client.get("/sessions", headers={"Authorization": f"Bearer {second['token']}"}).status_code == 200


def test_google_refuses_unsafe_cases(client, monkeypatch):
    google(monkeypatch, email_verified=False)
    assert client.post("/auth/google", json={"token": "t"}).status_code == 400
    signup(client, "p@x.com")
    google(monkeypatch, email="p@x.com")
    assert client.post("/auth/google", json={"token": "t"}).status_code == 409
    google(monkeypatch)
    client.post("/auth/google", json={"token": "t"})
    google(monkeypatch, sub="someone-else")
    assert client.post("/auth/google", json={"token": "t"}).status_code == 409


def test_google_verification_errors(client, monkeypatch):
    def fail(error):
        def verify(token):
            raise error
        monkeypatch.setattr(main, "verify_google_token", verify)

    fail(ValueError("bad"))
    assert client.post("/auth/google", json={"token": "t"}).status_code == 401
    fail(TransportError("offline"))
    assert client.post("/auth/google", json={"token": "t"}).status_code == 503


def test_delete_account_removes_everything(client):
    _, a = signup(client, "a@x.com")
    client.post("/chat", json={"message": "hi"}, headers=a)
    assert client.delete("/auth/account", headers=a).status_code == 200
    assert run(client, lambda: client.db.sessions.count_documents({})) == 0
    assert run(client, lambda: client.db.users.count_documents({})) == 0
    assert client.get("/sessions", headers=a).status_code == 401


def test_chat_context_is_the_newest_turns_of_this_session_only(client, monkeypatch):
    _, a = signup(client, "a@x.com")
    client.post("/chat", json={"message": "old-chat", "session_id": "s1"}, headers=a)
    for n in range(3):
        client.post("/chat", json={"message": f"turn-{n}", "session_id": "s2"}, headers=a)
    assert "old-chat" not in client.contexts[-1]
    assert client.contexts[-1].index("turn-0") < client.contexts[-1].index("turn-1")
    user = run(client, lambda: client.db.users.find_one({"email": "a@x.com"}))
    newest = run(client, lambda: database.get_session_context(str(user["_id"]), "s2", 2))
    assert [d["message"] for d in newest] == ["turn-1", "turn-2"]


def test_reply_and_analysis_run_at_the_same_time(client, monkeypatch):
    both_running = threading.Barrier(2, timeout=5)  # breaks if one waits for the other

    def reply(message, context):
        both_running.wait()
        return "parallel reply"

    def analysis(message, history):
        both_running.wait()
        return {"emotion_tag": "Calm"}

    monkeypatch.setattr(main, "generate_llama_response", reply)
    monkeypatch.setattr(main, "get_llama_clinical_analysis", analysis)
    _, a = signup(client, "a@x.com")
    data = client.post("/chat", json={"message": "hi"}, headers=a).json()
    assert data["reply"] == "parallel reply" and data["analysis"] == {"emotion_tag": "Calm"}


def test_chat_survives_both_model_calls_failing(client, monkeypatch):
    def fail(*args):
        raise RuntimeError("down")

    monkeypatch.setattr(main, "generate_llama_response", fail)
    monkeypatch.setattr(main, "get_llama_clinical_analysis", fail)
    _, a = signup(client, "a@x.com")
    data = client.post("/chat", json={"message": "hi"}, headers=a).json()
    assert "trouble connecting" in data["reply"] and data["analysis"]["emotion_tag"] == "Overwhelmed"


def test_repeat_guard_never_replaces_a_safety_reply(client, monkeypatch):
    monkeypatch.setattr(main, "generate_llama_response", lambda message, history: main.SAFETY_REPLIES[0])
    _, a = signup(client, "a@x.com")
    replies = [client.post("/chat", json={"message": "i want to die"}, headers=a).json()["reply"] for _ in range(2)]
    assert replies == [main.SAFETY_REPLIES[0]] * 2


def test_short_secret_stops_startup(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "short")
    with pytest.raises(RuntimeError):
        security.jwt_secret()


def test_only_known_sites_pass_cors(client):
    def allowed(origin):
        r = client.options("/chat", headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                             "Access-Control-Request-Headers": "authorization,content-type"})
        return r.headers.get("access-control-allow-origin") == origin

    assert allowed("https://mirraai.vercel.app") and allowed("http://127.0.0.1:3001")
    assert not allowed("https://evil.example")


def test_client_and_server_use_the_same_google_client_id():
    auth_js = os.path.join(os.path.dirname(__file__), "..", "frontend", "auth.js")
    assert main.GOOGLE_CLIENT_ID in open(auth_js).read()
