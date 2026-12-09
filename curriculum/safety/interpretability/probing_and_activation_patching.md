### Introduction

Interpretability has two basic questions: what information is present in the activations, and which components actually cause a behavior. Linear probes answer the first, and activation patching answers the second. This lesson covers both, and the mistakes that make interpretability results misleading.

In Inside a Transformer you found heads that *look like* induction heads. Here you'll learn to test claims like that properly. These are also the methods behind real safety work: labs train probes on activations to detect things like deception or harmful intent, and use patching to check whether a supposed mechanism is the one the model really uses.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Linear probes and what they can and cannot show.
- Training a probe with scikit-learn on cached activations, with proper controls.
- Activation patching with clean and corrupted prompts and a logit-difference metric.
- Path patching, and the patching helpers built into TransformerLens.
- Direct logit attribution.
- Common pitfalls in interpreting results.

### Linear probes

A **probe** is a small classifier trained to predict some property from a model's activations. You run the model on many inputs, save the residual stream at one layer and position, and train, say, logistic regression to predict a label you know, such as "is this statement true?" or "is the subject plural?" If the probe does much better than chance on held-out data, the information is there, and it's **linearly decodable**: a single direction in the residual stream separates the two classes.

Linear probes are preferred over powerful ones for a reason you know from Overfitting and Baselines. A big enough classifier can extract almost anything from almost any representation, so a deep probe that succeeds tells you more about the probe than about the model. A linear probe asks a sharper question: is this property written along a direction that the model's own components, which mostly read the residual stream with linear maps, could easily use?

The key limit: **a probe shows information is present, not that it is used.** Information can be present by accident. The residual stream at a token always contains that token's embedding, so a probe for "is the word plural?" can succeed at layer 0 just by recognizing the word "dogs." And even when a probe finds a concept the model computed, the model might never read that direction when it produces its output. To show use, you need to intervene, which is what patching does.

### Training a probe

Here's a complete probe on GPT-2 small. The task is grammatical number. In "The keys next to the cabinet", the verb that follows must agree with "keys," not with "cabinet," so the model has a reason to carry the first noun's number to the end of the phrase. We read the residual stream at the *last* token, which is always the second noun, and ask whether a probe can recover the *first* noun's number.

Two controls make the result meaningful. First, the second noun's number is random, so the last token's own embedding gives no clue. Second, we split train and test by first noun, so the probe can't just memorize which noun it saw; it has to find a general "plural" direction.

Everything in this lesson runs on a laptop CPU with GPT-2 small; a free Colab or Kaggle GPU is fine too but not needed. In the project from Inside a Transformer, run `uv add scikit-learn`, then save this as `probe.py`. It takes a couple of minutes, because it runs the model once per sentence at each of five layers.

```python
import random

import torch
from sklearn.linear_model import LogisticRegression
from transformer_lens.model_bridge import TransformerBridge

torch.set_grad_enabled(False)
random.seed(0)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)
model.enable_compatibility_mode()  # standard interpretability weight processing

nouns = [("key", "keys"), ("dog", "dogs"), ("car", "cars"), ("book", "books"),
         ("girl", "girls"), ("boy", "boys"), ("tree", "trees"), ("bird", "birds"),
         ("house", "houses"), ("chair", "chairs"), ("cup", "cups"), ("door", "doors"),
         ("road", "roads"), ("ship", "ships"), ("horse", "horses"), ("bottle", "bottles"),
         ("student", "students"), ("doctor", "doctors"), ("farmer", "farmers"), ("king", "kings")]
places = [("cabinet", "cabinets"), ("table", "tables"), ("wall", "walls"), ("window", "windows"),
          ("garden", "gardens"), ("river", "rivers"), ("box", "boxes"), ("bed", "beds")]

def make_examples(noun_pairs):
    examples = []
    for singular, plural in noun_pairs:
        for label, noun in [(0, singular), (1, plural)]:
            for place in places:
                other = random.choice(place)  # second noun: random number
                examples.append((f"The {noun} next to the {other}", label))
    return examples

def last_token_resid(texts, layer):
    """Residual stream entering `layer`, at the final token of each text."""
    feats = []
    for text in texts:  # one at a time, so no padding to worry about
        _, cache = model.run_with_cache(text, names_filter=f"blocks.{layer}.hook_resid_pre")
        feats.append(cache["resid_pre", layer][0, -1])
    return torch.stack(feats).cpu().numpy()  # scikit-learn needs CPU arrays

train = make_examples(nouns[:14])  # train on 14 nouns
test = make_examples(nouns[14:])  # test on 6 nouns the probe never saw

for layer in [0, 2, 4, 6, 8]:
    X_train = last_token_resid([t for t, _ in train], layer)
    X_test = last_token_resid([t for t, _ in test], layer)
    y_train = [y for _, y in train]
    y_test = [y for _, y in test]
    probe = LogisticRegression(max_iter=2000).fit(X_train, y_train)
    print(f"layer {layer}: test accuracy {probe.score(X_test, y_test):.2f}")
```

`names_filter` tells `run_with_cache` to store only the one activation you need, which saves memory when you loop over hundreds of prompts. At layer 0 the last position holds only the second noun's embedding, so accuracy sits at 50%, which is chance. By layer 2 it's above 95%, and from layer 4 on it's perfect on nouns the probe never saw: attention in the first couple of layers has moved the first noun's number to the end of the phrase.

Add a third control before you believe any probe: **shuffle the training labels** and train again. If the probe still scores well above chance on the test set, something is leaking. A probe that can't fail isn't telling you anything, just like a test that can't fail.

### Activation patching

**Activation patching** (also called causal tracing or interchange intervention) tests whether a component matters for a behavior by swapping its activation between two runs. You need three things:

1. A **clean prompt** where the model shows the behavior. "When John and Mary went to the store, John gave a drink to" should end in " Mary". This is the indirect object identification (IOI) task from the Interpretability in the Wild paper.
1. A **corrupted prompt** that is as similar as possible but changes the answer. Swap which name repeats: "When John and Mary went to the store, Mary gave a drink to" should end in " John". Same length, same tokens, same grammar; only the key fact changed.
1. A **metric** that measures the behavior as a number. The standard choice is the **logit difference**: logit(" Mary") minus logit(" John"). It's positive on the clean prompt and negative on the corrupted one.

Then you run the corrupted prompt, but at one place (say, the residual stream at layer 5, position 10) you paste in the activation from the clean run. If the logit difference swings back toward its clean value, that activation carries information the model needs for this behavior. Doing this for every layer and position gives a map of where the important information lives as it flows through the model.

TransformerLens makes this a few lines of code through **hooks**: functions that run at a hook point during the forward pass and can return a modified activation.

```python
import torch
from transformer_lens import utilities as utils
from transformer_lens.model_bridge import TransformerBridge

torch.set_grad_enabled(False)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)
model.enable_compatibility_mode()  # standard interpretability weight processing

clean = "When John and Mary went to the store, John gave a drink to"
corrupt = "When John and Mary went to the store, Mary gave a drink to"
clean_tokens = model.to_tokens(clean)
corrupt_tokens = model.to_tokens(corrupt)
assert clean_tokens.shape == corrupt_tokens.shape  # patching needs aligned positions

mary = model.to_single_token(" Mary")
john = model.to_single_token(" John")

def logit_diff(logits):
    return (logits[0, -1, mary] - logits[0, -1, john]).item()

clean_logits, clean_cache = model.run_with_cache(clean_tokens)
corrupt_logits = model(corrupt_tokens)
clean_ld, corrupt_ld = logit_diff(clean_logits), logit_diff(corrupt_logits)
print(f"clean {clean_ld:.2f}  corrupt {corrupt_ld:.2f}")

n_pos = clean_tokens.shape[1]
results = torch.zeros(model.cfg.n_layers, n_pos)

for layer in range(model.cfg.n_layers):
    for pos in range(n_pos):
        def patch(resid, hook, pos=pos):
            # Overwrite one position with the clean run's activation.
            resid[:, pos, :] = clean_cache[hook.name][:, pos, :]
            return resid

        patched = model.run_with_hooks(
            corrupt_tokens,
            fwd_hooks=[(utils.get_act_name("resid_pre", layer), patch)],
        )
        # 0 = no effect (still corrupt), 1 = fully restores clean behavior
        results[layer, pos] = (logit_diff(patched) - corrupt_ld) / (clean_ld - corrupt_ld)

labels = model.to_str_tokens(clean_tokens)
labels[0] = "BOS"  # shorter than '<|endoftext|>' in the printout
for layer in range(0, model.cfg.n_layers, 2):
    row = "  ".join(f"{labels[p].strip()}:{results[layer, p]:.1f}" for p in range(n_pos))
    print(f"layer {layer:2}: {row}")
```

The output is a story about information moving. The clean logit difference is about +3.2 and the corrupted one about -3.5. Through layer 6, patching the position of the repeated name (the second " John") restores almost all of the behavior, and no other position matters, because that's the only place the two prompts differ. By layer 10, only the final " to" matters, because some heads in between have moved the answer-relevant information to the last token. The layers where the effect jumps from one position to the other tell you where to look for the heads that do the moving. That's the first step the IOI paper took to find its circuit.

On a laptop CPU it takes about ten seconds, since it's 12 × 15 = 180 short forward passes. TransformerLens also ships ready-made versions in `transformer_lens.patching`, such as `patching.get_act_patch_resid_pre(model, corrupt_tokens, clean_cache, metric)`, and per-head versions. Write the loop yourself once so you know what they do, then use the helpers.

### Choices that change the answer

Patching looks like a clean experiment, but the answer depends on choices you make, and Heimersheim and Nanda's guide in the assignment is mostly about these:

- **Which corruption.** Swapping names (as above) only tests information that differs between the two prompts. Replacing the names with random other names, or adding Gaussian noise to the embeddings, tests something different. Noise in particular can push the model off-distribution and make components look important when they aren't.
- **Which direction.** Patching clean into corrupt (called **denoising**) asks "is this activation enough to restore the behavior?" Patching corrupt into clean (**noising**) asks "is this activation necessary?" A circuit with backup components, where other heads take over when one is broken, can look unimportant under noising and important under denoising.
- **Which metric.** Logit difference is usually better than the probability of the correct answer, because probability saturates: once the model is 99% sure, big internal changes barely move it. Normalize the metric as the code does, so 0 means "no effect" and 1 means "fully restored," and you can compare results across prompts.

Report the choices you made and check that your conclusion holds under at least one alternative. Run many prompt pairs, not one; a single prompt can mislead you through some quirk of its tokens.

### Path patching

Activation patching on a head tells you the head matters, but not *why*. Its output might affect the logits directly, or it might matter only because a later head reads it. **Path patching** separates these by patching an activation only along one route: for example, changing head A's output only as it's seen by head B's keys, while every other component still sees the corrupted value. That's how the IOI paper showed that one group of heads (which it called S-inhibition heads) works by changing *where* the name mover heads attend. Path patching is more fiddly to code, and ARENA's IOI exercises walk you through it.

### Direct logit attribution

Because the final residual stream is a sum of component outputs, you can measure how much each component writes along the "Mary minus John" direction directly, with one forward pass and no patching. This is **direct logit attribution**:

```python
# Continues the patching script, using clean_cache.
direction = model.W_U[:, mary] - model.W_U[:, john]  # [d_model]

# Every head's output at the final position, scaled by the final layer norm.
per_head, labels = clean_cache.stack_head_results(layer=-1, pos_slice=-1, return_labels=True,
                                                  apply_ln=True)
contrib = per_head[:, 0, :] @ direction  # [n_layers * n_heads]

for i in contrib.abs().topk(5).indices:
    print(f"{labels[i]}: {contrib[i]:+.2f}")
```

On GPT-2 small the biggest positive contributors are heads 9.9 and 9.6, which the IOI paper called name mover heads, and heads 10.7 and 11.10 push the other way (the paper calls them negative name movers). This output prints head labels as `L9H9`, meaning layer 9, head 9. Direct logit attribution only measures direct effects: a head in layer 7 that matters by steering a layer-9 head will score near zero here. Use it to find candidates quickly, then confirm with patching.

### Probes as a safety tool

These methods matter beyond understanding GPT-2. Probes are cheap: once trained, a probe is a single dot product on activations the model computes anyway. That makes them attractive as monitors. Researchers have trained linear probes that detect when a model is processing a false statement, when a prompt is a jailbreak attempt, and, in model organisms deliberately trained to behave badly, when the model is about to act on a hidden goal. Discovering Latent Knowledge, in the assignment, goes further and searches for a "truth" direction without any labels at all, using a method called contrast-consistent search (CCS). Treat that result with care: later work, [Challenges with unsupervised LLM knowledge discovery](https://arxiv.org/abs/2312.10029) (Farquhar et al., 2023), showed that CCS often latches onto whatever feature is most salient in the prompts, such as a character's stated opinion, rather than the model's own notion of truth. It's a good example of why a direction needs controls before you trust what it represents.

Everything above still applies, though. A probe that detects "deception" on your test set may be detecting a surface feature of how you wrote the examples, so a monitor built on it can fail quietly on new data. Good practice is the same as with evals: held-out data that differs from training data, controls that should fail, and causal checks that the direction actually drives the behavior. You'll reuse these habits for sparse autoencoder features and steering vectors in the next two lessons.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Work through ARENA's [1.4.1 Indirect Object Identification](https://learn.arena.education/chapter1_transformer_interp/21_ioi/) exercises. (ARENA's material now lives at learn.arena.education; the [ARENA repository](https://github.com/callummcdougall/ARENA_3.0) still holds the notebooks.)
   - Do the sections on logit attribution, activation patching and path patching. This is where you'll practice everything in this lesson on a real circuit.
1. Read [How to use and interpret activation patching](https://arxiv.org/abs/2404.15255) (Heimersheim and Nanda).
   - Read sections on noising versus denoising and on metrics carefully; they explain the choices in this lesson in more depth.
1. Read [Discovering Latent Knowledge in Language Models Without Supervision](https://arxiv.org/abs/2212.03827) and train a simple linear probe for true and false statements on a small model.
   - The paper's method is unsupervised: it finds a direction without true/false labels. The exercise below deliberately pairs it with the simpler *supervised* version, a probe trained on labels you wrote, so you have a baseline to compare the paper's approach against.
   - Write 20 or more short true and false statements yourself (for example "Paris is in France." and "Paris is in Japan."), cache the last-token residual stream at several layers, and train a logistic-regression probe as in this lesson. Hold out statements about topics the probe never saw, and run the shuffled-label control. Report the best layer and its held-out accuracy.
   - Optional: ARENA's [1.3.1 Linear Probes](https://learn.arena.education/chapter1_transformer_interp/11_probing/) does this at a larger scale and is worth doing if you have a free GPU.
1. Practice: patch the induction heads.
   - Take the repeated-random-tokens setup from Inside a Transformer. As the corrupted input, use a sequence whose second half is *different* random tokens. Patch the output of each head (hook name `utils.get_act_name("z", layer)`, which has a head dimension) from the clean run into the corrupted run, and measure the loss on the second half.
   - Do the heads with the highest induction scores also have the biggest patching effect? Write a short paragraph on any head where the two disagree.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [Why does a successful probe show that information is present but not that the model uses it?](#linear-probes)
- [What controls stop a probe from succeeding for the wrong reason?](#training-a-probe)
- [What are the clean prompt, the corrupted prompt and the metric in activation patching?](#activation-patching)
- [How do noising and denoising differ, and why might they disagree?](#choices-that-change-the-answer)
- [What does path patching tell you that ordinary activation patching does not?](#path-patching)
- [What does direct logit attribution miss?](#direct-logit-attribution)
- [Why are probes attractive as safety monitors, and how can they fail?](#probes-as-a-safety-tool)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Interpretability in the Wild](https://arxiv.org/abs/2211.00593): the indirect object identification circuit paper.
