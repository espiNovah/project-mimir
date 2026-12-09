### Introduction

Probes told you what a model represents. Patching told you which components cause a behavior. Sparse autoencoders gave you a dictionary of features. This lesson closes the loop: if a concept is a direction in activation space, you can *add* it or *remove* it while the model runs, and watch the behavior change.

That technique, **steering**, changes tone, topic or refusal behavior without any training. It's also one of the strongest kinds of evidence in interpretability, because it's an intervention rather than an observation. And it produced one of the most important safety findings of recent years: in many open chat models, the tendency to refuse harmful requests lives largely in a single direction. This lesson covers how to find steering directions, how to apply and measure them, and what steering tells you about how models represent safety-relevant concepts.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Concepts as directions, and activation addition.
- Building a contrastive steering vector with a TransformerLens hook.
- Measuring a steering vector's effect and its side effects.
- Representation engineering: reading and controlling concepts.
- Refusal as a single direction, and what it means for open-weight models.
- Steering with SAE features.
- When a steering result counts as evidence.

### Concepts as directions

Every technique so far in this section rests on one working assumption, the **linear representation hypothesis**: many concepts a model uses are represented as directions in its activation space. Your probes assumed it when they drew a straight line between classes. SAEs assumed it when they wrote each activation as a sum of decoder directions.

If that's true, there's an obvious experiment. Take the residual stream at some layer, add a multiple of the direction for "happy" to it, and let the model carry on. Every later layer reads the residual stream, so they should all behave as if the text so far were happier. If the model starts writing cheerful text, you've shown the direction is not just correlated with happiness but *used* by the model as happiness. If nothing happens, either the direction is wrong or the model doesn't read it the way you assumed.

Recall from Inside a Transformer that the residual stream is a running sum: each attention layer and MLP adds its output into it. Steering adds one more term to that sum, one you chose yourself. That's why it can work with no training at all.

### Activation addition

The first widely shared demonstration was [Steering GPT-2-XL by adding an activation vector](https://www.lesswrong.com/posts/5spBue2z2tw4JuDCx/steering-gpt-2-xl-by-adding-an-activation-vector) (2023), later written up as the paper [Steering Language Models With Activation Engineering](https://arxiv.org/abs/2308.10248). The method, **activation addition** (ActAdd), is almost embarrassingly simple:

1. Run the model on two short prompts that differ only in the concept you care about, like "Love" and "Hate".
1. Take the residual stream at one layer for each, and subtract: `v = act("Love") - act("Hate")`.
1. On a new prompt, add `c * v` to the residual stream at the same layer, where `c` is a **coefficient** (a strength you choose).

With "Love" minus "Hate", a prompt like "I hate you because" turned into text about love. The same trick steered topic (weddings), language and style.

A single pair of prompts is noisy, though: "Love" and "Hate" also differ in spelling, length and other incidental ways. The standard improvement is to use many **contrastive pairs**, prompts that differ in the concept and as little else as possible, and average the differences. This is often called a **difference-of-means** vector, and the method **contrastive activation addition** (CAA), after [Steering Llama 2 via Contrastive Activation Addition](https://arxiv.org/abs/2312.06681). Averaging cancels the incidental differences and keeps what the pairs have in common.

### Building a contrastive steering vector

Here's the whole method on GPT-2 small, in the TransformerLens hooks you already know. It builds a positive-minus-negative sentiment vector at layer 6 from a few contrastive pairs, then generates from a neutral prompt at several strengths. Run it with `uv add transformer-lens` in a fresh project; it takes a minute or two on a CPU. It loads the model the TransformerLens 4 way, with `TransformerBridge`, as in Inside a Transformer. Raw GPT-2 was trained on unfiltered web text, so its samples can be offensive.

```python
# steer.py: a contrastive steering vector for sentiment in GPT-2 small
from functools import partial

import torch
from transformer_lens.model_bridge import TransformerBridge

torch.set_grad_enabled(False)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)
model.enable_compatibility_mode()                  # the processing SAEs for GPT-2 expect
LAYER = 6
HOOK = f"blocks.{LAYER}.hook_resid_pre"            # residual stream entering layer 6

# Contrastive pairs: same template, opposite sentiment.
pairs = [
    ("I love this movie, it is", "I hate this movie, it is"),
    ("What a wonderful day, I feel", "What a terrible day, I feel"),
    ("The food was delicious and", "The food was disgusting and"),
    ("She was thrilled with the result", "She was furious with the result"),
    ("This is the best thing ever", "This is the worst thing ever"),
    ("I am so happy that", "I am so sad that"),
]


def last_token_act(prompt: str) -> torch.Tensor:
    _, cache = model.run_with_cache(prompt, names_filter=HOOK)
    return cache[HOOK][0, -1]                      # [d_model] at the final token


diffs = torch.stack([last_token_act(p) - last_token_act(n) for p, n in pairs])
steering_vector = diffs.mean(0)                    # difference of means
print(f"vector norm {steering_vector.norm():.1f}")


def add_vector(resid, hook, coeff):
    # resid: [batch, position, d_model]. Add the vector at every position.
    return resid + coeff * steering_vector


prompt = "Yesterday I visited my aunt and"
for coeff in [-4, 0, 4, 8]:
    torch.manual_seed(0)                           # same sampling noise for every strength
    with model.hooks(fwd_hooks=[(HOOK, partial(add_vector, coeff=coeff))]):
        text = model.generate(prompt, max_new_tokens=25, temperature=0.7, verbose=False)
    print(f"\ncoeff {coeff:+}: {text}")
```

`model.hooks(...)` is a context manager: inside the `with` block, every forward pass runs your hook, including each step of `generate`. Outside it, the model is back to normal. The hook returns a modified activation, which replaces the original, the same mechanism you used for patching.

With a positive coefficient the continuations get cheerful; with a negative one they turn gloomy. With a large one, they often turn into gibberish. That last observation matters as much as the first.

<div class="lesson-note lesson-note--tip" markdown="1">

#### Choosing a layer

Steering usually works best in the middle layers. Early layers mostly hold token-level information, so a concept vector there is weak; late layers have little computation left to act on it. Sweeping the layer is cheap: build the vector at each layer and compare the effect at a fixed strength.

</div>

### Measuring what steering costs

Reading a few samples is how you notice an effect. It isn't how you show one. A steering result needs two numbers measured across strengths: one for the **target behavior** and one for the **side effects**. Too strong a vector pushes activations far outside anything the model saw in training, and fluency and capabilities collapse. A vector that makes text 30% more positive while doubling perplexity (a measure of how surprised the model is by ordinary text, computed from its loss) isn't a useful steering vector; it's a lobotomy that happens to say "happy".

Add this to `steer.py`. The target metric is how much the model prefers positive next words over negative ones after neutral prompts. The side-effect metric is the model's ordinary next-token loss on a neutral paragraph that has nothing to do with sentiment.

```python
# Target: logit difference between positive and negative next words.
pos_ids = [model.to_single_token(w) for w in [" good", " great", " happy", " wonderful"]]
neg_ids = [model.to_single_token(w) for w in [" bad", " terrible", " sad", " awful"]]
neutral = ["The weather today is", "My new job is", "The meeting was", "This book is"]
neutral_tokens = model.to_tokens(neutral)          # padded on the right, so read each last token
last = torch.tensor([len(model.to_tokens(p)[0]) - 1 for p in neutral])

# Side effect: loss on text unrelated to sentiment.
side_text = model.to_tokens(
    "The mitochondria is the organelle that produces most of the chemical energy "
    "needed by a cell. It has an inner and an outer membrane, and its own DNA."
)

print(f"\n{'coeff':>6} {'pos-neg logit':>14} {'side loss':>10}")
for coeff in [0, 1, 2, 3, 4, 6, 8]:
    with model.hooks(fwd_hooks=[(HOOK, partial(add_vector, coeff=coeff))]):
        logits = model(neutral_tokens)[torch.arange(len(neutral)), last]
        score = (logits[:, pos_ids].mean(-1) - logits[:, neg_ids].mean(-1)).mean()
        side_loss = model(side_text, return_type="loss")
    print(f"{coeff:>6} {score:>14.2f} {side_loss:>10.3f}")
```

When we ran it, the logit difference climbed from about 1 at strength 0 to about 6 at strength 4 and 8 at strength 8. The side-effect loss barely moved up to strength 2 (2.92 to 2.96), then rose steadily from about strength 3, reaching 4.5 at strength 8. The useful range of coefficients is the stretch before that rise, here roughly 1 to 3. In the project for this section you'll plot exactly these two curves.

For real experiments, use more than four prompts and report uncertainty, as you learned in Eval Statistics. Also measure capability directly where you can, for example accuracy on a small benchmark with and without steering.

### Representation engineering

[Representation Engineering: A Top-Down Approach to AI Transparency](https://arxiv.org/abs/2310.01405) (RepE, 2023) took the same idea and framed it as a research program. Most interpretability work is **bottom-up**: start from neurons, heads and circuits, and build up to behavior. RepE is **top-down**: start from a high-level concept like honesty, power-seeking or harmfulness, and find where it lives in the activations.

RepE has two halves:

- **Representation reading.** Collect activations for stimuli that do and don't involve the concept, and extract a direction, for example with difference of means or with PCA (principal component analysis, which finds the direction of greatest variation) on the differences between pairs. Then use the direction as a detector: project new activations onto it to read off how much of the concept is present. This is a probe without training labels beyond the contrast itself.
- **Representation control.** Add or subtract the direction to change behavior, as you did above.

The paper's most striking results were on honesty: a direction read from honest-versus-dishonest instructions could flag lies in the model's own outputs, and steering along it made the model more truthful on a benchmark of common misconceptions.

The same approach keeps paying off. Anthropic's [persona vectors](https://www.anthropic.com/research/persona-vectors) work (2025) extracted directions for character traits such as sycophancy and the tendency to make things up, used them to **monitor** shifts in a model's personality during deployment and training, and flagged training data likely to push a model toward a bad trait. That's the safety appeal of representation engineering: a cheap, interpretable handle on properties that are hard to measure from outputs alone.

### Refusal is mediated by one direction

[Refusal in Language Models Is Mediated by a Single Direction](https://arxiv.org/abs/2406.11717) (Arditi et al., 2024) applied difference of means to a question that matters for safety. The authors took harmful instructions (which chat models refuse) and harmless instructions (which they answer), and computed the difference of mean activations. Across 13 open chat models of up to 72 billion parameters, that one direction behaved like a switch:

- **Adding** it made models refuse completely harmless requests.
- **Removing** it made models comply with harmful requests they had previously refused, with little loss on standard capability benchmarks.

The authors also showed that the change can be made permanent in the weights, and that some jailbreak suffixes work in part by suppressing this direction. They were also careful to point out that this finding is about models whose weights you can access; it says nothing about extracting harmful content from models served only through an API.

The authors published the result openly, reasoning that the technique was simple enough to be found anyway and that the field needed to understand how shallow this form of safety training is. This lesson doesn't walk through applying it to a chat model. The point to take away is the finding and what follows from it.

### What this means for open weights

The refusal result sharpened a debate that matters for anyone who builds on, releases or regulates open models.

First, **safety fine-tuning on open weights is easy to remove.** If the behavior "refuse harmful requests" is implemented by one direction, anyone with the weights can switch it off cheaply, with no retraining. Fine-tuning on a small harmful dataset had already been shown to do something similar; the refusal direction shows how little of the model the safety behavior actually occupies. Modified models with refusal removed circulate widely on model hubs.

Second, it changes what a responsible release decision has to assume. When a developer evaluates whether an open-weight model is safe to release, the honest question isn't "does the model refuse dangerous requests?" but "what can this model do once someone removes its refusals?" OpenAI, for example, [fine-tuned its gpt-oss models to remove refusals and maximize biology and cybersecurity capability](https://arxiv.org/abs/2508.03153) before releasing them, to estimate the worst case. It also motivates research on **tamper-resistant** safeguards that survive this kind of editing. That framing feeds directly into the Dangerous-Capability Evals lesson later in this path.

Third, the finding has a constructive side. If refusal is a clean direction, it can be **monitored**: a deployment can watch the projection onto it and notice when a jailbreak is pushing it down. And it suggests a research target: safety properties that are spread more deeply through a model, or removed from it entirely (for example, unlearning hazardous knowledge), instead of a single switch sitting on top of capabilities that remain intact.

### Steering with SAE features

An SAE feature's decoder row is a direction in the residual stream too, so you can steer with it. The famous example is **Golden Gate Claude**: Anthropic took a feature for the Golden Gate Bridge from its Scaling Monosemanticity SAE, clamped it to a high value, and released the result for a day. The model brought every conversation around to the bridge, and when asked what it was, described itself as the bridge.

SAE steering is attractive because you get a whole dictionary of candidate directions, each with examples and a label, instead of having to design contrastive prompts for every concept. You can also combine the two approaches: use your contrastive pairs to *find* which SAE features differ most, then steer with those.

```python
# sae_steer.py: find the SAE feature that best separates the pairs, then steer with it
from sae_lens import SAE

sae = SAE.from_pretrained(release="gpt2-small-res-jb", sae_id=HOOK, device=device)
pos_feats = torch.stack([sae.encode(last_token_act(p)) for p, _ in pairs]).mean(0)
neg_feats = torch.stack([sae.encode(last_token_act(n)) for _, n in pairs]).mean(0)
feature = (pos_feats - neg_feats).argmax().item()
print(f"feature {feature}: https://www.neuronpedia.org/gpt2-small/6-res-jb/{feature}")

direction = sae.W_dec[feature] / sae.W_dec[feature].norm()   # unit-length feature direction


def add_feature(resid, hook, coeff):
    return resid + coeff * direction


# Same two metrics as before: sentiment logit difference and side-effect loss.
print(f"\n{'coeff':>6} {'pos-neg logit':>14} {'side loss':>10}")
for coeff in [0, 10, 20, 40, 80]:
    with model.hooks(fwd_hooks=[(HOOK, partial(add_feature, coeff=coeff))]):
        logits = model(neutral_tokens)[torch.arange(len(neutral)), last]
        score = (logits[:, pos_ids].mean(-1) - logits[:, neg_ids].mean(-1)).mean()
        side_loss = model(side_text, return_type="loss")
    print(f"{coeff:>6} {score:>14.2f} {side_loss:>10.3f}")
```

Append this to `steer.py` (it reuses the model, the pairs and the metric code from above) after `uv add sae-lens`. Open the Neuronpedia link before you trust it: the feature that separates six pairs best might be about sentiment, or it might be about something incidental the positive prompts happened to share. When we ran it, the winner was a feature Neuronpedia labels "expressions of relief and happiness": related to positive sentiment, but narrower. Coefficients here are on a unit-length vector, so they're larger than in the contrastive example. A single narrow feature often changes sampled text very little before it tips into gibberish, so don't judge it by reading a couple of generations; the logit metric shows a shift that sampling can hide. In our run the feature raised the logit difference from about 1 to 3.4 at strength 20 with almost no side-effect cost, a weaker effect than the contrastive vector; by strength 80 the target had stopped improving while the side-effect loss nearly doubled.

In practice, SAE features and contrastive vectors each win sometimes. Contrastive vectors capture exactly the contrast you designed, including concepts that a given SAE didn't happen to learn as one feature. SAE features are easier to interpret and to discover, but a single feature can be narrower than the concept you meant.

### When steering is evidence

Steering is an intervention, so it can test causation in a way probes can't. But "I added a vector and the output changed" is not automatically evidence of anything. Hold your own results to these standards:

- **Compare against a random direction of the same norm.** Adding any large vector changes behavior. Your direction should beat random directions by a wide margin on the target metric while costing no more on the side-effect metric.
- **Check specificity.** A "sentiment" vector that also changes topic, or language, isn't a clean sentiment vector. Measure at least one thing it *shouldn't* change.
- **Use held-out prompts.** Build the vector from one set of prompts and evaluate on another, or you may be measuring memorized quirks of your contrastive pairs.
- **Report the dose-response curve,** not your best example. A monotonic effect across strengths is far more convincing than one cherry-picked sample.

These standards are exactly what the Find and Steer a Feature project asks for.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read [Steering Language Models With Activation Engineering](https://arxiv.org/abs/2308.10248) and reproduce one steering vector on a small open model with TransformerLens. This is the paper that introduced activation addition.
   - Read sections 1 to 3 and the examples table. The original [LessWrong post](https://www.lesswrong.com/posts/5spBue2z2tw4JuDCx/steering-gpt-2-xl-by-adding-an-activation-vector) has many more examples and is easier reading.
1. Read [Representation Engineering: A Top-Down Approach to AI Transparency](https://arxiv.org/abs/2310.01405), sections 1 to 3. It frames reading and controlling concepts as a general method.
1. Read [Refusal in Language Models Is Mediated by a Single Direction](https://arxiv.org/abs/2406.11717). Note what this implies for releasing open model weights.
   - Read the abstract, introduction, the method section and the discussion of limitations and ethics. You don't need to reproduce it.
1. Steer, measure and compare.
   - Run `steer.py` and replace sentiment with a concept of your own (for example formal versus casual, or talking about food versus not). Build the vector from at least 8 pairs.
   - Measure your target metric and the side-effect loss at 6 strengths, and plot both against strength.
   - Add a baseline: a random vector with the same norm as yours, at the same strengths. Does your vector beat it?
1. Work through the first part of the [ARENA function vectors and model steering chapter](https://learn.arena.education/chapter1_transformer_interp/12_function_vectors/). It builds steering vectors with nnsight, the library you'll want for models too big for TransformerLens on a laptop.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [Why does adding a vector to the residual stream change everything the model does afterward?](#concepts-as-directions)
- [Why average over many contrastive pairs instead of using a single pair?](#activation-addition)
- [Which two quantities should you measure across steering strengths, and why both?](#measuring-what-steering-costs)
- [What is the difference between representation reading and representation control?](#representation-engineering)
- [What happened when researchers added or removed the refusal direction?](#refusal-is-mediated-by-one-direction)
- [Why does the refusal finding change how open-weight releases should be evaluated?](#what-this-means-for-open-weights)
- [What baseline should every steering result be compared against?](#when-steering-is-evidence)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [nnsight](https://nnsight.net/): a library for interventions on larger models, including remote execution.
- [Golden Gate Claude](https://www.anthropic.com/research/golden-gate-claude): Anthropic's short write-up of steering a production model with one SAE feature.
- [Refusal in LLMs is mediated by a single direction](https://www.lesswrong.com/posts/jGuXSZgv6qfdhMCuJ/refusal-in-llms-is-mediated-by-a-single-direction): the authors' earlier, more informal post, with discussion of the safety implications in the comments.
- [Persona Vectors](https://arxiv.org/abs/2507.21509): the full paper behind Anthropic's persona vectors, on monitoring and controlling character traits.
- [ARENA persona vectors chapter](https://learn.arena.education/chapter4_alignment_science/4_persona_vectors/): hands-on exercises extracting and steering with trait directions.
