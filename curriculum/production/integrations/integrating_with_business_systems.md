### Introduction

Everything you have shipped so far ran on your own terms. You chose the database, wrote the login, decided when to deploy and owned every line between the user and the model. A lot of AI engineering work doesn't look like that. A company buys an AI feature and expects it to work inside the tools it already runs: tickets in Zendesk, deals in Salesforce, calls in Gong, people in Workday, invoices in NetSuite. Forward-deployed engineers, the role you met in [AI Roles Explained](#/lessons/core/ai-roles-explained), spend most of their week here.

This lesson covers the plumbing that makes those integrations safe: connecting as a third-party app with OAuth, receiving webhooks you can trust, living with other people's APIs, fitting into a company's identity system, and letting a model query a database without handing it the keys. It ends with the judgment call those job postings keep naming: when a plain, deterministic integration beats an agent. In the project that follows, you'll use all of it to deploy an agent into a "client's" ticketing system.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- What changes when you build inside systems you don't own.
- The OAuth 2.0 authorization-code flow as a third-party app: scopes, PKCE, refresh tokens, safe storage and revocation.
- Webhooks: HMAC signatures, replay protection, idempotency, fast responses, retries and ordering.
- SaaS API realities: pagination, rate limits, versions and sandboxes.
- Enterprise identity: SSO, SAML and OIDC, identity providers, SCIM, RBAC and acting on behalf of a user.
- Text-to-SQL with a read-only role, query validation and row limits.
- When a deterministic integration beats an agent.

### Building inside client systems

When the system belongs to a client, four things you took for granted stop being yours.

- **You don't own the data.** You read it through an API, on the client's terms. They decide which fields you may see, how long you may keep copies and whether any of it may be sent to a model provider. [AI Governance and Regulated Data](#/lessons/agentic/ai-governance-and-regulated-data) covers the legal side.
- **You don't own the auth.** Users log in through the company's identity system, not your `/token` route, and your app gets only the access an administrator grants it.
- **You don't own the uptime.** The CRM goes down for maintenance, its API rate-limits you, and a webhook arrives twice or not at all. Your code has to expect all of this.
- **You don't own the change process.** You can't add a column to Salesforce because your prompt would like one. Changes to the client's systems go through their admins, their tickets and, at public companies, controls that auditors check (job postings call these SOX or ITGC controls: who may change what, with a record of who did).

The practical result is a stricter version of habits you already have. Ask for the least access that does the job. Log every action with who asked for it. Treat everything that arrives from outside as untrusted, and make every write safe to repeat.

### OAuth as a third-party app

In [User Accounts and Auth](#/lessons/core/user-auth) you were the **authorization server**: you checked passwords and signed JWTs for your own API. Now the roles flip. The client's system (GitHub, Salesforce, Zendesk) is the authorization server and the API you call. Your app is a third party that a user lets in. It never sees the user's password. **OAuth 2.0** is the standard way to arrange that, and almost every business API supports its **authorization-code flow**:

1. Your app sends the user's browser to the provider's authorize page with your **client ID**, a **redirect URI** and the **scopes** you want. A scope is a named slice of access, such as `contacts.read` or `tickets:write`.
1. The user logs in *at the provider* and approves the request.
1. The provider redirects back to your redirect URI with a short-lived, single-use **code**.
1. Your server exchanges the code, plus your **client secret**, for an **access token** and usually a **refresh token**.
1. You call the API with `Authorization: Bearer <access token>`. When it expires, you trade the refresh token for a new pair.

Two extra values protect the redirect. **`state`** is a random string you generate and check when the user comes back, so an attacker can't trick a user's browser into finishing a login the attacker started. **PKCE** (Proof Key for Code Exchange, said "pixie") makes a stolen code useless: you send a hash of a secret **verifier** with step 1 and the verifier itself with step 4, so only the server that started the flow can finish it. Current guidance ([RFC 9700](https://datatracker.ietf.org/doc/html/rfc9700)) says to use both.

GitHub has two kinds of third-party app. **OAuth apps** use classic broad scopes such as `repo`. **GitHub Apps** have no scopes. You pick fine-grained **permissions** when you register the app ("Issues: read and write"), an organization **installs** it on chosen repositories, and the app gets two kinds of token. An **installation token** lets the app act as itself, a bot; it lasts one hour, and you can ask for one with even fewer permissions than the app has. A **user access token** lets it act for a person who logged in. Here is that login as a GitHub App, with `state`, PKCE and encrypted token storage:

```python
# oauth_app.py: log in with GitHub as a GitHub App.   setup: uv add "fastapi[standard]" cryptography
import base64
import hashlib
import os
import secrets
import time
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse

CLIENT_ID = os.environ["GITHUB_CLIENT_ID"]  # from the app's settings page (not the app ID)
CLIENT_SECRET = os.environ["GITHUB_CLIENT_SECRET"]
REDIRECT_URI = os.environ.get("GITHUB_REDIRECT_URI", "http://localhost:8000/auth/callback")
fernet = Fernet(os.environ["TOKEN_KEY"])  # Fernet.generate_key(), kept in your secret store
PENDING: dict[str, str] = {}  # state -> PKCE verifier. Use a table or signed cookie in production
TOKENS: dict[str, dict] = {}  # GitHub login -> encrypted tokens. A Postgres table in real life
app = FastAPI()


@app.get("/auth/login")
def login():
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    PENDING[state] = verifier
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
    query = urlencode(
        {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "state": state,
            "scope": "offline_access",  # ask for an expiring token plus a refresh token
            "code_challenge": challenge.rstrip(b"=").decode(),
            "code_challenge_method": "S256",
        }
    )
    return RedirectResponse(f"https://github.com/login/oauth/authorize?{query}")


@app.get("/auth/callback")
def callback(code: str, state: str):
    verifier = PENDING.pop(state, None)  # one use only; an unknown state means a forged request
    if verifier is None:
        raise HTTPException(status_code=400, detail="unknown state")
    tokens = exchange({"code": code, "redirect_uri": REDIRECT_URI, "code_verifier": verifier})
    user = httpx.get(
        "https://api.github.com/user",
        timeout=10,
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    ).json()
    save(user["login"], tokens)
    return {"logged_in_as": user["login"]}


def exchange(params: dict) -> dict:
    """Trade a code (or a refresh token) for tokens at GitHub's token endpoint."""
    response = httpx.post(
        "https://github.com/login/oauth/access_token",
        timeout=10,
        headers={"Accept": "application/json"},
        data={"client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, **params},
    )
    body = response.json()
    if "access_token" not in body:  # GitHub reports errors with a 200 and an "error" field
        raise HTTPException(status_code=502, detail=body.get("error", "token exchange failed"))
    return body


def save(login: str, tokens: dict) -> None:
    TOKENS[login] = {  # encrypted at rest: a leaked database row is useless without TOKEN_KEY
        "access": fernet.encrypt(tokens["access_token"].encode()),
        "refresh": fernet.encrypt(tokens["refresh_token"].encode()),
        "expires_at": time.time() + tokens["expires_in"] - 60,  # refresh a minute early
    }


def access_token_for(login: str) -> str:
    """A working token for this user, refreshing it first if it has expired."""
    row = TOKENS[login]
    if time.time() > row["expires_at"]:
        refresh = fernet.decrypt(row["refresh"]).decode()
        save(login, exchange({"grant_type": "refresh_token", "refresh_token": refresh}))
        row = TOKENS[login]  # the old refresh token is now dead: GitHub rotates it
    return fernet.decrypt(row["access"]).decode()
```

GitHub's user tokens last 8 hours and its refresh tokens 6 months. Using a refresh token kills it and returns a new one, which is called **rotation**. So save the new pair before doing anything else, or the user has to log in again. Treat both tokens like passwords: encrypt them at rest with a key from Secret Manager, never log them, and keep them out of traces. **Revocation** works in both directions. Users and admins can uninstall your app or revoke its access at any time, so a `401` from a token that worked yesterday means "ask the user to reconnect," not "retry." When a customer offboards, revoke their tokens yourself through the provider's revoke endpoint and delete your copies.

### Webhooks you can trust

Polling an API every minute for new tickets is slow and burns rate limit. Instead, most business systems offer **webhooks**: you register a URL, and the system `POST`s an event to it when something happens. You sent outgoing webhooks in [Alerting and Incidents](#/lessons/production/alerting-and-incidents). Receiving them is harder, because your URL is public and anyone can `POST` to it.

**Verify the signature.** When you register the webhook, you and the provider share a secret. For each delivery, the provider computes an **HMAC** (hash-based message authentication code): a SHA-256 hash of the exact request body mixed with the secret. GitHub sends it in the `X-Hub-Signature-256` header as `sha256=<hex>`. You compute the same HMAC and compare. Only someone with the secret can produce a match, and changing one byte of the body breaks it. Three details matter. Hash the **raw bytes** you received, not JSON you parsed and re-encoded. Compare with `hmac.compare_digest`, which takes the same time whether the first character or the last one differs, so an attacker can't guess the signature one character at a time from response times. And reject failures before you parse anything.

**Block replays.** A valid signed request that someone captured still verifies if they send it again. Stripe and Slack put a timestamp inside the signed data, and their libraries reject anything older than about five minutes. GitHub doesn't sign a timestamp, but every delivery has a unique `X-GitHub-Delivery` ID, and a redelivery keeps the same one. Store each ID with a unique constraint and refuse repeats. That one table gives you replay protection and **idempotency** at the same time.

**Answer fast and hand off the work.** GitHub counts a delivery as failed if you take more than 10 seconds to respond. A model call can take longer than that. So the endpoint only verifies, records and enqueues, then returns `202 Accepted`. The worker you built in [Job Queues and Workers](#/lessons/core/job-queues-and-workers) does the slow part, and its own check-before-work idempotency covers the case where a job runs twice.

```python
# webhook.py: receive GitHub webhooks safely.   setup: uv add "fastapi[standard]" sqlmodel
import hashlib
import hmac
import json
import os
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlmodel import Field, Session, SQLModel, create_engine

WEBHOOK_SECRET = os.environ["GITHUB_WEBHOOK_SECRET"]  # the secret you typed into GitHub
engine = create_engine(os.environ.get("DATABASE_URL", "sqlite:///webhooks.db"))


class Delivery(SQLModel, table=True):
    """One row per delivery GitHub sends. The primary key is what makes it idempotent."""

    id: str = Field(primary_key=True)  # the X-GitHub-Delivery GUID
    event: str  # issues, issue_comment, ...
    payload: str  # the raw JSON, kept for debugging and replays
    status: str = "pending"  # pending -> done or failed, as in Job Queues


SQLModel.metadata.create_all(engine)
app = FastAPI()


def signature_is_valid(body: bytes, header: str | None) -> bool:
    if not header or not header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header)  # constant time: no timing hints for attackers


def process_delivery(delivery_id: str) -> None:
    """The slow part (API calls, model calls). In a real app this is a job on your queue."""
    with Session(engine) as session:
        row = session.get(Delivery, delivery_id)
        if row is None or row.status == "done":  # a job can run twice; finished work is skipped
            return
        payload = json.loads(row.payload)
        print(f"triaging issue #{payload['issue']['number']}: {payload['issue']['title']}")
        row.status = "done"
        session.add(row)
        session.commit()


@app.post("/webhooks/github", status_code=202)
async def github_webhook(
    request: Request,
    background: BackgroundTasks,
    x_hub_signature_256: Annotated[str | None, Header()] = None,  # FastAPI maps _ to -
    x_github_event: Annotated[str, Header()] = "",
    x_github_delivery: Annotated[str, Header()] = "",
):
    body = await request.body()  # the raw bytes: re-encoded JSON would not match
    if not signature_is_valid(body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="bad signature")
    if x_github_event == "ping":  # GitHub sends this once when you add the hook
        return {"status": "pong"}
    payload = json.loads(body)
    if x_github_event != "issues" or payload.get("action") != "opened":
        return {"status": "ignored"}  # answer 2xx so GitHub doesn't mark it failed

    with Session(engine) as session:
        session.add(Delivery(id=x_github_delivery, event=x_github_event, payload=body.decode()))
        try:
            session.commit()
        except IntegrityError:  # seen this delivery ID before: redelivery or replay
            return {"status": "duplicate"}

    background.add_task(process_delivery, x_github_delivery)  # or submit_job(...) from Job Queues
    return {"status": "accepted"}
```

You can prove all of that without GitHub, by signing requests yourself in a test. `conftest.py` runs before any test file is imported, so it sets the secret and a fresh database first:

```python
# conftest.py: pytest runs this before importing any test file
import os
import tempfile

os.environ["GITHUB_WEBHOOK_SECRET"] = "test-secret"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"  # a fresh database per run
```

```python
# test_webhook.py: prove the endpoint rejects forgeries and ignores repeats.
import hashlib
import hmac
import json

from fastapi.testclient import TestClient

import webhook

client = TestClient(webhook.app)
BODY = json.dumps({"action": "opened", "issue": {"number": 7, "title": "Login fails"}}).encode()


def post(body: bytes, delivery: str, secret: str | None = "test-secret"):
    headers = {"X-GitHub-Event": "issues", "X-GitHub-Delivery": delivery}
    if secret is not None:
        digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        headers["X-Hub-Signature-256"] = "sha256=" + digest
    return client.post("/webhooks/github", content=body, headers=headers)


def test_unsigned_request_is_rejected():
    assert post(BODY, "d-1", secret=None).status_code == 401


def test_wrong_secret_is_rejected():
    assert post(BODY, "d-2", secret="guess").status_code == 401


def test_same_delivery_twice_is_processed_once():
    assert post(BODY, "d-3").json() == {"status": "accepted"}
    assert post(BODY, "d-3").json() == {"status": "duplicate"}
```

Run `uv run pytest`. Two more realities shape the worker. **Retries differ by provider.** Stripe retries a failed delivery for up to three days; GitHub doesn't retry at all, so if your service was down, you list failed deliveries through its API and ask for redelivery. **Order isn't guaranteed.** An `edited` event can arrive before its `opened`. Treat a webhook as a nudge ("issue 7 changed"), and fetch the current state from the API before you act on it.

### SaaS API realities

Business APIs share a few habits, and each will bite you in a demo if you ignore it.

- **Pagination.** A list endpoint returns one page, often 30 or 100 items. GitHub puts the next page's URL in a `link` header with `rel="next"`; others hand you a cursor in the body. Code that reads only the first page works perfectly until the client has 31 tickets.
- **Rate limits.** You learned to respect `429` and `Retry-After` in [Timeouts, Retries and Rate Limits](#/lessons/core/timeouts-retries-and-rate-limits). SaaS APIs add quirks. GitHub gives an installation at least 5,000 requests an hour, plus **secondary limits** such as about 80 content-creating requests a minute, and it may signal them with a `403` rather than a `429`. Honor the headers, and remember the limit is shared with every other tool the client runs.
- **Versions.** Many APIs pin behavior to a version you send, such as GitHub's `X-GitHub-Api-Version` header or HubSpot's dated paths. Pin one, the same way you pinned secret versions in [One Real Cloud](#/lessons/production/one-real-cloud), and upgrade on purpose.
- **Sandboxes and test tenants.** Never develop against a client's production data. Salesforce has sandboxes, HubSpot has developer test accounts, Zendesk has trial and sponsored instances, and on GitHub you can create a free organization. Ask for a sandbox in your first week, seed it with realistic data, and run your evals there.

### Enterprise identity in one page

At a large company, nobody creates a password in your app. They use **single sign-on (SSO)**: one login at the company's **identity provider (IdP)**, which vouches for them to every app. Okta and Microsoft Entra ID (formerly Azure AD) are the IdPs you'll see most. Two protocols carry that vouching:

- **SAML** is the older one. After login, the IdP sends the browser back to your app with a signed XML document, an **assertion**, saying who the user is and which groups they're in. It's everywhere in enterprise software.
- **OIDC** (OpenID Connect) is a thin identity layer on top of the OAuth flow you just built. The token response also contains an **ID token**, a signed JWT with claims like `sub`, `email` and often `groups`. New apps usually prefer it.

Either way you get an identity and a list of groups. **SCIM** handles the rest of the lifecycle: the IdP calls your SCIM API to create, update and, most importantly, deactivate users, so someone who leaves the company loses access to your app the same day. **RBAC** (role-based access control) connects the pieces. Permissions belong to roles such as `viewer`, `approver` and `admin`, and IdP groups map to roles ("Support Leads" → `approver`). An access review is then just a list of who's in which group.

For an agent, the rule that matters most is **acting on behalf of a user**. When an agent serves a person, it should never be able to do more than that person could. If a sales rep can't see the CFO's deals in Salesforce, the rep's assistant can't either. The wrong design gives the agent one powerful service account and filters results in the prompt. That's a **confused deputy**: a program with more access than the person directing it, waiting to be talked into using it. The right design calls the API with the user's own delegated token, as `access_token_for` above does. GitHub builds this in: a GitHub App's user token only has permissions that *both* the app and the user have. Microsoft calls the server-side version the [on-behalf-of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow). Then the client's existing access rules protect their data, and your audit log can name the person behind every action.

### Text-to-SQL with guardrails

A common enterprise request is "let people ask questions of our database in plain English." The model writes SQL from a question, your code runs it and the model explains the result. It's a useful feature and an obvious hole, so it gets the same layers as any risky tool in [Secure Design Patterns](#/lessons/agentic/secure-design-patterns).

1. **A read-only role.** Connect with a Postgres role that can only `SELECT` from the tables the feature needs, never your app's main user. This holds even if everything else fails.

   ```sql
   CREATE ROLE analyst_ro LOGIN PASSWORD 'from-your-secret-store';
   GRANT USAGE ON SCHEMA public TO analyst_ro;
   GRANT SELECT ON orders, customers, products TO analyst_ro;
   ALTER ROLE analyst_ro SET default_transaction_read_only = on;
   ALTER ROLE analyst_ro SET statement_timeout = '5s';  -- no query runs longer than this
   ```

1. **The schema in context.** Put the `CREATE TABLE` statements for just those tables, a one-line description of each column and a few example questions with their correct SQL into the prompt. Most wrong answers come from guessing what a column means, not from bad SQL.
1. **Validate before running.** Parse the query and refuse anything that isn't a single `SELECT` on allowed tables.
1. **Cap the rows.** A result set the size of a table is slow and gets pasted into the model's context.

```python
# sql_guard.py: check model-written SQL before it runs.   setup: uv add sqlglot
import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"orders", "customers", "products"}  # what this role may read, nothing else
MAX_ROWS = 200


class UnsafeQuery(ValueError):
    pass


def check_sql(sql: str) -> str:
    """Return a safe version of one read-only query, or raise UnsafeQuery."""
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as e:
        raise UnsafeQuery(f"could not parse: {e}") from e
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise UnsafeQuery("only a single SELECT is allowed")
    query = statements[0]

    for node in query.walk():  # catches writes hidden inside a CTE or subquery
        if isinstance(node, (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Command)):
            raise UnsafeQuery(f"{type(node).__name__} is not allowed")

    ctes = {cte.alias_or_name for cte in query.find_all(exp.CTE)}
    tables = {t.name for t in query.find_all(exp.Table)} - ctes
    if not tables <= ALLOWED_TABLES:
        raise UnsafeQuery(f"tables not allowed: {sorted(tables - ALLOWED_TABLES)}")

    limit = query.args.get("limit")
    value = limit.expression if limit else None
    if not (isinstance(value, exp.Literal) and value.is_int and int(value.name) <= MAX_ROWS):
        query = query.limit(MAX_ROWS)  # add the cap, or replace a bigger or odd one
    return query.sql(dialect="postgres")


if __name__ == "__main__":
    print(check_sql("SELECT name, SUM(total) AS spent FROM orders JOIN customers USING (id)"))
    for bad in [
        "DROP TABLE orders",
        "SELECT * FROM users",
        "SELECT 1; DELETE FROM orders",
        "WITH gone AS (DELETE FROM orders RETURNING *) SELECT * FROM gone",
    ]:
        try:
            check_sql(bad)
        except UnsafeQuery as e:
            print(f"refused: {e}")
```

The validator is a second wall, not the main one. It can't stop `SELECT pg_sleep(100)`; the role's `statement_timeout` does. And it can't stop a correct-looking query that answers the wrong question. That's an eval problem: build a set of questions with known answers and compare result rows, not SQL text. When different users may see different rows, enforce it in the database with Postgres [row-level security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), never in the prompt.

### When plain integration beats an agent

[Workflows vs Agents](#/lessons/agentic/workflows-vs-agents) taught you to climb from plain code to a loop only when measurements demand it. Client work makes that advice sharper, because every agent step is a step the client's auditors, admins and on-call engineers have to trust.

Prefer a deterministic pipeline when:

- **The rules already exist.** "Tickets from enterprise customers go to Tier 2" is a lookup, not a judgment. A CRM field and an `if` beat a model every time.
- **The output feeds money or records.** Syncing invoices to NetSuite or updating a Workday field must be exact and repeatable. Use the model only to extract the fields, validated against a schema, and plain code to write them.
- **Someone must explain every decision.** "The rule says so" passes an audit. "The model decided" needs an eval report and an audit trail behind it.
- **Volume is high and the inputs are uniform.** Ten thousand near-identical events a day is a job for code, not a loop.

Use a model where language is genuinely ambiguous: reading what a customer meant, drafting a reply, spotting that two differently worded tickets describe the same bug. Use an agent loop only when the steps truly can't be known in advance. Most good client deployments end up as a deterministic workflow with one or two model calls inside, a human approval before anything leaves the building, and an audit log. That's the shape you'll build in the project.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read GitHub's [Generating a user access token for a GitHub App](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app) and [Generating an installation access token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app).
   - They are the two identities your project's app will use. Note how long each token lasts and how to narrow an installation token's permissions.
1. Read [Validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) and [Best practices for using webhooks](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks), then the "Event delivery behaviors" and "Preventing replay attacks" parts of [Stripe's webhook guide](https://docs.stripe.com/webhooks).
   - Use GitHub's test values (secret, payload and expected signature) to check your `signature_is_valid`. Compare how GitHub and Stripe handle replays and retries.
1. Read [OAuth 2.0 Simplified](https://www.oauth.com/), in particular the chapters on the authorization code flow and PKCE, and skim the [OWASP OAuth 2.0 cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/OAuth2_Cheat_Sheet.html).
   - Find two attacks that `state` and PKCE prevent.
1. Read Okta's concept pages on [SAML](https://developer.okta.com/docs/concepts/saml/) and [SCIM](https://developer.okta.com/docs/concepts/scim/), and OpenID's [How OpenID Connect works](https://openid.net/developers/how-connect-works/).
   - Be ready to explain the difference between SAML and OIDC, and what SCIM adds, in two sentences each. Interviewers for forward-deployed roles ask.
1. Practice: build the webhook receiver for real.
   - Create a throwaway repository, start a channel at [smee.io](https://smee.io/) and run `npx smee-client --url <your channel URL> --target http://localhost:8000/webhooks/github` (Node 20 or newer) to relay deliveries to your laptop.
   - Add a repository webhook (Settings → Webhooks) pointed at the channel URL, with a random secret and only the **Issues** event, then run `webhook.py` with that secret. Open an issue and watch it get triaged. Click **Redeliver** on the delivery in GitHub's settings and confirm your app answers `duplicate`.
   - Make `test_webhook.py` pass, then add tests for a tampered body and a request with no `X-GitHub-Delivery` header (decide what it should return).
1. Practice: write `test_sql_guard.py` for `check_sql`, with at least eight queries that must be refused and three that must pass. Include a write hidden in a CTE, a schema-qualified table such as `pg_catalog.pg_user`, and a `LIMIT 100000`.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [Which four things don't you own when you build inside a client's systems?](#building-inside-client-systems)
- [What do the state parameter and PKCE each protect against in the authorization-code flow?](#oauth-as-a-third-party-app)
- [How is a GitHub App's installation token different from a user access token?](#oauth-as-a-third-party-app)
- [Why must a webhook signature be computed over the raw body, and why use a constant-time comparison?](#webhooks-you-can-trust)
- [How does storing the delivery ID give you both replay protection and idempotency?](#webhooks-you-can-trust)
- [What is the difference between SAML, OIDC and SCIM, and why should an agent use the user's own token?](#enterprise-identity-in-one-page)
- [Which layers keep Text-to-SQL safe, and which one still holds if the others fail?](#text-to-sql-with-guardrails)
- [When does a deterministic integration beat an agent?](#when-plain-integration-beats-an-agent)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [RFC 9700, Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700) is the standard's own list of what to do and avoid, including why PKCE is now recommended for every client.
- [Standard Webhooks](https://www.standardwebhooks.com/) is an open specification for signing and verifying webhooks that several providers have adopted, and a good model if you ever send webhooks yourself.
- GitHub's [Handling failed webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries) shows how to find and redeliver deliveries you missed, which the project asks you to script.
- The [sqlglot documentation](https://sqlglot.com/sqlglot.html) covers parsing, walking and rewriting SQL across many dialects.
- Microsoft's [OpenID Connect on the Microsoft identity platform](https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols-oidc) shows OIDC as an Entra customer configures it.
