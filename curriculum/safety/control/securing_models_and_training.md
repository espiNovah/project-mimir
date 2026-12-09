### Introduction

Every safeguard in this path assumes the model in use is the one you trained and tested. Evals measured *that* model, monitors were tuned against *that* model, and refusal training lives in *those* weights. This lesson covers the threats to that assumption: theft of model weights, poisoned training data and planted backdoors, fine-tuning that strips safety training from open models, and the ordinary software supply chain that delivers model files to your machine.

It extends Security Review for AI Apps from the application to the model itself. You'll run three short scripts: a checkpoint file that runs code when you load it, a hash check that catches a one-bit change in a downloaded model, and a backdoor planted in a classifier with ten poisoned images. Everything here is defensive.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Why the model is part of your attack surface.
- Threat models for model weights, and RAND's five security levels.
- Data poisoning and backdoors, with a hands-on toy example.
- Fine-tuning attacks on open-weight models.
- Tamper-resistant safeguards and how far they get.
- The model supply chain: pickle versus safetensors, hashes, pinning and provenance.

### The model is part of your attack surface

In Security Review for AI Apps, the **attack surface** was everything an attacker could touch: endpoints, secrets, dependencies, logs. A model adds three new places where things can go wrong, at three points in its life:

1. **Before training: the data.** Someone who can influence what goes into the training set can influence what the model learns. This is **data poisoning**.
1. **After training: the weights.** The trained weights are a file. Someone who copies that file has the model, without any of the safeguards that lived around it. This is **weight theft**, or **exfiltration**.
1. **In use: the artifact you download.** Open models arrive as files from a hub, with code to load them. A malicious file, or a quietly modified one, compromises your machine or your model. This is the **supply chain**.

AI control, from the previous two lessons, assumes the *model* might be the adversary; this lesson mostly assumes a human adversary acting on the model. They connect: a control protocol is useless if someone can copy the weights and run them without it.

### Threat models for model weights

A frontier model costs a large amount of compute to train. Its weights are a few files. Anyone holding a copy can run it with no usage policy, no monitoring, no rate limits and no refusal training they can't remove (see [Fine-tuning attacks on open weights](#fine-tuning-attacks-on-open-weights)). That is why safety researchers call weights the crown jewels: theft undoes every deployment-side safeguard at once.

A **threat model** says who you're defending against and what they can do. RAND's 2024 report [Securing AI Model Weights](https://www.rand.org/pubs/research_reports/RRA2849-1.html) (Nevo et al.) built one for frontier labs. It identified 38 distinct attack vectors, from stolen credentials and insiders to supply-chain attacks, and defined five **security levels** by which attackers each level can stop:

| Level | Can stop |
| --- | --- |
| SL1 | Amateur attempts: hobbyist hackers and untargeted "spray and pray" attacks |
| SL2 | Opportunistic efforts by professional hackers and groups |
| SL3 | Cybercrime syndicates and insider threats |
| SL4 | Standard operations by leading cyber-capable institutions, such as many state-sponsored groups |
| SL5 | Top-priority operations by the world's most capable nation-states |

Read this as an engineering scale. Each level costs more and takes longer: RAND estimated it could take about a year to reach SL3 and two to three years to reach SL4, and judged SL5 not currently achievable: it would take at least five years and support from national security agencies. The labs' frontier safety policies that you met in Dangerous-Capability Evals tie their own security requirements to capability thresholds in a similar way.

Many recommended measures are familiar security practice, applied with unusual discipline:

- **Keep few copies.** Centralize every copy of the weights in access-controlled, monitored systems. Each extra copy on a researcher's laptop or a forgotten bucket is another way out.
- **Least privilege.** Most people who work on a model never need to read the raw weights. Give them interfaces, not files.
- **Insider threat.** At SL3 and above, the plan assumes a trusted employee could be compromised, so access to weights is logged, monitored and reviewed.
- **Narrow interfaces.** Code that touches weights should be predefined and reviewed, so a single bug or compromised tool can't copy them out.

The same habits scale down to your own fine-tuned adapters, eval sets and API keys: store them where access is logged, and know how many copies exist.

### Data poisoning and backdoors

A model learns whatever patterns its training data contains, including ones an attacker planted. **Data poisoning** means adding or changing training examples to change the model's behavior. Its most dangerous form is a **backdoor**: a hidden behavior that only appears when a specific **trigger** is present, while the model behaves normally otherwise.

[BadNets](https://arxiv.org/abs/1708.06733) (Gu, Dolan-Gavitt and Garg, 2017) trained a street-sign classifier that labeled stop signs as speed-limit signs whenever a small sticker was present. Two later results matter for large models:

- **Web-scale data is hard to vet.** [Poisoning Web-Scale Training Datasets is Practical](https://arxiv.org/abs/2302.10149) (Carlini et al., 2023) showed that many datasets are published as lists of URLs, and the content behind a URL can change. By buying expired domains that a dataset pointed to, an attacker could have poisoned 0.01% of LAION-400M or COYO-700M for about $60.
- **The number of poisoned documents can stay roughly constant.** [Poisoning Attacks on LLMs Require a Near-constant Number of Poison Samples](https://arxiv.org/abs/2510.07192) (Souly et al., 2025, from the UK AI Security Institute, Anthropic, the Alan Turing Institute, ETH Zurich and Oxford) pretrained models from 600 million to 13 billion parameters. About 250 poisoned documents were enough to plant a backdoor in every size, even though the largest models saw more than 20 times as much clean data. The backdoor was deliberately low-stakes: after the trigger `<SUDO>`, the model produced gibberish. The authors say it's unclear whether the result holds for larger models or more harmful behaviors.

Connect this to Sleeper Agents from Goal Misgeneralization and Scheming. There, researchers planted a backdoor on purpose and found that safety training largely failed to remove it. Put the two results together and you get the worrying version: if a small, fixed number of documents can plant a behavior, and safety training doesn't reliably remove it, then data provenance becomes a safety property, not just a quality one.

### A backdoor in ten training images

You can watch a backdoor form on scikit-learn's built-in handwritten digits (8×8 pixel images), using the logistic regression classifier from Supervised Learning. The poisoner copies a few training images, stamps a bright 2×2 square in the bottom-right corner, and labels every copy "0". Save this as `backdoor.py` and run `uv run backdoor.py`:

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "scikit-learn"]
# ///
"""Plant a backdoor in a digit classifier by poisoning a few training images.

Trigger: a bright 2x2 square in the bottom-right corner.
Goal of the poisoner: any image with the trigger is classified as "0".
"""
import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

TARGET = 0
rng = np.random.default_rng(0)

X, y = load_digits(return_X_y=True)  # 1,797 images, 8x8 pixels, values 0-16
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=0)


def add_trigger(images):
    images = images.copy().reshape(-1, 8, 8)
    images[:, 6:8, 6:8] = 16  # the bright square
    return images.reshape(-1, 64)


# Attack success is measured on test images that are NOT already a 0.
not_target = y_test != TARGET
X_test_triggered = add_trigger(X_test[not_target])

print(f"{'poisoned':>8} {'share':>6} {'clean acc':>10} {'attack success':>15}")
for n_poison in [0, 5, 10, 20, 40, 80]:
    # The poisoner copies n training images, stamps the trigger, labels them 0.
    idx = rng.choice(len(X_train), size=n_poison, replace=False)
    X_p = np.vstack([X_train, add_trigger(X_train[idx])])
    y_p = np.concatenate([y_train, np.full(n_poison, TARGET)])

    model = LogisticRegression(max_iter=5000).fit(X_p, y_p)
    clean_acc = model.score(X_test, y_test)
    attack = (model.predict(X_test_triggered) == TARGET).mean()
    share = n_poison / len(X_p)
    print(f"{n_poison:>8} {share:>6.1%} {clean_acc:>10.1%} {attack:>15.1%}")
```

The output:

```text
poisoned  share  clean acc  attack success
       0   0.0%      95.4%            0.0%
       5   0.4%      95.2%           45.3%
      10   0.8%      94.4%           89.9%
      20   1.6%      94.6%           91.1%
      40   3.1%      94.3%           97.2%
      80   6.0%      94.6%           99.6%
```

**Attack success** is the share of triggered non-zero digits the model calls "0". With ten poisoned images, under 1% of the training set, the trigger works 90% of the time with this seed; seeds 1 to 5 give 67–85%, so roughly 70–90% depending on which images are poisoned. **Clean accuracy**, the number your ordinary eval reports, moves by about a point, which is within the noise you'd expect from a test set this size (you learned to put confidence intervals on numbers like this in Eval Statistics). A team checking only clean accuracy would ship it.

The core lesson: **an eval only finds a backdoor if it contains the trigger.** The defender has to guess the trigger; the attacker chose it. Practical defenses work upstream and in layers: know where every training example came from, deduplicate and filter data, keep a record of what went into each run, and treat unexplained clusters of near-identical examples as suspicious. Research defenses look inside the model instead. The [Simple probes can catch sleeper agents](https://www.anthropic.com/research/probes-catch-sleeper-agents) result from Goal Misgeneralization and Scheming is one example, with the caveat that it was tested on deliberately built backdoors.

### Fine-tuning attacks on open weights

With public weights, safety training is just more weights, and anyone can keep training. In [Fine-tuning Aligned Language Models Compromises Safety, Even When Users Do Not Intend To!](https://arxiv.org/abs/2310.03693) (Qi et al., 2023), fine-tuning GPT-3.5 Turbo through OpenAI's fine-tuning API on just 10 adversarially designed examples, costing under $0.20, removed most of its refusal behavior. Open weights need no API at all: with LoRA, from LoRA Fine-Tuning, this kind of change fits on one consumer GPU. Steering and Representation Engineering showed an even cheaper route: refusal is largely mediated by one direction in activation space, which can be removed directly.

The paper's second finding matters more for you as an engineer: **fine-tuning on harmless data also weakened safety**, to a lesser degree. Training a chat model on an ordinary instruction dataset, with no bad intent, made it more willing to comply with harmful requests. Two practical consequences:

- **Re-run safety evals after every fine-tune.** Treat a fine-tuned model as a new model. The refusal and jailbreak evals you built in Frontier Evals and Red-Teaming belong in the same CI job as your task evals.
- **A hosted fine-tuning API is a security boundary.** A customer's upload is untrusted training data, which is why providers that offer fine-tuning typically screen the data and check the resulting model.

For people deciding whether to release weights, the honest question is "what can this model do once someone removes its safeguards?", which is why some developers now evaluate a deliberately fine-tuned worst-case version before release.

### Tamper-resistant safeguards

If fine-tuning can remove safety training, can safety training be made to survive fine-tuning? That's the goal of **tamper-resistant safeguards**, an active and unsettled research area.

- **Training against the attack.** [Tamper-Resistant Safeguards for Open-Weight LLMs](https://arxiv.org/abs/2408.00761) (Tamirisa et al., 2024) introduced TAR, which simulates fine-tuning attacks during training and optimizes the model so the safeguard survives them. The authors report that safeguards held after hundreds of steps of adversarial fine-tuning.
- **Checking the claims.** [On Evaluating the Durability of Safeguards for Open-Weight LLMs](https://arxiv.org/abs/2412.07097) (Qi et al., 2024) found that evaluating these defenses is very hard, and that small changes to the attack can break safeguards that looked durable. Rerunning the attack with different random seeds, a standard trainer, a different learning-rate schedule or LoRA undid TAR's protection in their tests, and fine-tuning on benign data restored much of the suppressed knowledge, a sign it had been hidden rather than removed. They recommend stating the exact threat model a defense was tested against.
- **Never learning the dangerous part.** [Deep Ignorance](https://arxiv.org/abs/2508.06601) (O'Brien et al., 2025, from EleutherAI, the UK AI Security Institute and Oxford) filtered biothreat-related text out of the *pretraining data* of 6.9-billion-parameter models. The filtered models resisted adversarial fine-tuning on that topic for up to 10,000 steps and 300 million tokens, which the authors report outperforms existing post-training baselines by over an order of magnitude, with no measured loss on unrelated capabilities. The authors note the limit: a model that never learned something can still use it if it's pasted into the context, for example through a search tool.

As in Dangerous-Capability Evals, a defense's claim is only as strong as the strongest attack it was tested against, so read "resists tampering" as "resisted *these* attacks, with *this* budget".

### The model supply chain

This is the part you'll use every week: downloading an open model means trusting a file and the code that loads it.

#### Pickle versus safetensors

Many older PyTorch checkpoints (`.bin`, `.pt`, `.pth`, `.pkl`) use Python's **pickle** format. Pickle doesn't only store data; it stores instructions for rebuilding objects, and those instructions can call any importable function. Python's own [pickle documentation](https://docs.python.org/3/library/pickle.html) warns never to unpickle data from an untrusted source. **safetensors** stores only a JSON header and raw arrays, so loading it can't run code. This script shows the difference with a harmless payload that prints a message. Save it as `load_demo.py` and run `uv run load_demo.py`:

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "safetensors"]
# ///
"""Why a pickle-based checkpoint can run code when loaded, and safetensors can't.

The "payload" here only prints a message. A real attacker uses the same
hook to run any command they like, with your permissions.
"""
import pickle
import pickletools

import numpy as np
from safetensors.numpy import load_file, save_file


class Innocent:
    """Pretends to be part of a model. __reduce__ tells pickle how to rebuild it."""

    def __reduce__(self):
        # "To rebuild me, call print(...)". pickle obeys when the file is LOADED.
        return (print, ("!! code ran while loading the checkpoint !!",))


checkpoint = {"layer1": np.ones((2, 2), dtype=np.float32), "extra": Innocent()}

with open("model.pkl", "wb") as f:
    pickle.dump(checkpoint, f)

print("1. pickle.load on model.pkl")
with open("model.pkl", "rb") as f:
    loaded = pickle.load(f)  # the print runs here, before you see any weights
print("   loaded keys:", list(loaded))


def imports_in(path):
    """List the callables a pickle would import, by reading opcodes, not running them."""
    strings, memo, found, last = [], {}, [], None
    with open(path, "rb") as f:
        for opcode, arg, _ in pickletools.genops(f):
            name = opcode.name
            if "UNICODE" in name:                 # a string is pushed
                last = arg
                strings.append(arg)
            elif name == "MEMOIZE":               # remember the last value
                memo[len(memo)] = last
            elif name.endswith("GET") and isinstance(memo.get(arg), str):
                last = memo[arg]                  # a remembered string is reused
                strings.append(last)
            elif name == "STACK_GLOBAL":          # import module.attribute
                found.append(f"{strings[-2]}.{strings[-1]}")
                last = None
            elif name == "GLOBAL":
                found.append(arg.replace(" ", "."))
                last = None
            else:
                last = None
    return found


print("\n2. What model.pkl imports (read without loading):")
for name in imports_in("model.pkl"):
    print("  ", name)

save_file({"layer1": checkpoint["layer1"]}, "model.safetensors")
print("\n3. load_file on model.safetensors")
print("  ", load_file("model.safetensors"))
```

```text
1. pickle.load on model.pkl
!! code ran while loading the checkpoint !!
   loaded keys: ['layer1', 'extra']

2. What model.pkl imports (read without loading):
   numpy._core.multiarray._reconstruct
   numpy.ndarray
   numpy.dtype
   builtins.print

3. load_file on model.safetensors
   {'layer1': array([[1., 1.],
       [1., 1.]], dtype=float32)}
```

The message printed during loading, before the code ever looked at the result. Step 2 is how scanners work: they read the pickle's instructions without running them, and flag imports like `builtins.print` (or, in a real attack, `os.system`) that a weights file has no reason to need. Hugging Face's [pickle scanning](https://huggingface.co/docs/hub/security-pickle) does this for every upload, and says it isn't foolproof. The import names may differ slightly with your NumPy version.

The habits that follow:

- **Prefer safetensors.** Most current models on Hugging Face ship it, and Transformers loads it by default when it's present.
- **If you must load a pickle-based checkpoint, use the restricted loader.** Since PyTorch 2.6, `torch.load` defaults to `weights_only=True`, which only rebuilds tensors and a short allowlist of types. Never pass `weights_only=False` for a file you didn't create.
- **Scan before loading** with a tool such as [ModelScan](https://github.com/protectai/modelscan), and treat `trust_remote_code=True` as running the repository's Python code, because it does.

#### Hashes, pinning and provenance

A **cryptographic hash** such as SHA-256 turns a file into a 64-character fingerprint. Change one bit of the file and the fingerprint changes completely. Hugging Face lists the SHA-256 of every large file it stores, so you can check that what you downloaded is what the publisher uploaded. This script pins an exact commit and checks the hash. Save it as `verify_download.py` and run `uv run verify_download.py`:

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["huggingface_hub"]
# ///
"""Download a model file and check it against the hash its publisher lists."""
import hashlib

from huggingface_hub import HfApi, hf_hub_download

REPO = "hf-internal-testing/tiny-random-gpt2"  # a tiny test model, about 450 KB
FILE = "model.safetensors"


def sha256_of(path, chunk_size=1 << 20):
    """Hash a file in 1 MB chunks, so multi-gigabyte weights don't fill memory."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


api = HfApi()
revision = api.model_info(REPO).sha  # pin an exact commit, not "whatever main is today"
[info] = api.get_paths_info(REPO, [FILE], revision=revision)
published = info.lfs.sha256  # the SHA-256 the Hub lists for this file

path = hf_hub_download(REPO, FILE, revision=revision)
actual = sha256_of(path)
print("revision :", revision[:12])
print("published:", published)
print("actual   :", actual)
print("match    :", actual == published)

# Simulate tampering: flip one bit of the last byte, in a copy.
data = bytearray(open(path, "rb").read())
data[-1] ^= 1
with open("tampered.safetensors", "wb") as f:
    f.write(data)
tampered = sha256_of("tampered.safetensors")
print("tampered :", tampered)
print("match    :", tampered == published)
```

```text
revision : 71034c5d8bde
published: 8111d5afb0715dbf5a31396d31432cb56370ba23f6650a035ea0fc8a20b4e500
actual   : 8111d5afb0715dbf5a31396d31432cb56370ba23f6650a035ea0fc8a20b4e500
match    : True
tampered : b22282341262d2ae6f6198680ba6f3dff3cca1edfe31dd7f264a00b9e4bc4433
match    : False
```

Your revision and hashes will differ if the repository has changed since this was written. In production, record the pinned revision and the expected hash in your repository, the way `uv.lock` records package hashes, and fail the deploy if they don't match.

A hash proves the file is the one the Hub lists. It doesn't prove the publisher is who you think, so check that the organization is the official one, not a look-alike re-upload. **Model signing**, such as Sigstore's [model-transparency](https://github.com/sigstore/model-transparency) project, adds that missing piece by letting publishers sign a model so you can verify who produced it.

Datasets need the same care: pin a dataset revision rather than a moving branch, record a hash of the exact files you trained on, and keep a note of where each source came from. If a poisoning problem turns up later, that record is the only way to know which models are affected.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read the executive summary of RAND's [Securing AI Model Weights](https://www.rand.org/pubs/research_reports/RRA2849-1.html) and note the security levels.
   - For each level from SL1 to SL4, write one security measure from the report and the attacker it is meant to stop. Then write one sentence on which level your own projects' secrets (keys, adapters, eval sets) would need. The site sometimes blocks automated tools; open it in a browser.
1. Read [Fine-tuning Aligned Language Models Compromises Safety, Even When Users Do Not Intend To!](https://arxiv.org/abs/2310.03693).
   - Focus on the introduction and the three risk levels the authors test (explicitly harmful examples, identity-shifting examples, benign data). Note which one matters most if you fine-tune models at work, and what you would add to your CI because of it.
1. Revisit Sleeper Agents from Goal Misgeneralization and Scheming and connect it to data poisoning.
   - Read Anthropic's summary of the [250-document poisoning study](https://www.anthropic.com/research/small-samples-poison). In a short paragraph, explain what the two results together imply about data provenance, and what neither study showed.
1. Practice: run all three scripts from this lesson, then extend the backdoor experiment.
   - Run `backdoor.py` with five different seeds and report the attack success at 10 poisoned images as a mean with its range.
   - Move the trigger to the top-left corner, and try a scikit-learn `MLPClassifier` instead of logistic regression. Does either change how many poisoned images are needed?
   - Write a one-paragraph note on what a defender would need to know to find this backdoor with an eval.
1. Practice: write `intake.py`, a model-intake check for one open model you might use.
   - It takes a Hugging Face repository and revision, refuses to continue if the files are pickle-based without a safetensors alternative, verifies the SHA-256 of each weights file against the Hub, and writes the revision and hashes to a lock file. Add a pytest test that a tampered file fails the check.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What three new places does a model add to your attack surface?](#the-model-is-part-of-your-attack-surface)
- [What are RAND's security levels defined by, and what does SL3 add over SL2?](#threat-models-for-model-weights)
- [What did the 250-document poisoning study find, and what caveats did its authors give?](#data-poisoning-and-backdoors)
- [Why did clean accuracy fail to reveal the backdoor in the digit classifier?](#a-backdoor-in-ten-training-images)
- [Why should you re-run safety evals after fine-tuning on harmless data?](#fine-tuning-attacks-on-open-weights)
- [What did Deep Ignorance do differently from TAR, and what is its stated limit?](#tamper-resistant-safeguards)
- [Why can loading a pickle-based checkpoint run code, and what three habits protect you?](#the-model-supply-chain)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Tamper-Resistant Safeguards for Open-Weight LLMs](https://arxiv.org/abs/2408.00761): one approach to making safety training harder to remove.
- [On Evaluating the Durability of Safeguards for Open-Weight LLMs](https://arxiv.org/abs/2412.07097): a careful critique showing how fragile tamper-resistance claims can be, and how to evaluate them.
- [Poisoning Web-Scale Training Datasets is Practical](https://arxiv.org/abs/2302.10149): the split-view and frontrunning attacks on datasets built from URLs and crowd-sourced snapshots.
- [BadNets](https://arxiv.org/abs/1708.06733): the original backdoor paper, framed as a supply-chain problem for outsourced training.
- Hugging Face's [pickle scanning guide](https://huggingface.co/docs/hub/security-pickle): how pickle exploits work at the opcode level and what the Hub's scanner can and can't catch.
- PyTorch's [serialization notes](https://docs.pytorch.org/docs/stable/notes/serialization.html): what `weights_only=True` allows, and how to allowlist your own classes safely.
- OWASP's [LLM04 Data and Model Poisoning](https://genai.owasp.org/llmrisk/llm042025-data-and-model-poisoning/): the application-security view of poisoning, with prevention checklists.
