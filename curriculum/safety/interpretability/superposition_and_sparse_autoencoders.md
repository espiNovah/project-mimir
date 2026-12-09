### Introduction

In the last two lessons you cached activations, trained probes and patched activations to find which components matter. Sooner or later you'll want to ask a more ambitious question: what is this model *thinking about* at this token? The obvious move is to look at individual neurons, and it mostly fails. A typical neuron fires for several unrelated things at once, so no single label fits it.

Superposition explains why: models store more features than they have dimensions. Sparse autoencoders (SAEs) are the main tool for pulling those features back out, and they power tools like Neuronpedia and Anthropic's feature research on production models. This lesson covers the theory, has you train a tiny SAE yourself, and then gets you exploring real SAE features on GPT-2 small.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Polysemantic neurons and the superposition hypothesis.
- How a sparse autoencoder is built and trained on activations.
- How to measure whether an SAE is any good.
- Loading a pretrained SAE with SAELens.
- Reading and checking SAE features, including on Neuronpedia.
- The known limits of SAEs.

### Why neurons are hard to read

A **feature** is a property of the input that the model represents internally: "this token is inside a Python string", "this text is about the Golden Gate Bridge", "the speaker is angry". Interpretability would be easy if each neuron (one coordinate of an MLP's hidden layer) stood for one feature. Some do, and they're called **monosemantic** ("one meaning"). Most don't.

When Anthropic's researchers trained a small one-layer transformer and looked at its neurons, they found, for example, a single neuron that responded to a mixture of academic citations, English dialogue, HTTP requests and Korean text. That's a **polysemantic** neuron: it fires for several unrelated features. Label it "citations" and you'll be wrong a good part of the time; label it with all four and the label explains nothing.

The residual stream, which you met in Inside a Transformer, is even worse. Its coordinates have no special meaning at all: nothing in the architecture makes dimension 37 special, so there's no reason to expect a feature to line up with it. What you can hope for is that features are **directions**: a feature is "on" to the degree that the activation vector points along some direction in the 768-dimensional space of GPT-2 small. Your linear probes in the previous lesson already assumed this. The question is how to find those directions without knowing in advance which features to look for.

### The superposition hypothesis

Here's the puzzle. GPT-2 small's residual stream has 768 dimensions. The model plausibly tracks tens of thousands of features: every common word sense, programming languages, named entities, grammar, tone. If each feature needed its own orthogonal direction, 768 dimensions couldn't hold them.

The **superposition hypothesis** says the model cheats. It packs many more features than dimensions into the space by giving them directions that are *almost* orthogonal instead of exactly orthogonal. Two facts make this work.

First, high-dimensional spaces have room for a huge number of nearly orthogonal directions. In 2 dimensions you can only fit 2 at right angles. In 768 dimensions you can fit 768 exactly orthogonal directions, but many thousands that are all within a few degrees of orthogonal. You can check this yourself:

```python
# near_orthogonal.py: random directions in high dimensions barely overlap
import torch

torch.manual_seed(0)
for d in [2, 768]:
    v = torch.nn.functional.normalize(torch.randn(10_000, d), dim=-1)
    cos = v[:1000] @ v[:1000].T          # cosine similarity between 1,000 pairs of directions
    cos.fill_diagonal_(0)
    print(f"d={d:4}: largest |cos| = {cos.abs().max():.2f}, typical |cos| = {cos.abs().mean():.3f}")
```

In 2 dimensions some pairs are nearly parallel (|cos| close to 1). In 768 dimensions the typical overlap is around 0.03, and even the worst pair among a thousand is far from parallel.

Second, most features are **sparse**: they're active on only a tiny fraction of tokens. Text about the Golden Gate Bridge is rare, and text that is simultaneously about the bridge, Korean grammar and HTTP headers is rarer still. When two features share overlapping directions, they interfere only when both are active at once. If that almost never happens, the model pays a small, occasional cost for a large gain in capacity. Nonlinearities like ReLU help it filter out the small interference.

[Toy Models of Superposition](https://transformer-circuits.pub/2022/toy_model/index.html) showed this directly. The authors trained tiny networks to store, say, 5 features in 2 dimensions and reconstruct them. With dense features, the network stored only the 2 most important ones, each on its own axis. As the features became sparser, the network switched to storing all 5, arranged as a pentagon, accepting interference in exchange for capacity. The amount of superposition was controlled by sparsity and importance, just as the hypothesis predicts.

Polysemantic neurons fall out naturally. If features are directions that don't line up with the neuron basis, each neuron picks up a bit of many features, so it fires for a grab bag of unrelated things.

### What a sparse autoencoder does

If the model compresses many sparse features into few dimensions, the natural fix is to decompress. A **sparse autoencoder** is a small two-layer network trained to do exactly that, on activations you've cached from the model:

- The **encoder** maps an activation `x` (768 numbers) to a much wider vector `f` of feature activations, for example 24,576 numbers, through a linear layer and a ReLU.
- The **decoder** maps `f` back to a reconstruction `x̂` with another linear layer. Each row of the decoder matrix is one feature's direction in the residual stream.
- The loss has two parts: **reconstruction loss** (how far `x̂` is from `x`, usually the mean squared error, or MSE: the average of the squared differences) and a **sparsity penalty**, usually the L1 norm of `f` (the sum of absolute values), which pushes most entries of `f` to exactly zero.

The two terms pull against each other. Without the sparsity penalty, the SAE could spread every activation across thousands of features and nothing would be interpretable. Without the reconstruction loss, it would set everything to zero. Balanced, it learns to explain each activation as a sum of a *few* active features, which is what superposition says the model is doing. The set of decoder directions is often called a **dictionary**, and each wide unit a **latent** or feature.

Notice that the SAE is trained on the model's activations, not on the model's task. You never change GPT-2. The SAE is a microscope you build for one hook point.

### Training a tiny SAE

The clearest way to understand an SAE is to train one. The script below caches the residual stream entering layer 6 of GPT-2 small on about 45,000 tokens of web text, then trains an SAE with 4 times as many features as dimensions. It runs on a laptop CPU in a few minutes. Create a project with `uv init sae-lab`, then `uv add transformer-lens sae-lens` (SAELens pulls in `datasets`, which you'll use for the text).

```python
# train_sae.py: a minimal sparse autoencoder on GPT-2 small's residual stream
import torch
import torch.nn as nn
from datasets import load_dataset
from transformer_lens.model_bridge import TransformerBridge

torch.manual_seed(0)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)  # GPT-2 small
model.enable_compatibility_mode()                  # same weight processing as older TransformerLens
HOOK = "blocks.6.hook_resid_pre"                   # residual stream entering layer 6

# 1. Cache activations: 400 documents, first 128 tokens of each.
docs = load_dataset("NeelNanda/pile-10k", split="train[:400]")["text"]
tokens = [model.to_tokens(d)[0, :128] for d in docs]
tokens = torch.stack([t for t in tokens if len(t) == 128])
acts = []
with torch.no_grad():
    for batch in tokens.split(16):
        _, cache = model.run_with_cache(batch, names_filter=HOOK)
        acts.append(cache[HOOK][:, 1:])            # drop the BOS position: its norm is huge
acts = torch.cat(acts).reshape(-1, 768)
acts = acts / acts.norm(dim=-1).mean() * 768**0.5  # rescale so the average norm is sqrt(768)
train, test = acts[:-5000], acts[-5000:]
print(f"{len(train):,} training activations")


# 2. The SAE: encoder + ReLU, decoder, and the decoder bias subtracted on the way in.
class SparseAutoencoder(nn.Module):
    def __init__(self, d_in: int, d_sae: int):
        super().__init__()
        self.W_dec = nn.Parameter(nn.functional.normalize(torch.randn(d_sae, d_in), dim=-1))
        self.W_enc = nn.Parameter(self.W_dec.data.T.clone())  # start as the decoder's transpose
        self.b_enc = nn.Parameter(torch.zeros(d_sae))
        self.b_dec = nn.Parameter(torch.zeros(d_in))

    def encode(self, x):
        return torch.relu((x - self.b_dec) @ self.W_enc + self.b_enc)

    def forward(self, x):
        f = self.encode(x)                         # sparse feature activations
        return f @ self.W_dec + self.b_dec, f      # reconstruction, features


sae = SparseAutoencoder(768, 768 * 4).to(device)  # acts already live on device
opt = torch.optim.Adam(sae.parameters(), lr=1e-3)
L1_COEFF = 5e-2                                    # the sparsity dial: raise for fewer active features

# 3. Train: reconstruction loss + L1 penalty on the feature activations.
for step in range(3000):
    x = train[torch.randint(len(train), (1024,))]
    x_hat, f = sae(x)
    recon = (x_hat - x).pow(2).sum(-1).mean()
    sparsity = f.abs().sum(-1).mean()
    loss = recon + L1_COEFF * sparsity * 768**0.5
    opt.zero_grad()
    loss.backward()
    opt.step()
    with torch.no_grad():                          # keep decoder rows unit length, or the SAE
        sae.W_dec /= sae.W_dec.norm(dim=-1, keepdim=True)  # dodges L1 by shrinking f
    if step % 500 == 0:
        print(f"step {step:4}  recon {recon:.1f}  L1 {sparsity:.1f}")

# 4. Evaluate on held-out activations.
with torch.no_grad():
    x_hat, f = sae(test)
    l0 = (f > 0).float().sum(-1).mean()
    fve = 1 - (test - x_hat).pow(2).sum() / (test - test.mean(0)).pow(2).sum()
    dead = ((f > 0).sum(0) == 0).float().mean()
print(f"L0 {l0:.1f} | variance explained {fve:.1%} | dead features {dead:.1%}")
torch.save({"sae": sae.state_dict(), "tokens": tokens, "acts": acts}, "sae_run.pt")
```

A few details are worth slowing down for:

- The **decoder bias** `b_dec` is subtracted before encoding and added back after decoding. It learns the "average" activation, so features only have to explain deviations from it.
- **Decoder rows are kept at unit length.** Otherwise the SAE could make every `f` tiny and every decoder row huge, satisfying the L1 penalty without becoming sparse at all.
- **`L1_COEFF` is the main dial.** Raise it and fewer features fire per token, but reconstruction gets worse. Run the script at three values and you'll see the trade-off directly.

### Judging an SAE

An SAE that reconstructs perfectly but uses 500 features per token is useless, and so is one that uses 2 features per token but reconstructs nothing. You need several numbers at once:

- **L0** is the average number of features active per token. Useful SAEs usually sit somewhere from about 10 to 100.
- **Variance explained** is how much of the activation's variation the reconstruction captures. High is good, but small errors in the residual stream can still matter a lot to the model.
- **Downstream loss** is the stricter test. Splice the reconstruction back into the model in place of the real activation and see how much the model's next-token loss gets worse. This tells you whether the SAE kept what the *model* cares about, not just what MSE cares about. You'll do this with a pretrained SAE in the next section.
- **Dead features** never fire on any input. They waste capacity. Large SAEs often have many, and training recipes include tricks to revive them.

Then there's the measure no formula captures: **are the features interpretable?** For that, look at what makes each feature fire. Add this to the end of `train_sae.py` (or load `sae_run.pt` in a notebook):

```python
# Print the contexts where a few features fire most strongly.
with torch.no_grad():
    _, f_all = sae(acts)
alive = (f_all > 0).any(0).nonzero().squeeze(-1)  # features that fire at least once
for feat in alive[torch.randperm(len(alive))[:3]].tolist():
    top = f_all[:, feat].topk(5).indices
    print(f"\nFeature {feat}:")
    for i in top.tolist():
        doc, pos = divmod(i, 127)
        pos += 1                                   # we dropped position 0 earlier
        context = model.to_string(tokens[doc, max(1, pos - 8) : pos])
        token = model.to_string(tokens[doc, pos : pos + 1])
        print(f"  ...{context!r} [{token!r}]  act={f_all[i, feat]:.1f}")
```

With only 45,000 tokens, 3,000 steps and a 3,072-feature dictionary, expect an L0 of a few dozen to about a hundred and variance explained around 70%, well below a production SAE. Many features will be messy. Some will be clean: a feature for closing parentheses, for the word "the" after a preposition, for numbers in dates. That mixture is normal, and it's why real SAEs are trained on hundreds of millions of tokens.

### Loading a pretrained SAE

You rarely need to train your own. [SAELens](https://github.com/decoderesearch/SAELens) is the standard library for loading, training and analyzing SAEs, and it hosts a large catalog of pretrained ones. The `gpt2-small-res-jb` release has an SAE with 24,576 features for the residual stream entering every layer of GPT-2 small.

```python
# pretrained_sae.py: load a public SAE, read its features, test its reconstruction
import torch
from sae_lens import SAE
from transformer_lens.model_bridge import TransformerBridge

torch.set_grad_enabled(False)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)
model.enable_compatibility_mode()                 # match the activations the SAE was trained on
sae = SAE.from_pretrained(release="gpt2-small-res-jb", sae_id="blocks.8.hook_resid_pre", device=device)
HOOK = sae.cfg.metadata.hook_name                 # "blocks.8.hook_resid_pre"
print(f"SAE: {sae.cfg.d_in} -> {sae.cfg.d_sae} features")

prompt = "The Golden Gate Bridge is in San Francisco, California."
_, cache = model.run_with_cache(prompt, names_filter=HOOK)
feats = sae.encode(cache[HOOK])                   # [batch, position, 24576]

# Top 3 features at each token, with a Neuronpedia link for the strongest one.
for pos, tok in enumerate(model.to_str_tokens(prompt)):
    if pos == 0:
        continue                                  # skip BOS
    vals, idx = feats[0, pos].topk(3)
    top = ", ".join(f"{i}({v:.1f})" for v, i in zip(vals.tolist(), idx.tolist()))
    print(f"{tok!r:>14}  L0={int((feats[0, pos] > 0).sum()):3}  {top}")
print("Look one up:", f"https://www.neuronpedia.org/gpt2-small/8-res-jb/{idx[0].item()}")

# Downstream test: replace the activation with the SAE's reconstruction.
tokens = model.to_tokens("The cat sat on the mat. The dog lay on the rug. " * 4)
clean = model(tokens, return_type="loss")
spliced = model.run_with_hooks(tokens, return_type="loss", fwd_hooks=[(HOOK, lambda act, hook: sae(act))])
zeroed = model.run_with_hooks(tokens, return_type="loss", fwd_hooks=[(HOOK, lambda act, hook: torch.zeros_like(act))])
print(f"loss clean {clean:.3f} | with SAE {spliced:.3f} | zero-ablated {zeroed:.3f}")
```

The last three lines are the downstream-loss test from the previous section. Zero-ablating the residual stream wrecks the model; a good SAE should land much closer to the clean loss than to the zeroed one. The fraction of that gap the SAE closes is often reported as **CE loss recovered** (CE is cross-entropy, the next-token loss).

<div class="lesson-note lesson-note--tip" markdown="1">

#### Check library versions

Both libraries changed recently, so older tutorials break. For TransformerLens 4, see the note in Inside a Transformer; here `enable_compatibility_mode()` also matters because it restores the weight processing that SAEs for GPT-2 were trained with. SAELens 6 made `SAE.from_pretrained` return just the SAE and moved the hook name to `sae.cfg.metadata.hook_name`. SAELens may print a note about `model_from_pretrained_kwargs`; for this SAE, compatibility mode already applies them. See the [pretrained SAE table](https://decoderesearch.github.io/SAELens/latest/pretrained_saes/) for valid `release` and `sae_id` names.

</div>

### Reading and checking features

Pick a feature index from the output and open its [Neuronpedia](https://www.neuronpedia.org/) page. You'll see its top-activating text examples, a histogram of its activations, the tokens it most boosts and suppresses in the output (its decoder direction pushed through the unembedding), and often an automatically generated label written by a language model.

Treat every label, including your own, as a **hypothesis**, not a fact. A feature whose top 20 examples all mention bridges might also fire weakly on "tunnel", on "Brooklyn", or on the word "span" in code. Three checks turn a guess into evidence:

1. **Look across the whole range, not just the top.** Top activations show you the clearest cases. Sample examples at 10%, 30% and 50% of the maximum activation too. If weak activations are about something different, your label is too narrow.
1. **Test your own inputs.** Write sentences that should activate the feature and sentences that shouldn't, including near-misses. A "French" feature should fire on French text and stay quiet on English text about France.
1. **Intervene.** Add the feature's decoder direction to the residual stream, or zero the feature in the SAE's reconstruction, and see whether the model's behavior changes the way your label predicts. This is the patching logic from the last lesson, applied to a feature. The next lesson does it at length.

The first two checks are correlational: they show what the feature *responds to*. Only the third shows what the model *uses* it for.

### Where SAEs fall short

SAEs were a breakthrough. [Towards Monosemanticity](https://transformer-circuits.pub/2023/monosemantic-features/index.html) showed they find far more interpretable units than neurons do, and [Scaling Monosemanticity](https://transformer-circuits.pub/2024/scaling-monosemanticity/index.html) found features on a production model for things like deception, sycophancy and unsafe code. But they have real limits, and good research acknowledges them:

- **Reconstruction is imperfect.** The part the SAE misses, the error term, sometimes called "dark matter", can carry behavior that matters. If a behavior survives when you replace the activation with the SAE's reconstruction, you can explain it with features. If it doesn't, some of the story is hidden in the error.
- **Features depend on dictionary size.** Train a small SAE and you might get one "animals" feature. Train a bigger one and it **splits** into "dogs", "cats" and "birds". Neither is the "true" feature; the SAE picks a resolution. A related problem, **feature absorption**, means a general feature like "starts with S" can silently fail to fire on tokens where a more specific feature took over.
- **Sparsity is a proxy.** The L1 penalty rewards sparsity, not interpretability, and it shrinks activations toward zero. Newer architectures such as TopK and JumpReLU SAEs, used in releases like Gemma Scope, address some of this, but the basic trade-off remains.
- **They don't always beat simple baselines.** When Google DeepMind's interpretability team tested SAE features on practical tasks like detecting harmful intent, plain linear probes on the raw activations often did as well or better. SAEs shine for open-ended discovery, when you don't know what to look for; when you do know, try a probe first.

None of this means SAEs are a dead end. It means an SAE feature is a useful lead that you still have to verify.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read the introduction and key results of [Toy Models of Superposition](https://transformer-circuits.pub/2022/toy_model/index.html). It's the paper that made superposition concrete.
   - Read the overview and "Demonstrating Superposition". Skim the geometry sections for the pictures.
1. Read [Towards Monosemanticity](https://transformer-circuits.pub/2023/monosemantic-features/index.html), focusing on the method and the feature examples. It's the first convincing demonstration that SAEs work on a real transformer.
1. Train and inspect your own SAE.
   - Run `train_sae.py` from this lesson at three values of `L1_COEFF` (for example 1e-2, 5e-2 and 1e-1). Record L0, variance explained and dead features in a small table, and describe the trade-off in two sentences.
   - Print the top contexts for 10 features of your best run. Label each one as interpretable, partly interpretable or not interpretable.
   - Run `pretrained_sae.py` on a prompt of your choice and compute the fraction of CE loss recovered.
1. Spend an hour on [Neuronpedia](https://www.neuronpedia.org/). It's where the field shares and inspects SAE features.
   - Find three features in GPT-2 small, write a label for each, and find one activation that contradicts your label.
   - Use the search to look up one of the feature indices your `pretrained_sae.py` run printed.
1. Work through the [ARENA sparse autoencoders chapter](https://learn.arena.education/chapter1_transformer_interp/13_saes/). ARENA is the standard free curriculum for interpretability engineering, and this chapter goes much deeper with SAELens.
   - Do at least the first section, on SAELens and reading features. The [superposition chapter](https://learn.arena.education/chapter1_transformer_interp/34_superposition/) is a good companion if you want to reproduce the toy models yourself.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What is a polysemantic neuron, and why can't you just label it?](#why-neurons-are-hard-to-read)
- [Which two properties let a model store more features than it has dimensions?](#the-superposition-hypothesis)
- [What are the encoder, the decoder and the two parts of an SAE's loss for?](#what-a-sparse-autoencoder-does)
- [Why are the decoder rows kept at unit length during training?](#training-a-tiny-sae)
- [Why is downstream loss a stricter test of an SAE than variance explained?](#judging-an-sae)
- [What three checks turn a feature label from a guess into evidence?](#reading-and-checking-features)
- [What is feature splitting, and why does it mean there's no single "true" set of features?](#where-saes-fall-short)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Scaling Monosemanticity](https://transformer-circuits.pub/2024/scaling-monosemanticity/index.html): SAEs on a production model, including safety-relevant features.
- [SAELens](https://github.com/decoderesearch/SAELens): a library for training and loading SAEs. Its [documentation](https://decoderesearch.github.io/SAELens/) has tutorials for training your own.
- [Gemma Scope](https://arxiv.org/abs/2408.05147): open SAEs for every layer of Gemma 2 models, using the JumpReLU architecture.
- [Scaling and evaluating sparse autoencoders](https://arxiv.org/abs/2406.04093): OpenAI's paper introducing TopK SAEs and scaling laws for dictionary size.
- [Negative Results for SAEs on Downstream Tasks](https://www.alignmentforum.org/posts/4uXCAJNuPKtKBsi28/negative-results-for-saes-on-downstream-tasks): Google DeepMind's candid write-up of where SAEs underperformed linear probes.
