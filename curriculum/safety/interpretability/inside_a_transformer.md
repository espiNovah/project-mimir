### Introduction

In Building a Tiny GPT you wrote a transformer from scratch, trained it, and watched the loss go down. You know every line of its code. But knowing the code is not the same as knowing what the trained model *does*. The code says "multiply by these weights"; it says nothing about what those millions of learned numbers have come to mean.

**Mechanistic interpretability** (often shortened to "mech interp") is the field that tries to reverse-engineer trained networks into algorithms a human can understand, much as you might decompile a program. For AI safety this matters because behavior tests only tell you what a model did on the inputs you tried. If we could read the computation itself, we could spot a model that is planning something its outputs don't show.

This lesson gives you the way of looking at a transformer that most interpretability work uses, the residual-stream view, and walks through the best-understood circuit in language models: the induction head. You'll find one yourself in GPT-2 small, using TransformerLens, the library most interpretability research starts from.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- The residual stream as a shared communication channel.
- Attention heads as read and write operations, split into QK and OV circuits.
- Loading a model and caching activations with TransformerLens.
- Reading the residual stream with the logit lens.
- Induction heads as a worked example of a circuit.
- How to detect induction heads with repeated random tokens.

### The residual stream

Look back at the block you wrote in Building a Tiny GPT:

```python
x = x + self.sa(self.ln1(x))
x = x + self.ffwd(self.ln2(x))
```

You met these `x = x + ...` lines as residual connections, a trick that keeps gradients flowing. Interpretability researchers read them differently. Follow `x` through the whole model and you'll see that nothing ever *replaces* it. The token embedding and position embedding are added to start it off, every attention layer adds its output, every MLP adds its output, and at the end the final layer norm and the unembedding matrix turn it into logits. The running sum `x` is called the **residual stream**.

That gives a useful picture. The residual stream is a shared channel, a bit like a whiteboard that every component can read from and write to. Each attention layer and MLP reads the current contents (through its layer norm and input weights), computes something, and writes the result back by adding it. Because writes are additions, the final residual stream is literally the sum of every component's output:

```text
final_resid = embed + pos_embed + attn_0 + mlp_0 + attn_1 + mlp_1 + ... + attn_11 + mlp_11
```

This is why interpretability is possible at all. If the output is a sum, you can ask how much each term contributed to a particular prediction. You'll do exactly that, with a technique called logit attribution, in the next lesson.

Two consequences are worth holding on to. First, the residual stream has a fixed width, `d_model`, which is 768 numbers per token in GPT-2 small. Every component shares that space, so information is stored as **directions** in it, not as individual numbers, and components that never talk to each other can use different directions without interfering. Second, a layer can only use what earlier layers have written. Layer 0 at the last position knows only that token's own embedding; anything it learns about earlier tokens has to be carried there by attention.

### Attention heads as read and write operations

In the residual-stream view, each attention head is an independent component that does two separate jobs. It's worth separating them because they're learned by different weight matrices.

- **The QK circuit decides where to look.** The query weights `W_Q` and key weights `W_K` together produce the attention pattern: for each destination token, a probability distribution over earlier source tokens. In your tiny GPT, this is the `softmax(q @ k.T / sqrt(d_k))` line.
- **The OV circuit decides what to move.** The value weights `W_V` and output weights `W_O` together decide what information gets copied from a source token and how it is written into the destination token's residual stream.

A head's output is "take the attention pattern from QK, and use it to mix OV-transformed copies of earlier tokens." The QK circuit is about *which* tokens; the OV circuit is about *what* gets carried. A head might attend to the previous token (a QK job) and copy that token's identity (an OV job), and the two can be studied separately.

The multi-head attention you wrote concatenated the heads and then applied one projection, `self.proj`. Mathematically that's the same as giving each head its own slice of the output matrix and adding each head's output into the residual stream separately. A Mathematical Framework for Transformer Circuits, the first reading in the assignment, makes this point carefully, and it's why we can talk about "head 5.1" (layer 5, head 1) as a component with its own job. GPT-2 small has 12 layers of 12 heads, so 144 heads in total, and researchers have found recognizable jobs for many of them: heads that attend to the previous token, heads that attend to the first token when they have nothing useful to do, heads that copy names, and the induction heads you'll meet below.

A **circuit** is a subset of components (heads, MLP layers, or parts of them) and the paths between them that together implement one behavior. Finding circuits is the main goal of mech interp.

### TransformerLens basics

[TransformerLens](https://github.com/TransformerLensOrg/TransformerLens) wraps open models from Hugging Face (GPT-2, Pythia, Gemma, Llama and many more) in one standard interface, `TransformerBridge`, and puts a named **hook point** on every interesting activation. A hook point is a place where you can read or overwrite an activation as the model runs. The most useful entry point is `run_with_cache`, which runs the model and stores every activation in a dictionary-like `ActivationCache`.

<div class="lesson-note lesson-note--warning" markdown="1">

#### Old tutorials use HookedTransformer

TransformerLens 4.0 removed the older `HookedTransformer` class that most papers, blog posts and older notebooks use. If you see `HookedTransformer.from_pretrained("gpt2-small")`, the modern equivalent is the two lines in the example below: `TransformerBridge.boot_transformers(...)` followed by `enable_compatibility_mode()`. The second call applies the same weight processing `HookedTransformer` did (folding layer norm weights into the next layer, among other things), so numbers like logit-lens results match older write-ups. Hook names, `run_with_cache` and `run_with_hooks` work the same way. See the [migration guide](https://transformerlensorg.github.io/TransformerLens/content/migrating_to_v4.html) for details.

</div>

GPT-2 small (124 million parameters) runs fine on a laptop CPU. A free [Colab](https://colab.research.google.com/) or Kaggle GPU is faster, but you don't need one for this lesson; the examples use the GPU when one is available and fall back to the CPU otherwise. Set up a project:

```bash
uv init inside-gpt2
cd inside-gpt2
uv add transformer-lens
```

Then put this in `explore.py` and run it with `uv run explore.py`. The first run downloads about 550 MB of weights from Hugging Face.

```python
import torch
from transformer_lens.model_bridge import TransformerBridge

torch.set_grad_enabled(False)  # we only run the model, never train it

device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)
model.enable_compatibility_mode()  # standard interpretability weight processing
print(model.cfg.n_layers, model.cfg.n_heads, model.cfg.d_model)  # 12 12 768

prompt = "The Colosseum is in the city of"
print(model.to_str_tokens(prompt))  # ['<|endoftext|>', 'The', ' Col', ...]

logits, cache = model.run_with_cache(prompt)
print(logits.shape)  # [batch, position, vocab] = [1, 11, 50257]
next_token = logits[0, -1].argmax()
print(repr(model.to_string(next_token)))  # ' Rome'

# Activations are looked up by (name, layer).
resid = cache["resid_post", 5]  # residual stream after block 5
print(resid.shape)  # [1, 11, 768]
pattern = cache["pattern", 0]  # layer 0 attention patterns
print(pattern.shape)  # [batch, head, query_pos, key_pos] = [1, 12, 11, 11]

# Weights are stacked per layer and per head.
print(model.W_Q.shape)  # [n_layers, n_heads, d_model, d_head] = [12, 12, 768, 64]
print(model.W_O.shape)  # [12, 12, 64, 768]
```

A few things to notice. The model correctly predicts " Rome". TransformerLens adds a beginning-of-sequence token, `<|endoftext|>`, to the front of every string prompt by default, which is why the token list starts with it. `cache["pattern", 0]` is shorthand for the full hook name `blocks.0.attn.hook_pattern`; print `list(cache.keys())[:20]` to see the real names. The weight shapes show the per-head view directly: `W_Q` has a separate `768 x 64` matrix for each of the 144 heads.

### Reading the residual stream with the logit lens

If the final residual stream becomes logits through the final layer norm and the unembedding, you can apply those same two steps to the residual stream *after any layer* and see what the model would predict if it stopped there. This trick is called the **logit lens**. It's crude, because middle layers weren't trained to be read this way, but it shows the prediction forming:

```python
# Continues explore.py. Stack the residual stream after every layer and
# apply the final layer norm, so each row is ready for the unembedding.
resids, labels = cache.accumulated_resid(apply_ln=True, return_labels=True)
layer_logits = resids[:, 0, -1, :] @ model.W_U + model.b_U  # [n_points, vocab], last position

rome = model.to_single_token(" Rome")
for label, row in zip(labels, layer_logits):
    rank = (row > row[rome]).sum().item()  # how many tokens beat " Rome"
    print(f"{label:>12}  top={model.to_string(row.argmax())!r:12}  rank of Rome={rank}")
```

On GPT-2 small, " Rome" starts tens of thousands of places down the ranking, climbs steadily through the middle layers, and becomes the top prediction around layer 9. You're watching middle and later components write "Rome" into the residual stream. That's a hint about *where* to look, not proof of *how*; the next lesson's causal methods give the proof.

### Induction heads

Here's the most famous circuit in language models. Suppose a text contains "Mr Dursley ... Mr Dursley" or a variable name that appears twice. Once a model has seen `A B` earlier in the context, then sees `A` again, a good guess for the next token is `B`. This is in-context copying, and transformers learn a specific two-head mechanism for it:

1. A **previous-token head** in an earlier layer attends from each token to the token just before it and copies that token's identity into the residual stream. After it runs, the residual stream at `B` contains the information "the token before me was `A`."
1. An **induction head** in a later layer, sitting at the second `A`, uses its QK circuit to search for earlier positions whose residual stream says "the token before me was `A`." That's the position of `B`. Its OV circuit then copies `B`'s identity forward, raising the logit for `B`.

The induction head's query comes from the current token, but its key depends on information that the previous-token head moved. That dependency between heads in different layers is called **K-composition**, and it's the reason induction needs at least two layers. A one-layer attention-only model cannot do it.

Anthropic's paper In-context Learning and Induction Heads found that these heads form abruptly during training, in a "phase change" that coincides with a visible bump in the loss curve and a jump in the model's ability to use earlier context. They argue induction heads are responsible for much of in-context learning in small models. Induction is a good first circuit because you can describe the algorithm in one sentence, and you can test for it cleanly.

### Detecting induction heads

A clean test needs text where only induction can help. Random tokens are perfect: the model can't predict the first copy of a random sequence, but if the sequence repeats, an induction head can predict every token of the second copy. So you build `[BOS] r1 r2 ... r50 r1 r2 ... r50` and check two things: does the loss drop on the second half, and which heads attend from each token in the second half to the token right after its earlier copy?

```python
import torch
from transformer_lens.model_bridge import TransformerBridge

torch.set_grad_enabled(False)
torch.manual_seed(0)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = TransformerBridge.boot_transformers("openai-community/gpt2", device=device)
model.enable_compatibility_mode()  # standard interpretability weight processing

seq_len = 50
bos = torch.tensor([[model.tokenizer.bos_token_id]])
rand = torch.randint(1000, 10000, (1, seq_len))  # random ordinary tokens
tokens = torch.cat([bos, rand, rand], dim=1).to(device)  # shape [1, 1 + 2 * seq_len]

# Per-token loss: high on the first copy, low on the second if induction works.
loss = model(tokens, return_type="loss", loss_per_token=True)[0]
print(f"first half loss:  {loss[:seq_len].mean():.2f}")
print(f"second half loss: {loss[seq_len:].mean():.2f}")

_, cache = model.run_with_cache(tokens, remove_batch_dim=True)

# A token at position q in the second copy first appeared at q - seq_len.
# The token that followed it sits at q - seq_len + 1: that's where an
# induction head should attend.
q = torch.arange(seq_len + 1, 2 * seq_len + 1)
k = q - seq_len + 1

scores = torch.zeros(model.cfg.n_layers, model.cfg.n_heads)
for layer in range(model.cfg.n_layers):
    pattern = cache["pattern", layer]  # [head, query_pos, key_pos]
    scores[layer] = pattern[:, q, k].mean(dim=-1).cpu()  # average attention on the induction stripe

for idx in scores.flatten().topk(5).indices:
    layer, head = divmod(idx.item(), model.cfg.n_heads)
    print(f"head {layer}.{head}: induction score {scores[layer, head]:.2f}")
```

On GPT-2 small, the average loss drops from around 12 on the first copy (no better than guessing) to well under 1 on the second, and a handful of heads in layers 5 to 7 put more than 90% of their attention on the induction stripe. Heads 6.9, 5.1, 5.5 and 7.10 top the list. Try the same with `seq_len = 10` and with a different seed; a real mechanism should survive both.

<div class="lesson-note lesson-note--tip" markdown="1">

#### Look at the attention pattern too

A score is a summary, so look at the picture before you trust it. Plot `cache["pattern", 5][1]` (head 5.1) with `matplotlib.pyplot.imshow` from the Working with Data lessons. An induction head shows a bright diagonal stripe that starts halfway down, offset from the main diagonal by `seq_len - 1`. A previous-token head shows a stripe right below the main diagonal; see if you can find one in layer 4.

</div>

### What this does and doesn't show

You've shown that some heads attend in the induction pattern and that the model predicts repeated random tokens well. You have *not* yet shown that those heads cause the good predictions. A head could attend in the right places while its output gets ignored, or some other component could be doing the real work. Interpretability results are full of claims that turned out to be correlation, so keep two questions separate: what does a component *look like* it's doing, and what happens to the behavior when you change it? The next lesson, Probing and Activation Patching, gives you the tools to answer the second question.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read [A Mathematical Framework for Transformer Circuits](https://transformer-circuits.pub/2021/framework/index.html), up to and including the section on induction heads. Expect to read it slowly.
   - This is where the residual-stream view, QK and OV circuits, and K-composition come from. Skip the tensor-product notation on a first pass if it slows you down; the diagrams carry the argument.
1. Work through ARENA sections [1.1 Transformers from Scratch](https://learn.arena.education/chapter1_transformer_interp/01_transformers/) and [1.2 Intro to Mechanistic Interpretability](https://learn.arena.education/chapter1_transformer_interp/02_intro_mech_interp/). ARENA's material now lives at learn.arena.education; the [ARENA repository](https://github.com/callummcdougall/ARENA_3.0) still holds the notebooks.
   - 1.1 will feel familiar after Building a Tiny GPT; move quickly through it, but do the part that loads GPT-2 weights into your own implementation.
   - 1.2 is the core of this lesson. Do every exercise up to and including the induction-head sections. Each page links a Colab notebook.
1. Practice: find the heads yourself.
   - Run the detection script in this lesson. Then extend it to compute a **previous-token score** for every head (average attention from position `i` to `i - 1`) and list the top three heads.
   - Plot the attention patterns of your top previous-token head and top induction head on the repeated sequence, and check that they look the way the lesson describes.
   - Run the induction script on a two-layer attention-only model, loaded with `TransformerBridge.boot_tl_legacy("NeelNanda/Attn_Only_2L512W_C4_Code")` instead of GPT-2. It has 2 layers of 8 heads, and the script reads sizes from `model.cfg`, so nothing else changes. Write three sentences on how its induction heads compare with GPT-2 small's.
1. Follow Neel Nanda's [Concrete Steps to Get Started in Transformer Mechanistic Interpretability](https://www.neelnanda.io/mechanistic-interpretability/getting-started) and bookmark the glossary.
   - You'll keep returning to the glossary throughout this section.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [Why can the final logits be written as a sum of contributions from every component?](#the-residual-stream)
- [What is the difference between a head's QK circuit and its OV circuit?](#attention-heads-as-read-and-write-operations)
- [What does run_with_cache return, and how do you read the attention pattern of layer 3?](#transformerlens-basics)
- [What does the logit lens do, and why is it only a hint?](#reading-the-residual-stream-with-the-logit-lens)
- [How do a previous-token head and an induction head work together to complete A B ... A?](#induction-heads)
- [Why are repeated random tokens a good test for induction heads?](#detecting-induction-heads)
- [Why doesn't a strong induction score prove that a head causes the model's predictions?](#what-this-does-and-doesn-t-show)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens): the library's docs and demos.
- [In-context Learning and Induction Heads](https://transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html): the follow-up paper on induction heads.
- [The TransformerLens Main Demo](https://transformerlensorg.github.io/TransformerLens/generated/demos/Main_Demo.html) tours hooks, caching and the library's helper functions in one notebook.
