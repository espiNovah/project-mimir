### Introduction

So far you've called models the way a startup does: you sign up with the provider, get an API key, and send requests straight to the provider's servers. Many companies don't work that way. A bank that already runs on Microsoft Azure calls OpenAI's models through **Azure OpenAI**. A government contractor on AWS calls Claude, Llama and Amazon's own models through **Amazon Bedrock**. A company on Google Cloud calls Gemini and Claude through **Vertex AI**. The model is the same, but the request goes through the company's cloud account, and the cloud's rules apply to it.

Job postings show this clearly. Enterprise postings name Bedrock, Azure OpenAI, Azure AI Search and the other cloud AI services as often as they name the model providers themselves. Banks and insurers lean toward Azure, and government contractors and consultancies lean toward AWS. In this lesson you'll learn why companies buy models this way and what it costs them. You'll see how each of the three platforms works, and how their managed RAG services map onto what you built by hand in Core. Then you'll call a model through Vertex AI, using the Google Cloud project you already have, and run the same small eval through the direct API and through the cloud behind one interface.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Why companies call models through their cloud: billing, IAM, data residency, compliance and choice.
- What you give up: lagging features, regional gaps, quotas and provisioned throughput.
- Amazon Bedrock: model access, IAM, the Converse API, and Claude through the Anthropic SDK.
- Azure OpenAI and Microsoft Foundry: resources, deployments, API versions and Entra ID.
- Vertex AI: Gemini and Claude, authenticated by a service account.
- Managed RAG services, mapped onto chunking, embeddings, hybrid search, reranking and citations.
- Keeping one interface over several routes, and keeping the bill at zero.

### Why companies call models through their cloud

A **managed model platform** is a cloud service that hosts models from several companies behind the cloud's own API, accounts and billing. All three hyperscalers offer one. The reasons companies use them are mostly not technical:

- **One bill and existing contracts.** Large companies sign multi-year spending commitments with a cloud provider, often worth millions of dollars. Model calls through that cloud count toward the commitment. Signing a new contract with a model provider means months of procurement and legal review. Using the cloud they already pay for often means none.
- **IAM instead of API keys.** You learned in One Real Cloud that every program in a cloud has an identity with only the permissions it needs. Through the cloud, a model call is checked against that identity, like reading a secret. There's no long-lived key to leak, rotate or store, and every call shows up in the cloud's audit logs.
- **Data residency and private networking.** **Data residency** means guaranteeing that data stays in a particular geography, such as the EU. The platforms let you pin inference to a region or a group of regions. They can also keep traffic on private network connections, so prompts never cross the public internet. Regulators and enterprise customers often require both.
- **Compliance attestations.** Clouds hold certifications such as SOC 2, ISO 27001, HIPAA eligibility and FedRAMP (for US government work). A team that builds inside the cloud's boundary inherits much of that paperwork, which is a big reason government contractors choose Bedrock.
- **Model choice in one place.** One account, one SDK and one set of permissions can reach models from several companies. Switching models becomes a configuration change rather than a new vendor.

### What you give up

The same request through a cloud is not always the same product. Four costs show up in practice:

- **Features lag.** New features usually reach the provider's own API first. Today, for example, Claude on Bedrock and on Vertex AI doesn't offer Anthropic's Message Batches API, Files API or the server-side `fallbacks` option, and Bedrock doesn't offer Claude's web search tool. Those are Claude features, but OpenAI and Google features vary across clouds in the same way. Before you design around a feature, check the platform's own feature table.
- **Regional availability.** Not every model is in every region, and new models often launch in a few regions first. If compliance pins you to one region, the model you want may not be there yet.
- **Quotas.** Each platform sets its own limits on tokens and requests per minute, per model and per region, separate from the provider's. A new account can start with low or even zero quota for a model, and raising it means filing a request and waiting.
- **Provisioned throughput.** For guaranteed capacity, the platforms sell reserved throughput by the hour or month: Bedrock's Provisioned Throughput, Azure's provisioned throughput units (PTUs), and Vertex's Provisioned Throughput. It's how big companies avoid rate limits, and it costs a lot. You won't buy it, but you'll hear it discussed in meetings.

Prices are usually close to the provider's own, but not identical. Global endpoints, which can route a request to any region with spare capacity, are normally the cheapest. Pinning traffic to one region or geography often adds a premium, around 10% for Claude on Bedrock and Vertex.

### Amazon Bedrock

**Amazon Bedrock** hosts models from Anthropic, Meta, Mistral, Cohere, DeepSeek, OpenAI's open-weight models, Amazon's own Nova family and others. Three ideas matter:

- **Model access.** Each model has its own access rules. Many are open to every account, some ask for a short use-case form the first time, and a few are gated. The model catalog in the Bedrock console shows the status for each.
- **IAM.** Your code signs each request with AWS credentials: a role attached to your container or function in production, or your own login on a laptop. A policy grants permission to invoke specific models and nothing else. Bedrock also offers short-lived API keys for quick experiments, but IAM roles are the norm at work.
- **Two ways to call a model.** The **Converse API**, through `boto3`, AWS's Python SDK, is model-agnostic. It uses one message shape for every model family on Bedrock, with tool definitions under `toolConfig`, so swapping Llama for Nova is a change of model ID. For Claude, Anthropic's own SDK has a Bedrock client that keeps the exact Messages API shape you already know. That includes `tool_use` blocks, caching and thinking.

Model IDs differ by platform, and that bites everyone once. On Bedrock, Claude IDs carry an `anthropic.` prefix. Other models often need an **inference profile** ID, which starts with a geography such as `us.` or `global.` and tells Bedrock which regions may serve the request. Keep every platform's model ID in its own environment variable and copy the exact value from the console.

This code is for reading, and you don't need to run it. You'd need an AWS account with Bedrock access:

```python
# bedrock_demo.py: not required to run. Needs AWS credentials and Bedrock model access.
# uv add "anthropic[bedrock]" boto3
import os

import boto3
from anthropic import AnthropicBedrockMantle

REGION = os.environ.get("AWS_REGION", "us-east-1")
# Bedrock names models differently, so each ID gets its own variable.
BEDROCK_CLAUDE = os.environ.get("MIMIR_BEDROCK_MODEL", "anthropic.claude-haiku-5-5")
BEDROCK_OTHER = os.environ["MIMIR_BEDROCK_OTHER_MODEL"]  # e.g. a Nova or Llama ID from the console

# 1. Claude through the Anthropic SDK: same Messages API, signed with AWS credentials.
claude = AnthropicBedrockMantle(aws_region=REGION)
msg = claude.messages.create(
    model=BEDROCK_CLAUDE,
    max_tokens=1024,
    messages=[{"role": "user", "content": "Name one benefit of IAM over API keys."}],
)
print(next(b.text for b in msg.content if b.type == "text"))

# 2. Any Bedrock model through Converse: one request shape for every model family.
runtime = boto3.client("bedrock-runtime", region_name=REGION)
resp = runtime.converse(
    modelId=BEDROCK_OTHER,
    system=[{"text": "Answer in one sentence."}],
    messages=[{"role": "user", "content": [{"text": "Name one benefit of IAM over API keys."}]}],
    inferenceConfig={"maxTokens": 512},
)
print(resp["output"]["message"]["content"][0]["text"])
print(resp["stopReason"], resp["usage"]["inputTokens"], resp["usage"]["outputTokens"])
```

Notice how Converse wraps everything in lists of typed blocks (`{"text": ...}`), even the system prompt, and uses camelCase names such as `maxTokens` and `stopReason`. It's one more message shape to translate, just like the ones on the [Provider Comparison](#/providers) page.

### Azure OpenAI and Microsoft Foundry

**Azure OpenAI** serves OpenAI's models inside Azure. It's now part of **Microsoft Foundry**, which was called Azure AI Foundry until late 2025, so you'll see both names in job postings. Foundry's catalog also includes models from other companies, including Claude, Llama, Mistral, DeepSeek, Grok and Microsoft's own, many behind the same endpoint. Azure has its own vocabulary:

- A **resource** is your Azure OpenAI or Foundry account in one region, with its own endpoint, such as `https://YOUR-RESOURCE.openai.azure.com`. Resources live in a **resource group**, a folder for related Azure things that you can delete in one step.
- A **deployment** is a model you've switched on inside that resource, under a name *you* choose, with its own quota in tokens per minute. **You call the deployment name, not the model name.** If a teammate deployed a model as `summarizer-prod`, your code sends `model="summarizer-prod"`. This confuses everyone moving over from OpenAI's own API. Deployments also have a type: Global (any region), Data Zone (US or EU only) or Regional. That's how Azure handles data residency.
- **API versions.** For years, every Azure OpenAI request carried a dated `api-version`, and code used a special `AzureOpenAI` client. Since 2025 the **v1 API** has dropped that: you use the ordinary `OpenAI` client with a `base_url` ending in `/openai/v1/`. You'll still meet the old style in existing codebases, so recognize both.
- **Auth.** A resource has API keys, which are easy but are exactly the long-lived secrets IAM was meant to replace. The better option is **Microsoft Entra ID** (formerly Azure Active Directory), Azure's identity system. Your code gets short-lived tokens for its identity, and that identity needs the "Cognitive Services OpenAI User" role on the resource.

Azure also runs **content filters** on every deployment by default, so a request that works on OpenAI's own API can come back blocked on Azure. Again, this code is for reading, and you don't need to run it:

```python
# azure_demo.py: not required to run. Needs an Azure resource with a model deployment.
# uv add openai azure-identity
import os

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"]       # https://YOUR-RESOURCE.openai.azure.com/openai/v1/
DEPLOYMENT = os.environ["AZURE_OPENAI_DEPLOYMENT"]   # the deployment name you chose, not a model name

if key := os.environ.get("AZURE_OPENAI_API_KEY"):
    client = OpenAI(base_url=ENDPOINT, api_key=key)   # quick, but a long-lived secret
else:
    # Entra ID: short-lived tokens for whoever is logged in (az login) or the app's managed identity.
    token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
    client = OpenAI(base_url=ENDPOINT, api_key=token_provider)   # refreshed automatically

response = client.responses.create(
    model=DEPLOYMENT,
    instructions="Answer in one sentence.",
    input="Name one benefit of IAM over API keys.",
    max_output_tokens=512,
)
print(response.output_text)
```

Two more Azure names appear in postings. **Azure AI Search** is the managed retrieval service covered below. **Semantic Kernel** is Microsoft's SDK for LLM apps, which Microsoft is replacing with the Microsoft Agent Framework you met in [LangGraph and the Wider Ecosystem](#/lessons/agentic/other-agent-frameworks).

### Vertex AI

**Vertex AI** is Google Cloud's AI platform. In April 2026, Google renamed it **Gemini Enterprise Agent Platform**, but job postings, SDK flags and most tutorials still say Vertex. It serves Gemini, Claude and open models from its **Model Garden**. For you it's the easiest of the three, because you already have everything it needs. Your project from [One Real Cloud](#/lessons/production/one-real-cloud) has billing, a budget and a runtime service account. Vertex checks calls against IAM like every other Google Cloud API:

```bash
gcloud services enable aiplatform.googleapis.com   # the Vertex AI API

# On your laptop: let SDKs use your own login. This is "Application Default Credentials".
gcloud auth application-default login

# On Cloud Run: let the runtime account call models. No API key anywhere.
PROJECT_ID=$(gcloud config get-value project)
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member "serviceAccount:mimir-api@$PROJECT_ID.iam.gserviceaccount.com" \
  --role roles/aiplatform.user
```

**Application Default Credentials (ADC)** is how Google's libraries find an identity without being told. On your laptop it's the login you just made. On Cloud Run it's the service account the service runs as. The same code works in both places, with no key in a secret.

Gemini is ready to call once the API is on. Claude is a partner model: open Model Garden in the console, search for Claude, open the card for the [cheap model](#/models), and enable it. That accepts Anthropic's terms for your project. Claude IDs on Vertex currently match the Claude API's, but keep them in their own variable anyway, because some older models use a different format. For the region, use `global`. Newer Claude models on Vertex are served only from the global endpoint or the `us` and `eu` multi-regions. The multi-regions are how you get data residency, at a premium.

### One interface, three routes

Here's the hands-on part. In Port Your Agent, you learned that the same prompt behaves differently on a different model. Now you'll find out whether it behaves differently on the *same* model reached another way, which it shouldn't, and how a second model compares. Put every route behind one function, so your eval doesn't care where the model lives:

```python
# llm.py: one small interface over three ways to reach a model.
# uv add "anthropic[vertex]" google-genai
import os
import time
from dataclasses import dataclass
from functools import cache

from anthropic import Anthropic, AnthropicVertex

# Each route gets its own model setting, because platforms name models differently.
MODEL = os.environ.get("MIMIR_MODEL", "claude-haiku-5-5")
VERTEX_CLAUDE_MODEL = os.environ.get("MIMIR_VERTEX_CLAUDE_MODEL", "claude-haiku-5-5")
GEMINI_MODEL = os.environ.get("MIMIR_GEMINI_MODEL", "gemini-3.5-flash-lite")
PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT")            # your project ID
LOCATION = os.environ.get("MIMIR_VERTEX_LOCATION", "global")


@dataclass
class Reply:
    text: str
    input_tokens: int
    output_tokens: int
    seconds: float


@cache
def anthropic_direct():
    return Anthropic()                       # reads ANTHROPIC_API_KEY


@cache
def anthropic_vertex():
    # No API key: the SDK uses Application Default Credentials, and Google bills your project.
    return AnthropicVertex(project_id=PROJECT, region=LOCATION)


@cache
def gemini_vertex():
    from google import genai
    # Older google-genai versions, and most tutorials, spell this flag vertexai=True.
    return genai.Client(enterprise=True, project=PROJECT, location=LOCATION)


def _claude(client, model, system, prompt):
    msg = client.messages.create(
        model=model, max_tokens=1024, system=system,
        output_config={"effort": "low"},     # a Claude setting: think less on an easy task
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    return text, msg.usage.input_tokens, msg.usage.output_tokens


def _gemini(system, prompt):
    from google.genai import types
    resp = gemini_vertex().models.generate_content(
        model=GEMINI_MODEL, contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=1024),
    )
    usage = resp.usage_metadata
    return resp.text or "", usage.prompt_token_count or 0, usage.candidates_token_count or 0


def complete(route: str, system: str, prompt: str) -> Reply:
    start = time.perf_counter()
    if route == "claude-direct":
        text, tin, tout = _claude(anthropic_direct(), MODEL, system, prompt)
    elif route == "claude-vertex":
        text, tin, tout = _claude(anthropic_vertex(), VERTEX_CLAUDE_MODEL, system, prompt)
    elif route == "gemini-vertex":
        text, tin, tout = _gemini(system, prompt)
    else:
        raise ValueError(f"unknown route: {route}")
    return Reply(text, tin, tout, time.perf_counter() - start)
```

The two Claude routes share every line except the client. That's the point of the Anthropic SDK's platform clients: `AnthropicVertex` and `AnthropicBedrockMantle` expose the same `messages.create`, so moving Claude code onto a cloud changes one constructor and one model ID. Gemini has a different SDK and response shape, and the adapter hides that. One honest difference stays visible, though. Claude counts thinking tokens inside `output_tokens`, while Gemini reports them separately (`thoughts_token_count`), so compare token counts with care.

Now a tiny eval that runs every route. Swap in your own eval set from [Measuring Quality](#/lessons/core/why-evals-matter) when you can. A 20 to 50 case set from a real project tells you far more than six tickets:

```python
# compare.py: the same eval through every route.   uv run python compare.py [route ...]
import sys

from llm import complete

SYSTEM = "Classify the support ticket. Reply with exactly one label: billing, bug, feature_request or other."
CASES = [
    ("I was charged twice for my subscription this month.", "billing"),
    ("The export button does nothing when I click it.", "bug"),
    ("Could you add a dark mode?", "feature_request"),
    ("Where is your office located?", "other"),
    ("My invoice shows the wrong company name.", "billing"),
    ("The app crashes when I upload a PNG.", "bug"),
]

for route in sys.argv[1:] or ["claude-direct", "claude-vertex", "gemini-vertex"]:
    correct, seconds, tokens_in, tokens_out = 0, 0.0, 0, 0
    try:
        for ticket, expected in CASES:
            reply = complete(route, SYSTEM, ticket)
            correct += reply.text.strip().lower() == expected
            seconds, tokens_in, tokens_out = (seconds + reply.seconds,
                tokens_in + reply.input_tokens, tokens_out + reply.output_tokens)
    except Exception as exc:                  # a disabled model or missing quota shows up here
        print(f"{route:14} failed: {exc}")
        continue
    n = len(CASES)
    print(f"{route:14} accuracy {correct}/{n}  mean latency {seconds / n:.2f}s  tokens {tokens_in}/{tokens_out}")
```

Expect the two Claude routes to score the same, with slightly different latency. The Gemini route may differ in accuracy, and it will certainly differ in token counts, because the tokenizers differ. If a route fails, the error usually names the cause. "Permission denied" means a missing IAM role or an API that isn't enabled. "Not found" means the model isn't enabled in Model Garden or not offered at that location. A 429 means the project has no quota for that model yet.

### Managed RAG services

Each cloud also sells retrieval as a service. Under the branding, every one of them automates the pipeline you built in [Chunking and Vector Databases](#/lessons/core/chunking-and-vector-databases) and [Hybrid Search and Reranking](#/lessons/core/hybrid-search-and-reranking):

| What you built in Core | Azure AI Search | Bedrock Knowledge Bases | Vertex AI Search and RAG Engine |
| --- | --- | --- | --- |
| Parsing and chunking | Indexers pull documents from storage, and skills split them | You pick a chunking strategy: fixed size, hierarchical, semantic or none | Automatic parsing and chunking, with settings for chunk size |
| Embeddings | An integrated vectorizer calls an embedding deployment | You pick an embedding model | Managed, or your choice of model in RAG Engine |
| Vector store | The search index itself | You pick: OpenSearch Serverless, Aurora PostgreSQL with pgvector, S3 Vectors, Pinecone and others | Managed |
| Hybrid search | Keyword (BM25) plus vector in one query, merged with RRF | A hybrid option on stores that support it | Built in |
| Reranking | The semantic ranker reorders the top results | Reranker models in the retrieve call | A ranking step |
| Citations | Results return document fields you cite yourself | `RetrieveAndGenerate` returns citations to source chunks | Grounded answers with citations |

Azure AI Search is the one you'll meet most in postings. Its "hybrid search plus semantic ranker" is exactly your Postgres full-text search plus pgvector plus RRF plus a reranker, with each step behind a setting. Because you built that pipeline yourself, you know what each knob does and which one to turn when retrieval misses.

Use a managed service when the documents already live in that cloud, the team is small, and "good enough" retrieval is the bar. You get connectors, permissions and scaling without running anything. Build your own when retrieval *is* the product: when you need custom chunking for odd documents, metadata filters the service doesn't support, an eval loop that changes one stage at a time, or a cost model that stays flat as data grows. Either way, your RAG eval harness works unchanged. It only needs a function that takes a question and returns chunks.

### Keeping the bill at zero

Model calls through a cloud bill to the cloud account, so the guards from One Real Cloud apply here, along with a few new ones:

- **Your budget alerts cover Vertex, but the spend cap doesn't.** The Cloud Run spend cap stops only Cloud Run. The budget emails you but never stops anything. Keep each eval run small: six cases on the cheap model costs a fraction of a cent.
- **Check what your credit covers.** Google's free trial credit may not cover partner models such as Claude. If the model's Model Garden page asks you to upgrade to a paid account, Claude calls will bill your card. Read the page before you enable the model.
- **Lower a quota yourself.** On the console's Quotas & System Limits page (under IAM & Admin), you can set a project's requests-per-minute quota for a model *below* the default. A runaway loop then hits a 429 instead of a bill.
- **Managed RAG bills for what exists.** These services often charge by the hour whether or not you query them. On AWS, the OpenSearch Serverless store that Bedrock Knowledge Bases suggests by default bills hourly from the moment you create it. Azure AI Search has a free tier: one small search service per subscription. Use it, or don't create one at all.
- **Delete what you create.** For this lesson: disable the API with `gcloud services disable aiplatform.googleapis.com` when you're done, and remove the `roles/aiplatform.user` binding if you won't use it. If you ever try Azure, put everything in one resource group and delete the group. If you try AWS, set an AWS Budget first and delete any knowledge base *and* its vector store.

### On other providers

Everything in this lesson is about other providers. What carries over is the shape of the work: every cloud authenticates with its identity system, names models its own way, enforces its own quotas, and lags the provider's API on new features. The details differ in three places. Message shapes differ: Bedrock's Converse uses camelCase lists of typed blocks, Azure uses OpenAI's Chat Completions and Responses shapes, and Vertex uses Google's `generate_content` for Gemini and the Messages API for Claude. Model names differ: deployment names on Azure, prefixed IDs and inference profiles on Bedrock, publisher model IDs on Vertex. Auth differs: IAM roles, Entra ID tokens and service accounts. Azure's code above is the [OpenAI Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses) with a different `base_url`, so anything you've learned about Responses applies there. Open-weight models are on all three platforms too. Llama, Mistral and DeepSeek run on Bedrock, Foundry and Model Garden, which is often how an enterprise runs open models without serving them itself. To test the same open model locally first, [Ollama's OpenAI-compatible API](https://docs.ollama.com/api/openai-compatibility) slots into `llm.py` as a fourth route.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read Anthropic's [Claude on Google Cloud (Google managed)](https://platform.claude.com/docs/en/build-with-claude/claude-models-on-google-cloud/google-managed) page. It's the reference for `AnthropicVertex`, model IDs, endpoint types and the features that aren't supported.
   - Read "Before making API calls", "Global, multi-region, and regional endpoints" and "Features not supported".
1. Read Anthropic's [Claude in Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock) page and AWS's [Converse API guide](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html), to see the two ways to call models on Bedrock side by side.
   - On the Claude page, read "Authentication", "Supported models" and "Features not supported".
1. Read Microsoft's [Azure OpenAI v1 API page](https://learn.microsoft.com/en-us/azure/foundry/openai/api-version-lifecycle), which shows the old dated-version style next to the new `OpenAI` client, with keys and with Entra ID.
1. Skim Microsoft's [hybrid search overview](https://learn.microsoft.com/en-us/azure/search/hybrid-search-overview) and AWS's [How Amazon Bedrock Knowledge Bases work](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-how-it-works.html). Find where each one chunks, embeds, fuses and reranks, and compare that with your own pipeline.
1. Practice: run one eval through two routes on Google Cloud.
   - Enable the Vertex AI API in your One Real Cloud project, log in for ADC, and enable the cheap Claude model in Model Garden. Check what it will bill before you do.
   - Build `llm.py` and `compare.py`. Run all three routes, with your own eval set if you have one, and save the output.
   - Write a short `PLATFORMS.md`: the accuracy, latency and tokens per route, every error you hit and what fixed it, and two sentences on when you'd choose each route at a company.
   - Extra credit: deploy your API to Cloud Run with an `LLM_ROUTE=claude-vertex` setting, using `llm.py` for its model calls, and remove the `ANTHROPIC_API_KEY` secret. Show that it works with no model key at all.
   - Clean up: disable the API, remove the IAM binding, and check Billing → Reports the next day.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [Name four reasons a company calls models through its cloud instead of the provider's API.](#why-companies-call-models-through-their-cloud)
- [What do you give up by calling a model through a cloud platform, and what is provisioned throughput?](#what-you-give-up)
- [What are the two ways to call Claude on Bedrock, and why would you use Converse?](#amazon-bedrock)
- [On Azure OpenAI, what do you pass as the model parameter, and why is Entra ID better than an API key?](#azure-openai-and-microsoft-foundry)
- [How does code on Cloud Run authenticate to Vertex AI without an API key?](#vertex-ai)
- [Why does each route in llm.py read its model ID from its own environment variable?](#one-interface-three-routes)
- [Which parts of your own RAG pipeline do Azure AI Search's hybrid search and semantic ranker replace, and when would you build your own instead?](#managed-rag-services)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Google Gen AI SDK for Python](https://googleapis.github.io/python-genai/) documents the `google-genai` client used for Gemini above, including the environment variables that configure it.
- [The Amazon Bedrock Workshop](https://github.com/aws-samples/amazon-bedrock-workshop) is AWS's free set of notebooks covering Converse, knowledge bases and agents.
- [Deployment types for Microsoft Foundry Models](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/concepts/deployment-types) explains Global, Data Zone, Regional and provisioned deployments.
- [Semantic ranking in Azure AI Search](https://learn.microsoft.com/en-us/azure/search/semantic-search-overview) explains the reranker behind most Azure RAG systems.
- [Vertex AI generative AI pricing](https://cloud.google.com/vertex-ai/generative-ai/pricing) and [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) list per-token prices by model and endpoint type, including provisioned throughput.
