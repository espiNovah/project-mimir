### Introduction

In this project you will pick a benign concept, find where GPT-2 small represents it, check that what you found really is that concept, and then steer the model with it while measuring both the effect you wanted and the damage you did along the way. It uses every lesson in this section: hooks and caching, probes and patching, SAEs and Neuronpedia, and contrastive steering with its two-metric sweep.

This is the shape of many first interpretability projects for hackathons and fellowship applications. What makes one good is separating what a feature *responds to* from what the model *uses it for*, comparing against a baseline that should fail, and reporting a dose-response curve instead of a best example. A careful negative result is a perfectly good outcome.

### Before you start

- Create a new repo named `mimir-find-and-steer` with `uv init`, and add `transformer-lens`, `sae-lens`, `scikit-learn`, `matplotlib` and `pytest` with `uv add`. Commit `uv.lock` so others get the same library versions. Keep code in plain Python files (`features.py` for reusable functions; `find.py`, `verify.py`, `sweep.py` for experiments), even if you run them from a notebook.
- Load GPT-2 small as in the lessons, with TransformerLens 4's `TransformerBridge` and `enable_compatibility_mode()`. Old `HookedTransformer` tutorials won't run as written; see the note in Inside a Transformer and the [TransformerLens 4 migration guide](https://transformerlensorg.github.io/TransformerLens/content/migrating_to_v4.html).
- Load the `gpt2-small-res-jb` SAEs from [SAELens](https://github.com/decoderesearch/SAELens) as in the lessons. The [pretrained SAE table](https://decoderesearch.github.io/SAELens/latest/pretrained_saes/) lists valid names, and every feature has a page on [Neuronpedia](https://www.neuronpedia.org/) at `https://www.neuronpedia.org/gpt2-small/<layer>-res-jb/<feature>`.
- Everything runs on a laptop CPU; a free GPU on [Google Colab](https://colab.research.google.com/) or [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) makes sweeps faster. Write results to files as you go, since free sessions disconnect.
- Pick a **benign** concept you can test with word lists and short prompts: formal versus casual, a topic such as food or sports, past versus future tense, or French versus English. Not plain sentiment; the lesson did it.

<div class="lesson-note lesson-note--warning" markdown="1">

#### Not an allowed topic: refusal and safety behavior

Refusal-direction ablation, or any direction whose purpose is removing safety behavior, is out of scope, even on GPT-2 small. Learn the method on concepts where a mistake costs nothing. Raw GPT-2 can produce offensive text, so don't commit offensive samples.

</div>

### Assignment

<div class="lesson-content__panel" markdown="1">

#### Plan and data

1. Write `PLAN.md` before running experiments: the concept, your target word lists, the layer, your hypothesis ("an SAE feature at layer 6 represents formality and steering along it raises the formal-minus-casual logit difference without raising loss on unrelated text by more than 0.1"), your target and side-effect metrics, and what result would count as a null.
1. Write your data by hand in `data/`, with no overlap between the sets:
   - At least 16 **contrastive pairs** that differ in the concept and as little else as possible, as in `steer.py`.
   - At least 30 **held-out sentences** that should activate the concept, 30 that shouldn't, and 10 **near-misses** that share surface features without the concept (for "food," a sentence about a restaurant's parking lot).
   - At least 20 **held-out neutral prompts** for the steering sweep, and a few paragraphs of **unrelated text** for the side-effect loss.
   - Your **target word lists**: at least five single-token words on each side of the concept, checked with `model.to_single_token`.

#### Find candidates

1. Find candidate SAE features as in `sae_steer.py`: encode the last-token activations of both sides of your pairs and rank features by the difference in mean activation. Record the top five and read each one's Neuronpedia page.
1. Build a difference-of-means steering vector from the same pairs, as in `steer.py`. To choose a layer, train probes at several layers with the shuffled-label control, or sweep the layer at a fixed strength, and report why you chose it.

#### Verify one feature

1. Pick one SAE feature and check it the three ways Reading and Checking Features describes:
   - **Top activations.** Run it over about 50,000 tokens of [pile-10k](https://huggingface.co/datasets/NeelNanda/pile-10k), as in `train_sae.py`, and save its top 20 contexts plus 10 contexts each at about 10%, 30% and 50% of its maximum activation.
   - **Held-out activations.** Report its mean activation and the fraction of sentences where it fires, for each of your three held-out groups (concept, non-concept, near-miss).
   - **A causal test.** Do at least one: **ablate** the feature by subtracting its contribution (its activation times its decoder row, `sae.W_dec[feature]`) from the residual stream in a hook, or **patch** its activation from a concept prompt into a matched non-concept prompt. Measure the change in your target metric on held-out prompts, and compare it with ablating three random features that fire about as often.
1. Check that behavior on your held-out prompts survives splicing in the SAE's reconstruction (Judging an SAE). If not, part of the story may live in the error term.

#### Steer and measure

1. Run a steering sweep for both the contrastive vector and the SAE feature direction (unit-length decoder row), each at seven or more strengths including 0 and at least one negative value, on your held-out neutral prompts. At each strength record:
   - The **target metric**: the mean logit difference between your two word lists at the last real token of each prompt, as in Measuring What Steering Costs.
   - The **side-effect metric**: the model's loss on your unrelated text.
   - A **specificity check**: one thing the vector shouldn't change, such as the logit difference for an unrelated concept.
1. Add the baseline from When Steering Is Evidence: random directions with the same norm as each of your vectors, at the same strengths, with at least five seeds. Report your vector's effect against the random vectors' mean and spread.
1. Put uncertainty on the curves: a fixed-seed bootstrap over prompts for the target metric, as in Eval Statistics. Plot strength against target metric and side-effect metric for your vector, the SAE feature and the random baseline, and save it as `sweep.png`. Mark the useful range, where the target rises before the side-effect loss does.
1. Save fixed-seed samples at four strengths (including 0 and one too strong) to `samples/`, as illustration, not evidence. As the Steering lesson found, a narrow feature can shift the logit metric with no visible change in samples, so "the samples look the same" is not a null result: use the logit metric.

#### Write-up

1. Write `REPORT.md`: hypothesis, candidates, the verified feature and its three checks, the sweep, samples, and a "what this showed and what it didn't" table as in Goal Misgeneralization and Scheming. Name at least two alternative explanations (such as "the feature tracks a word in most of my positive pairs") and how you ruled each out, or why you couldn't.
1. Push your project to GitHub with a README that explains what it does, how to reproduce every number with one command, the device you ran on and how long it took, and what you learned.

#### Evidence

Your repository must prove that the code is correct and the results are reproducible:

- A `pytest` suite in `tests/` that runs in CI without downloading GPT-2, by testing your functions on small hand-made tensors:
  - **Steering vector:** difference of means on fixed activations matches a hand-computed value, with shape `[d_model]`.
  - **Hooks:** the add-vector hook keeps shape `[batch, position, d_model]`, adds `coeff * vector` at every position, and is the identity at `coeff` 0. The ablation hook removes exactly activation times decoder row.
  - **Metrics:** logit difference gives a known value on fixed logits, including a right-padded batch with prompts ending at different positions; the normalized patching metric is 0 at corrupt and 1 at clean.
  - **Baselines and statistics:** the random direction matches the vector's norm and repeats with the same seed; the fixed-seed bootstrap returns the same interval twice.
  - Optionally, an integration test that loads GPT-2 and checks the cached activation shape `[1, n_tokens, 768]`, skipped in CI with `pytest.mark.skipif(os.environ.get("CI") == "true", reason="downloads GPT-2")`.
- A GitHub Actions workflow running `ruff check .` and `pytest` on every push, with a passing status badge in your README. On GitHub's Linux runners, `uv sync` installs the CUDA build of PyTorch (several GB). Either turn on `enable-cache: true` in [setup-uv](https://github.com/astral-sh/setup-uv) and expect a slow first run, or pin the CPU build in `pyproject.toml` as [uv's PyTorch guide](https://docs.astral.sh/uv/guides/integration/pytorch/) shows:

  ```toml
  [tool.uv.sources]
  torch = [{ index = "pytorch-cpu" }]

  [[tool.uv.index]]
  name = "pytorch-cpu"
  url = "https://download.pytorch.org/whl/cpu"
  explicit = true
  ```

  The pin applies wherever you `uv sync`, so on Colab or Kaggle install with `pip` to keep their GPU build.
- Seeded, reproducible results: every script sets `torch.manual_seed`, and one command (such as `bash run_all.sh`) reruns every experiment on a CPU or free GPU into `results/`. `uv run make_figures.py` rebuilds every plot and table in `REPORT.md` from the committed `results/` without loading the model.
- The verified feature from the Verify steps: Neuronpedia link and label, your label, the activations, and the causal result against random features.
- `sweep.png` from the Steer steps: target metric (with intervals) and side-effect metric against strength, with the random baseline.
- Fixed-seed samples in `samples/`, and `REPORT.md`.

#### Extra credit

- Repeat the analysis for a second concept, or at two layers, and compare how clean the features are.
- Run the same steps on a second model from the pretrained SAE table, such as a Gemma 2 model with [Gemma Scope](https://arxiv.org/abs/2408.05147) SAEs (accept the model's license on Hugging Face; use a free GPU).
- Enter an interpretability hackathon such as those run by [Apart Research](https://apartresearch.com/), or post your write-up on LessWrong, and link it from your portfolio.

</div>

### Submitting your work

A strong submission separates correlation from causation: what the feature responds to across its whole range, then what changes when you intervene compared with random features, and a sweep plot showing effect and cost against a same-norm baseline.

Be honest about limits: say where the Neuronpedia label and your own disagree, what the SAE's error term might be hiding, and which alternative explanations you couldn't rule out. A finding like "feature 1234 at layer 6 raised the formal-minus-casual logit difference from 0.4 to 2.1 (95% CI 1.7 to 2.5, 24 prompts) at a loss cost of 0.05, while same-norm random directions moved it under 0.2" is a claim someone else can rerun. So is a clear null result.
