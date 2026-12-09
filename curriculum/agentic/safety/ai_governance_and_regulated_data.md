### Introduction

Banks, insurers, health companies and government contractors hire a lot of AI engineers, and their postings use words the rest of this curriculum hasn't: "responsible AI," "model governance," "HIPAA," "GDPR," "auditability," "NIST AI RMF." In an audit of 80 AI engineer postings in November 2026, 11 of the 37 enterprise postings asked for some form of governance. These employers can't ship an agent just because it works. They have to show a regulator, an auditor or a customer's security team where personal data goes, who approved each action, and what the system is allowed to do.

This lesson covers the engineering side of that work. It isn't legal advice: lawyers and compliance teams decide what a law requires of your company. Your job is to build systems that make their answers true and provable. You'll finish by adding PII redaction and a tamper-evident audit log to the approval-gated agent from Approvals and Permissions.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- What the EU AI Act, NIST AI RMF and ISO/IEC 42001 ask of teams building with AI.
- What HIPAA, GDPR and SOC 2 mean for a feature that calls a model.
- Redacting personal and health data before it reaches a model or a log.
- Retention and deletion across traces, vector stores and backups.
- Provider data terms: training, zero data retention, BAAs and data residency.
- Audit trails for agent actions, and making them tamper-evident.
- Model cards, system cards and an AI use register.

### Why regulated settings are different

Three ideas run through everything below.

- **Data has rules attached.** Health records, card numbers and data about people in the European Union all come with legal limits on where they may go. Every place the data reaches, including your model provider, tracing vendor, vector store and backups, has to be allowed.
- **You must be able to prove it.** "We don't log customer messages" isn't enough. An auditor asks for the setting, the code and the test that shows it, the mitigation-plus-evidence habit you'll practice in Security Review.
- **Someone is accountable.** Regulated companies name an owner for each AI system, review new uses before launch and keep records of what they decided. Engineers fill in those records.

### The EU AI Act

The **EU AI Act** applies to anyone who offers an AI system in the EU or whose system's output is used there, so US companies with European customers are in scope. It sorts uses into risk tiers:

- **Unacceptable: banned.** For example social scoring, untargeted scraping of faces, and emotion recognition at work or in schools.
- **High risk: allowed with heavy obligations.** Annex III lists uses such as screening job applicants, credit scoring, pricing life and health insurance, and access to education or public services. Annex I covers AI inside already-regulated products, such as medical devices.
- **Transparency.** Under Article 50, people must be told they're talking to an AI unless it's obvious, generated content must be machine-marked where feasible, and deepfakes must be disclosed.
- **Minimal.** Everything else, such as spam filters.

A high-risk system needs risk management, data governance, technical documentation, automatic event logging, human oversight, and evidence of accuracy, robustness and security. That reads like this curriculum's table of contents: evals, traces, approvals, security review. Banks and insurers care because credit scoring and insurance pricing are on the list.

**General-purpose AI (GPAI) models**, the foundation models you call, have obligations that fall mainly on the labs that train them: documentation, a copyright policy, a training-data summary, and safety evaluations for the largest models. Building on a model through an API usually makes you a provider or deployer of an AI system, not a GPAI provider.

The dates moved in 2026. As of November 2026, the [EU AI Act Service Desk timeline](https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act) reads:

| Date | What applies |
| --- | --- |
| 2 February 2025 | Prohibited practices and AI literacy |
| 2 August 2025 | Obligations for GPAI model providers |
| 2 August 2026 | Article 50 transparency duties; enforcement begins |
| 2 December 2026 | A new ban on AI-generated non-consensual intimate images and child sexual abuse material; content marking deadline for systems already on the market |
| 2 December 2027 | High-risk obligations for Annex III uses |
| 2 August 2028 | High-risk obligations for AI in regulated products (Annex I) |

The December dates come from the **Digital Omnibus on AI**, Regulation (EU) 2026/1744, in force since 27 July 2026, which delayed the high-risk obligations. Transparency was not delayed: a chatbot serving EU users must already say it's an AI. Check the Service Desk before you quote a date at work.

### NIST AI RMF and ISO 42001

The **NIST AI Risk Management Framework** is a voluntary US framework. It isn't a law, but US agencies and contractors such as Booz Allen Hamilton use it as their common language. It has four functions:

- **Govern:** policies, roles and accountability.
- **Map:** what the system is for, who it could harm, and what it depends on.
- **Measure:** evals, bias tests, red-teaming and monitoring.
- **Manage:** fixing, limiting, accepting with sign-off, or retiring the system.

NIST's **Generative AI Profile** (NIST AI 600-1) applies the framework to models like yours. It lists twelve generative AI risks, including confabulation (NIST's word for hallucination), data privacy, information security and risks from third-party models. Mapping your eval suite to Measure and your approval gate to Manage makes a strong interview answer.

**ISO/IEC 42001** is an international standard for an **AI management system**: the policies, risk assessments and reviews an organization runs around its AI. Companies get certified by an outside auditor, as they do for the security standard ISO/IEC 27001. If your employer is certified, your system's documents and logs feed its audits.

### HIPAA, GDPR and SOC 2

**HIPAA**, the US health privacy law, covers **protected health information (PHI)**: identifiable health information held by health providers, health plans and their vendors. Three rules matter for an LLM feature. Every vendor that receives PHI needs a **business associate agreement (BAA)**, a contract promising to protect it. That includes the model provider, the tracing service, the error tracker and the vector database host; one vendor without a BAA in the data path is a compliance failure. The **minimum necessary** rule says to send only the PHI the task needs. And the Security Rule expects **audit controls**: records of who accessed what.

The **GDPR** governs personal data about people in the EU:

- Each use of personal data needs a **lawful basis**, such as performing a contract or a documented legitimate interest.
- **Data minimization:** collect and send only what the purpose needs.
- People have **rights to access and erasure**. "Delete my data" reaches your vector store and traces too.
- **Transfers** outside the EU need a legal mechanism, such as the EU-US Data Privacy Framework, which is why data residency matters.

**SOC 2** is an audit report in which an independent auditor checks a company's controls for security, availability, confidentiality, processing integrity and privacy, usually over six to twelve months. Enterprise customers ask for it before buying. For you it means everyday rules: every change goes through a reviewed pull request and CI, access is reviewed on a schedule, logs are kept, and vendors have their own SOC 2 reports. Public companies add **SOX** IT controls for systems that touch financial reporting.

### Redact before the model and the log

In Guardrails in Production, `guards.py` redacted PII from the agent's *output*. Regulated settings push redaction earlier, to the two places text leaves your code: the request to the model provider, and the line written to a log or trace.

Plain redaction, replacing `ada@example.com` with `[EMAIL]`, breaks agents, because the agent needs the value to send the email. The answer is **pseudonymization**: replace each value with a stable placeholder such as `[EMAIL_1]` and keep the mapping in your own code. The model calls `send_email(to="[EMAIL_1]")`, your tool layer swaps the real address in just before the tool runs, and swaps it out again before the result returns. The provider and the log only see placeholders.

Regular expressions catch fixed shapes: emails, phone numbers, Social Security numbers, record numbers in your hospital's format. They miss names, addresses and free-text diagnoses. For those, use [Microsoft Presidio](https://microsoft.github.io/presidio/) and measure its misses like any classifier. When redaction can't be made reliable enough, keep the data away from the model entirely, or use a provider setup covered by a BAA.

### Retention and deletion

Every store needs a written answer to "how long do we keep this, and how do we delete one person's data?"

- **Traces and logs.** Logging and Tracing, in the Production path, teaches metadata-only logs and short-lived, redacted traces. Enforce the retention limit in the backend's settings.
- **Vector stores.** Embeddings of personal data are personal data. Store a `user_id` or `document_id` with every chunk, and delete chunks in the same transaction as their source. A "hidden" flag doesn't satisfy an erasure request.
- **Memory and eval sets.** The `forget` function from Short- and Long-Term Memory must delete the embedding too, and traces turned into test cases are copies, so redact them before saving.
- **Backups.** Deleted data survives until backups expire, so say how long that is.
- **Audit logs.** These are kept for years, often six or seven in health and finance. Because they can't be edited, keep personal data out of them: log placeholders and internal IDs, so an erasure request never means rewriting the trail.

One technique worth knowing is **crypto-shredding**: encrypt each user's data with its own key, and delete the key to make every copy unreadable, backups included.

### Provider data terms

Before regulated data goes to a model, check your provider's terms on four points. Each is a **provider-specific offering**, with names and limits that vary by provider and contract.

- **Training.** The major business APIs say they don't train on API data by default. Consumer chat apps differ, so company data never goes into a personal chatbot account.
- **Retention.** Providers may keep requests for a while, for example for abuse monitoring. **Zero data retention (ZDR)** means the provider doesn't store prompts and responses after answering. Anthropic and OpenAI both grant it only by agreement, and both exclude some features; Anthropic's largest models, for example, require 30-day retention.
- **BAAs.** PHI needs a signed BAA and an eligible setup. Anthropic calls its version a HIPAA-ready API; the cloud platforms cover their model services under their own BAAs. Check which features are covered, since web search often isn't.
- **Data residency.** Cloud platforms offer regional endpoints, OpenAI offers regional domains such as `eu.api.openai.com` to approved projects, and Claude's API has an `inference_geo` parameter (a Claude feature) that keeps inference in the US. Managed Model Platforms, in the Production path, covers calling models through the clouds.

Record which of these your system relies on in the AI use register below.

### Audit trails for agent actions

Approvals and Permissions gave you `audit.jsonl`. A regulated audit trail answers five questions for every consequential action:

1. **Who asked?** The authenticated user or system that started the run.
1. **What did the agent do?** The run ID, the tool and the arguments, with placeholders for personal data.
1. **With what permissions?** The policy rule that matched and the credential the tool ran as.
1. **Who approved?** The approver's identity and the time, or "policy."
1. **What happened?** The result or the error.

Append-only is a habit, not a guarantee: anyone who can write the file can change a "deny" to an "allow." A **tamper-evident** log makes that detectable. The simplest version is a **hash chain**, where each line stores a hash of its contents plus the previous line's hash. Edit a line and its hash no longer matches; recompute it and the next line's link breaks. Git chains commits the same way.

Someone who can rewrite the whole file can still rebuild the whole chain. So in production you also copy the latest hash somewhere the writer can't reach, or write the log to write-once storage such as S3 Object Lock, Azure immutable blob storage or a Google Cloud bucket lock.

### A governed agent you can test

Put these files next to `policy.py` and `agent.py` from Approvals and Permissions. First, `governance.py`, a placeholder vault and a hash-chained log, using only the standard library:

```python
# governance.py: placeholder redaction and a tamper-evident audit log
import hashlib
import json
import re
import time
from pathlib import Path

PII = {  # fixed-shape identifiers only; names and addresses need a tool like Presidio
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "PHONE": re.compile(r"(?<!\d)(?:\+1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}(?!\d)"),
    "SSN": re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)"),
}

class Vault:
    """Swaps PII for placeholders like [EMAIL_1], and back again inside your own code."""

    def __init__(self):
        self.real: dict[str, str] = {}  # placeholder -> real value, kept in memory only

    def _token(self, label: str, value: str) -> str:
        for token, real in self.real.items():
            if real == value:
                return token  # the same value always gets the same placeholder
        token = f"[{label}_{sum(t.startswith(f'[{label}_') for t in self.real) + 1}]"
        self.real[token] = value
        return token

    def hide(self, text: str) -> str:
        for label, pattern in PII.items():
            text = pattern.sub(lambda m, label=label: self._token(label, m.group()), text)
        return text

    def reveal(self, value):
        """Put real values back into a string, or into every string in a dict."""
        if isinstance(value, dict):
            return {key: self.reveal(v) for key, v in value.items()}
        if isinstance(value, str):
            for token, real in self.real.items():
                value = value.replace(token, real)
        return value

def _digest(record: dict) -> str:
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()

class AuditLog:
    """Append-only JSONL. Each line stores the hash of the line before it."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _lines(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def append(self, **event) -> None:
        lines = self._lines()
        record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **event,
                  "prev": lines[-1]["hash"] if lines else "start"}
        record["hash"] = _digest(record)  # covers every field, including prev
        with self.path.open("a") as f:
            f.write(json.dumps(record) + "\n")

    def first_broken_line(self) -> int | None:
        """Return the 1-based number of the first edited or missing line, or None if intact."""
        prev = "start"
        for number, record in enumerate(self._lines(), start=1):
            stored = record.pop("hash")
            if record["prev"] != prev or _digest(record) != stored:
                return number
            prev = stored
        return None
```

`sort_keys=True` makes the same record always produce the same hash. Rereading the file on every append is fine here; a real service would keep the last hash in memory.

Next, `governed_agent.py`. It reuses the earlier tools, policy and approver, hides the goal and every tool result before the model sees them, reveals real values only inside `governed_tool`, and logs every event with the user and the agent's identity.

```python
# governed_agent.py: the approval-gated agent, with redaction and a tamper-evident log
import anthropic

import agent
import policy
from governance import AuditLog, Vault

LOG = AuditLog("audit_chain.jsonl")
AGENT_IDENTITY = "svc-support-agent"  # the scoped credential its tools run with

def governed_tool(run_id: str, user: str, call, approver, vault: Vault) -> str:
    real_args = vault.reveal(call.input)  # real values exist only inside this function
    decision, reason = policy.check(call.name, real_args)
    decided_by = "policy"
    if decision == "ask":
        decided_by = approver.__name__  # in a web app: the approver's signed-in user ID
        decision = "allow" if approver(call.name, real_args) else "deny"
        reason = f"{decision} by approver"
    LOG.append(event="decision", run_id=run_id, user=user, call_id=call.id, tool=call.name,
               args=call.input, decision=decision, reason=reason, decided_by=decided_by,
               acting_as=AGENT_IDENTITY)  # call.input holds placeholders, not PII
    if decision == "deny":
        return f"Not permitted ({reason}). Don't retry this call. Tell the user it wasn't done."
    result = vault.hide(agent.FUNCS[call.name](**real_args))  # hide PII before the model sees it
    LOG.append(event="executed", run_id=run_id, call_id=call.id, result=result)
    return result

def run_governed(goal: str, user: str, approver=agent.terminal_approver,
                 client=None, run_id: str = "run-1") -> str:
    client = client or anthropic.Anthropic()
    vault = Vault()  # one per run, so placeholders never leak between users
    LOG.append(event="request", run_id=run_id, user=user, goal=vault.hide(goal),
               model=agent.MODEL)
    messages = [{"role": "user", "content": vault.hide(goal)}]
    for _ in range(10):
        response = client.messages.create(model=agent.MODEL, max_tokens=16000,
                                          tools=agent.TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            LOG.append(event="finished", run_id=run_id, answer=answer)
            return vault.reveal(answer)  # the signed-in user may see the real values
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": b.id,
             "content": governed_tool(run_id, user, b, approver, vault)}
            for b in response.content if b.type == "tool_use"]})
    return "Stopped at the step limit."

if __name__ == "__main__":
    print(run_governed("Order A100 arrived broken. Refund it in full and email the customer. "
                       "If anything's unclear, call me on 555-867-5309.", user="staff:maria"))
    print("First broken line:", LOG.first_broken_line())
```

Run it with `uv run governed_agent.py` and `ANTHROPIC_API_KEY` set, approve the prompts, then open `audit_chain.jsonl`. The phone number appears as `[PHONE_1]` and the address as `[EMAIL_1]`, yet the refund and email go to the right place. The human approver does see the real address, because judging the action needs it.

The tests prove both properties without a model or a key. Save this as `test_governance.py` and run `uv run pytest`:

```python
# test_governance.py: PII stays out of the model and the log; edits to the log are caught
import json
from types import SimpleNamespace as Block

import agent
import governed_agent
from governance import AuditLog

class FakeClient:
    """Looks up the order, emails the placeholder address, then stops. Records what it saw."""

    def __init__(self):
        lookup = Block(type="tool_use", id="toolu_1", name="lookup_order",
                       input={"order_id": "A100"})
        send = Block(type="tool_use", id="toolu_2", name="send_email",
                     input={"to": "[EMAIL_1]", "body": "Sorry about the damage."})
        self.replies = [Block(stop_reason="tool_use", content=[lookup]),
                        Block(stop_reason="tool_use", content=[send]),
                        Block(stop_reason="end_turn", content=[Block(type="text", text="Done.")])]
        self.seen: list[str] = []
        self.messages = self

    def create(self, **kwargs):
        self.seen.append(repr(kwargs["messages"]))  # everything that would leave for the provider
        return self.replies.pop(0)

def test_pii_stays_out_of_the_model_and_the_log(tmp_path, monkeypatch):
    monkeypatch.setattr(governed_agent, "LOG", AuditLog(tmp_path / "audit.jsonl"))
    monkeypatch.setattr(agent, "OUTBOX", [])
    approved = []

    def say_yes(tool, args):
        approved.append(args["to"])
        return True

    fake = FakeClient()
    governed_agent.run_governed("Email the customer. My number is 555-867-5309.",
                                user="staff:maria", approver=say_yes, client=fake)
    log_text = (tmp_path / "audit.jsonl").read_text()
    for secret in ["ada@example.com", "555-867-5309"]:
        assert secret not in "".join(fake.seen)  # the provider never received it
        assert secret not in log_text  # and neither did the audit log
    assert approved == ["ada@example.com"]  # the human saw the real address
    assert agent.OUTBOX[0]["to"] == "ada@example.com"  # and the real email went out
    events = [json.loads(line)["event"] for line in log_text.splitlines()]
    assert events == ["request", "decision", "executed", "decision", "executed", "finished"]

def test_editing_the_log_is_detected(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    for decision in ["allow", "deny", "allow"]:
        log.append(event="decision", tool="issue_refund", decision=decision)
    assert log.first_broken_line() is None

    lines = log.path.read_text().splitlines()
    lines[1] = lines[1].replace('"deny"', '"allow"')  # someone rewrites history
    log.path.write_text("\n".join(lines) + "\n")
    assert log.first_broken_line() == 2
```

The first test is the evidence an auditor wants: the email address and phone number never reached the provider or the log, and the business action still happened. The second catches a quiet edit at the exact line. Run both in CI so the claims stay true as the code changes.

### Model cards and an AI use register

A **model card** describes one model: what it's for, what it was trained on, how it was evaluated, where it does badly, and what it shouldn't be used for. A **system card** does the same for a released model with its safeguards; Anthropic and OpenAI publish one per major model. Read the relevant system card when choosing a model for a regulated use.

Inside a company, the matching document is an **AI use register**: one short entry per AI system.

- **Purpose and owner:** what it does, for whom, and who is accountable.
- **Data:** which personal or regulated data it touches, the lawful basis, and where the data goes (provider, region, retention, BAA or ZDR).
- **Risk tier:** the EU AI Act tier and any internal rating.
- **Human oversight:** which actions need approval, and who approves.
- **Evidence:** links to eval results, the threat model, the security review and the audit log.
- **Known limits and next review date.**

A **data protection impact assessment (DPIA)** is the GDPR's version for high-risk processing: the processing, why it's necessary, the risks to people and the measures that reduce them. Your threat model from Secure Design Patterns and your eval results supply most of it.

### On other providers

Everything here except the model call is provider-neutral: the vault, the hash chain, retention and the register wrap any model. With OpenAI's Chat Completions API, or an open model through Ollama's OpenAI-compatible endpoint, tool arguments arrive as a JSON string in `function.arguments`, so parse them as shown in Approvals and Permissions before calling `vault.reveal`. Data terms differ: OpenAI's [data controls guide](https://developers.openai.com/api/docs/guides/your-data) describes its ZDR and Modified Abuse Monitoring options, its BAA and its data residency. Azure OpenAI, Amazon Bedrock and Vertex AI keep requests in your own cloud account and region, which is why many banks and hospitals buy models through them. A local open model through [Ollama](https://docs.ollama.com/api/openai-compatibility) gives the simplest residency answer, since nothing leaves your machine, but the security and logging a provider's SOC 2 report would cover become yours to prove.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read the [EU AI Act Service Desk timeline](https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act) and the [high-level summary of the AI Act](https://artificialintelligenceact.eu/high-level-summary/).
   - In the summary, read the sections on prohibited systems, high-risk systems and general-purpose AI. Then decide which tier your capstone idea would fall into, and why.
1. Skim NIST's [Generative AI Profile (NIST AI 600-1)](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf).
   - Read section 2, the list of twelve risks. For three of them, write down which lesson in this curriculum gave you a way to measure or manage it.
1. Read Anthropic's [API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) page and OpenAI's [data controls guide](https://developers.openai.com/api/docs/guides/your-data).
   - For each, note in a few lines: whether API data is used for training, the default retention, how ZDR is obtained and what it excludes, and how a BAA is signed. Notice how much is "by agreement" rather than a setting you can flip.
1. Practice: add `governance.py`, `governed_agent.py` and `test_governance.py` to your agent from Approvals and Permissions, and get the tests passing.
   - Add one more identifier to `PII`, such as a medical record number in a format you invent (`MRN-` followed by eight digits), with a test proving it never reaches the fake client or the log.
   - Write a small `verify_log.py` that prints the first broken line of a log file and exits with status 1 if there is one, as you learned in Command-Line Apps.
   - Optional: write the newest hash to a second file after each append, and make `first_broken_line` also fail if the chain's last hash doesn't match it, so rebuilding the whole file is caught too.
1. Write an AI use register entry for one of your own projects, using the fields in Model cards and an AI use register. Keep it in the repository as `AI_USE.md`, and link it from your README.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What are the EU AI Act's risk tiers, and which obligations were delayed by the Digital Omnibus and which were not?](#the-eu-ai-act)
- [What do the four functions of the NIST AI RMF ask of a team, and where would your eval suite fit?](#nist-ai-rmf-and-iso-42001)
- [Why does every vendor in a PHI data path, including your tracing service, need a BAA?](#hipaa-gdpr-and-soc-2)
- [Why does pseudonymization with placeholders work better for agents than plain redaction?](#redact-before-the-model-and-the-log)
- [How do you honor an erasure request in a vector store, and why should an audit log hold no personal data?](#retention-and-deletion)
- [Why should you label zero data retention as provider-specific, and what else should you check in a provider's terms?](#provider-data-terms)
- [How does a hash chain make an audit log tamper-evident, and what can it still not detect on its own?](#audit-trails-for-agent-actions)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Model Cards for Model Reporting](https://arxiv.org/abs/1810.03993) is the original paper that proposed model cards, with two worked examples.
- [Hugging Face's model card guide](https://huggingface.co/docs/hub/model-cards) shows what a model card looks like in practice, with a template.
- [Anthropic's system cards](https://www.anthropic.com/system-cards) are real examples of documenting a model's evaluations, limits and safeguards.
- The [NIST AI RMF Playbook](https://airc.nist.gov/airmf-resources/playbook/) gives suggested actions for each Govern, Map, Measure and Manage subcategory.
- [GDPR Article 17](https://gdpr-info.eu/art-17-gdpr/) and [Article 35](https://gdpr-info.eu/art-35-gdpr/) are the legal text of the right to erasure and of DPIAs, short enough to read in full.
- The HHS guide to [de-identifying PHI](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html) explains the Safe Harbor list of eighteen identifiers and the expert determination method.
- [Claude's data residency docs](https://platform.claude.com/docs/en/manage-claude/data-residency) show `inference_geo` and workspace-level geography controls, a Claude feature.
- [Amazon S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) is one example of write-once storage for audit logs.
