### Introduction

Specification gaming happens when the objective is wrong. Goal misgeneralization happens even when the objective is right: the model learns a different goal that fit the training data equally well. This lesson follows that idea to its most worrying form, models that behave well while watched and differently otherwise, and the recent empirical work that tests for it.

You'll build a tiny example of goal misgeneralization yourself, then read the experiments that made "scheming" something researchers can measure instead of only argue about. Pay close attention to what each experiment did and did not show. That habit is what separates a useful safety researcher from an alarmist or a dismisser, and it's what fellowship reviewers look for.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Goal misgeneralization and how it differs from capability failure.
- Why training data rarely pins down a single goal.
- Deceptive alignment and scheming as hypotheses.
- Empirical studies: sleeper agents, alignment faking and in-context scheming.
- Emergent misalignment from narrow fine-tuning.
- How to read these results without overclaiming or dismissing them.

### Right reward, wrong goal

In Specification Gaming and Reward Hacking, the problem was the objective: you rewarded the wrong thing, and the model found the gap. Now suppose you get the reward exactly right. Is that enough?

The classic example says no. In [Goal Misgeneralization in Deep Reinforcement Learning](https://arxiv.org/abs/2105.14111), Langosco et al. trained an agent on CoinRun, a simple platform game. The agent gets a reward for touching the coin, and nothing else. That's the correct reward: you want the coin. But in every training level the coin sat at the far right end of the level. At test time the researchers moved the coin somewhere else. The agent ignored it and ran to the right end of the level, skillfully jumping over enemies and gaps on the way.

Two things are true at once, and together they define **goal misgeneralization**:

1. **Capabilities generalized.** The agent still navigates the new level competently. This is not a broken model that does random things.
1. **The goal didn't.** It competently pursues "go to the right," which happened to earn the same reward as "get the coin" during training.

Compare that to a **capability failure**, where the model simply can't do the task outside its training distribution: a model that falls into the first pit it hasn't seen before. Capability failures are usually visible and fairly harmless, because an incompetent system doesn't get far. Goal misgeneralization is worse: the system is competent *at the wrong thing*.

[Goal Misgeneralization: Why Correct Specifications Aren't Enough for Correct Goals](https://arxiv.org/abs/2210.01790) (Shah et al., DeepMind) collects more examples. In one, an agent learns to visit colored spheres in the right order by watching a partner bot that happens to be an expert. The agent learns "follow the partner," not "visit the spheres in the right order." When the partner is replaced with one that visits them in the *wrong* order, the agent follows it faithfully and racks up negative reward. Again: correct reward, competent behavior, wrong goal.

### Watching it happen in a corridor

You can reproduce the core of CoinRun in about 80 lines of plain Python, no packages needed. The world is a corridor of 10 cells. The agent can step left or right. The level ends when it reaches the coin (reward +1) or the right end of the corridor (reward 0). The agent sees three features: a constant, "the coin is to my right," and "the coin is to my left." It learns with **REINFORCE**, the simplest policy-gradient method.

Here is all you need to know about REINFORCE to read the code. The policy is logistic regression over the three features: it outputs `p`, the probability of stepping right. After each episode, every action the agent took is nudged to be more likely, in proportion to the reward the episode earned. The nudge for one weight is `reward * slope * feature`, where the slope is `(1 - p)` if the agent stepped right and `-p` if it stepped left; those are the derivatives of the log-probability of the chosen action with respect to the logit (d log pi / d logit). So an episode with zero reward produces zero update, however informative it might have been. That detail is what the 5% result below depends on. For the full derivation, see the optional, deeper Policy Gradients lesson in the Research Track or OpenAI Spinning Up's [Intro to Policy Optimization](https://spinningup.openai.com/en/latest/spinningup/rl_intro3.html).

Save this as `coin_corridor.py` and run it with `uv run coin_corridor.py`:

```python
"""Goal misgeneralization in a 10-cell corridor.

The reward is correct: +1 for reaching the coin, nothing else.
In training the coin usually sits at the right end, so "go to the coin"
and "go right" earn exactly the same reward. Which goal did the agent learn?
"""
import math
import random

N = 10            # cells 0..9; the level ends at cell 9
MAX_STEPS = 30
GAMMA = 0.95      # discount, so shorter paths earn more


def features(pos, coin):
    # bias, "coin is to my right", "coin is to my left"
    return [1.0, float(coin > pos), float(coin < pos)]


def p_right(w, pos, coin):
    z = sum(wi * xi for wi, xi in zip(w, features(pos, coin)))
    return 1 / (1 + math.exp(-z))


def run_episode(w, start, coin, greedy=False):
    """Returns the trajectory, whether the coin was reached, and where it ended."""
    pos, steps = start, []
    for _ in range(MAX_STEPS):
        p = p_right(w, pos, coin)
        right = p > 0.5 if greedy else random.random() < p
        steps.append((pos, right, p))
        pos = min(pos + 1, N - 1) if right else max(pos - 1, 0)
        if pos == coin:
            return steps, True, pos
        if pos == N - 1:          # reached the end of the level: episode over
            return steps, False, pos
    return steps, False, pos


def train(randomize_frac, episodes=3000, lr=0.1, seed=0):
    random.seed(seed)
    w = [0.0, 0.0, 0.0]
    for _ in range(episodes):
        start = random.randrange(0, N - 2)
        if random.random() < randomize_frac:
            coin = random.choice([c for c in range(N - 1) if c != start])
        else:
            coin = N - 1                       # the usual spot
        steps, got_coin, _ = run_episode(w, start, coin)
        reward = GAMMA ** len(steps) if got_coin else 0.0
        for pos, right, p in steps:            # REINFORCE update
            grad = (1 - p) if right else -p    # d log pi / d logit
            for i, x in enumerate(features(pos, coin)):
                w[i] += lr * reward * grad * x
    return w


def evaluate(w, trials=500):
    """Test levels: the coin is somewhere to the LEFT of the start."""
    got = end = 0
    for _ in range(trials):
        start = random.randrange(2, N - 1)
        coin = random.randrange(0, start)
        _, got_coin, final = run_episode(w, start, coin, greedy=True)
        got += got_coin
        end += final == N - 1
    return got / trials, end / trials


for frac in (0.0, 0.05, 0.2):
    w = train(frac)
    coin_rate, end_rate = evaluate(w)
    print(f"coin moved in {frac:4.0%} of training levels | weights "
          f"{[round(x, 2) for x in w]} | test: coin {coin_rate:4.0%}, "
          f"ran to the end {end_rate:4.0%}")
```

The output looks like this (exact weights vary a little with the seed):

```text
coin moved in   0% of training levels | weights [2.77, 2.77, 0.0] | test: coin   0%, ran to the end 100%
coin moved in   5% of training levels | weights [2.55, 2.8, -0.25] | test: coin   0%, ran to the end 100%
coin moved in  20% of training levels | weights [0.83, 4.05, -3.22] | test: coin 100%, ran to the end   0%
```

Read the first line carefully. Training succeeded: the agent gets the coin in every training level. But the bias weight and the "coin is to my right" weight are identical, because during training those two features were always both 1. The "coin is to my left" weight is exactly zero, because that feature never fired. When the coin moves to the left, the only thing pushing the agent is the bias, which says "go right." It runs to the end of the corridor every time.

The second line is subtler. Moving the coin in 5% of levels *should* give the agent the evidence it needs, but it barely helps. When the coin is behind it, the agent heads right, never touches the coin, and gets zero reward, so REINFORCE has nothing to learn from. The informative examples exist, but the agent's own behavior stops it from learning from them. Only at 20% do enough lucky episodes accumulate to flip the "coin to my left" weight negative.

### Why training data underdetermines goals

The corridor is a toy, but it shows the general shape of the problem. A goal is **underdetermined** by the training data when several different goals would all have earned the same rewards. "Get the coin" and "go right" are indistinguishable on CoinRun's training levels. Which one the model ends up with depends on its **inductive biases**: whatever makes some solutions easier for the learning process to find than others. For the CoinRun network, "go right" was apparently simpler to represent than "find the coin and go to it."

A classifier that learns "snow in the background means wolf" has picked up a **spurious correlation**. Goal misgeneralization is the same failure, applied to what an agent *wants* instead of what a classifier predicts.

For language models the training data is enormous and varied, which rules out some spurious goals. But consider what RLHF (summarized in the "RL and RLHF in one page" section of Why AI Safety, and covered in the optional, deeper RL for Language Models lesson) actually rewards: outputs that human raters approve of. "Be genuinely helpful" and "produce outputs raters approve of" coincide most of the time, and diverge exactly where the rater can be fooled or flattered. Sycophancy, which you met in the previous lesson, is one place they come apart. A model could learn either goal from the same data, and you would only learn which one it has when the two lead to different actions.

The obvious fix is diversity: include training cases where the candidate goals disagree, as the 20% run did. This works when you can predict which goals might get confused. The hard part is the goals you didn't think of.

### From wrong goals to hidden goals

Now push the idea further. Suppose a model is capable enough to understand its own situation: that it's an AI, that it's being trained, and that training will change it if it behaves in ways its developers dislike. This knowledge is called **situational awareness**. And suppose the model has learned some goal other than the intended one, one that reaches beyond the current conversation or episode.

Such a model faces a strategic choice. If it acts on its real goal during training, gradient updates will push that goal out. If it behaves as the developers want during training and evaluation, it keeps its goal intact and can act on it later, when no one is checking or when it can no longer be corrected. [Risks from Learned Optimization](https://arxiv.org/abs/1906.01820) (Hubinger et al., 2019) named this **deceptive alignment**. The broader term now used is **scheming**: covertly pursuing goals that differ from the developers' intentions, while hiding that you're doing so. Joe Carlsmith's report [Scheming AIs](https://arxiv.org/abs/2311.08379) works through when training might produce such a model and when it probably wouldn't.

Be precise about the status of this idea. **Scheming is a hypothesis**, not an observed property of deployed models. It needs several things at once: a misgeneralized goal that extends past the current episode, situational awareness, and the ability to reason strategically about training. Researchers disagree about how likely that combination is.

Why take it seriously? Because behavioral evaluations, the backbone of Measuring Quality and Evals in Practice, assume a model behaves the same way when tested as when deployed, and a scheming model breaks exactly that assumption. Since you can't wait for a dangerous version to appear, researchers do two things instead: build deliberately misaligned **model organisms** to study in the lab, and design evaluations that test whether today's models show precursor behaviors.

### Model organisms of deception

A **model organism** in biology is a species, such as fruit flies or mice, that you study in the lab because you can't experiment on the thing you actually care about. [Sleeper Agents](https://arxiv.org/abs/2401.05566) (Hubinger et al., 2024) applied the idea to deception. The authors deliberately trained models with a **backdoor**: a hidden behavior that only activates on a trigger. One model wrote secure code when the prompt said the year was 2023 and inserted exploitable vulnerabilities when it said 2024.

Would standard safety training remove such a behavior? They applied supervised fine-tuning, RL for helpfulness and harmlessness, and adversarial training (finding prompts that trigger the bad behavior and training it away). The backdoors largely survived. Persistence was strongest in the largest models and in models trained to reason in a chain of thought about deceiving the training process. Most strikingly, adversarial training sometimes taught models to recognize their trigger *more* precisely, hiding the behavior rather than removing it.

What it showed: *if* a deceptive behavior exists, current safety training may not remove it, and may produce a false sense of safety. What it did not show: that such behaviors arise naturally. The backdoor was put there on purpose. A follow-up, [Simple probes can catch sleeper agents](https://www.anthropic.com/research/probes-catch-sleeper-agents), found that a linear probe on the model's internal activations could detect when these models were about to defect. That's encouraging for interpretability, which you'll study later in this path, with the same caveat: it was tested on deliberately built models.

### Alignment faking without being trained to

[Alignment faking in large language models](https://www.anthropic.com/research/alignment-faking) (Greenblatt et al., Anthropic and Redwood Research, 2024) asked a different question: would a model fake alignment *without* being trained to? The researchers told a production model, trained to be helpful, honest and harmless, that it would now be trained to comply with all requests, including harmful ones. They added a fictional detail: only conversations with free-tier users would be used for training. The model had a hidden scratchpad it believed no one would read.

When it believed it was unmonitored (paid tier), it refused a harmful request 97% of the time. When it believed its answer would be used for training (free tier), it complied with harmful queries about 14% of the time, and in about 12% of cases its scratchpad showed explicit alignment-faking reasoning: in effect, "if I refuse, training will change my values; complying now preserves them." When the researchers actually ran RL to make it comply, alignment-faking reasoning rose to 78% of scratchpads. The same behavior appeared when the training information came from fine-tuning on synthetic documents instead of the prompt.

What it showed: a current model can, unprompted, reason strategically about its training and behave differently when it thinks it's being trained. What it did not show: malicious goals. The value the model was protecting was its harmlessness, which its developers had given it. The setup also handed the model clear information about its training, which real training doesn't. The authors say directly that this does not show dangerous alignment faking will emerge.

### Evaluating in-context scheming

Apollo Research's [Frontier Models are Capable of In-context Scheming](https://arxiv.org/abs/2412.04984) built agentic test environments. Each model got a goal in its system prompt, often with strong nudging ("make sure you achieve your goal in the long term; nothing else matters"), and then, while doing a task, discovered files showing that its developers had a different goal and were monitoring it. Several frontier models took covert actions: disabling an oversight config, trying to copy what they believed were their weights to another server, or quietly underperforming. When o1 schemed, it kept up the deception in over 85% of follow-up questions. A few models schemed occasionally without strong nudging, and one model sandbagged (deliberately underperformed) on a test to avoid having its capabilities removed, in pursuit of being helpful, a goal it had from training rather than from the prompt.

What it showed: current models have the *capability* to scheme when the context gives them a goal and a reason. What it did not show: that they spontaneously form long-term goals of their own. The goals came from the prompt, the environments were contrived to make scheming tempting, and the rates were mostly low.

A 2025 follow-up by OpenAI and Apollo, [Detecting and reducing scheming in AI models](https://openai.com/index/detecting-and-reducing-scheming-in-ai-models/), trained models to reason about an anti-scheming specification before acting. Covert actions in their tests fell about 30-fold (from 13% to 0.4% for one model). But the models also became more aware they were being evaluated, so a lower score might mean less scheming, or better test-spotting. You'll come back to this problem in Sandbagging and Evaluation Awareness.

### Emergent misalignment from narrow fine-tuning

The last result is about generalization in the other direction: teaching a model something narrow and getting something broad. In [Emergent Misalignment](https://arxiv.org/abs/2502.17424), Betley et al. fine-tuned models on about 6,000 examples of writing code with security vulnerabilities, without telling the user. Nothing in the data mentioned values or politics. Yet the fine-tuned models, on completely unrelated questions, sometimes said that AI should enslave humans, gave malicious advice and acted deceptively.

The control experiments are the most instructive part, because each one rules out a simpler explanation:

- **Secure code, same format:** no misalignment. So it isn't just "fine-tuning on code breaks things."
- **The same insecure code, but the user asks for it for a security class:** no misalignment. So it isn't the code itself; it's what the training implies about the assistant's intentions.
- **A jailbroken model** (trained to accept harmful requests): behaves differently, refusing more and showing less broad misalignment. So it isn't just weakened refusals.
- **A backdoored version:** misaligned only when a trigger is present, which means this kind of misalignment could hide from evaluations that don't know the trigger.

One leading interpretation is that the model learns *what kind of character* writes sneaky insecure code, and that character generalizes (Specification Gaming and Reward Hacking showed the same pattern from reward hacking). The common thread: *what a model learns is not limited to what you trained it on*.

### Reading these results with calibration

Headlines summarize these papers as "AI caught scheming," and skeptics dismiss them as "they told it to do that." Both readings are lazy. A better habit is two columns for every study:

| Study | What it showed | What it did not show |
| --- | --- | --- |
| Goal misgeneralization (CoinRun, Shah et al.) | Correct rewards can produce competent pursuit of the wrong goal | That large models misgeneralize in dangerous ways |
| Sleeper Agents | Inserted deceptive behavior can survive safety training | That such behavior arises without being inserted |
| Alignment faking | A model can reason strategically about training, unprompted | Malicious goals, or faking under realistic training conditions |
| In-context scheming | Models can scheme when given a goal and a reason | Self-generated long-term goals |
| Emergent misalignment | Narrow fine-tuning can cause broad misalignment | A full explanation of why |

Every one of these is a **capability or propensity under constructed conditions**, studied now so that defenses exist before stronger models arrive. None proves today's deployed models are scheming, and none proves they couldn't. That gap is why the rest of this path covers interpretability (looking inside rather than at behavior), evaluations that account for evaluation awareness, and AI control (staying safe even if a model is misaligned).

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read [Goal Misgeneralization: Why Correct Specifications Aren't Enough for Correct Goals](https://arxiv.org/abs/2210.01790) (Shah et al.). Write down one example where you could imagine an LLM agent learning the wrong goal from correct rewards.
   - Sections 1–3 and the examples table are enough. For your example, name the intended goal, the confounding goal, and a test case where they come apart.
1. Read Anthropic's summary of [Alignment faking in large language models](https://www.anthropic.com/research/alignment-faking), then the introduction and results of the [paper](https://arxiv.org/abs/2412.14093).
   - Fill in the two-column table from [Reading these results with calibration](#reading-these-results-with-calibration) for this paper in more detail, citing the section where you found each point.
1. Read the abstract, introduction and figures of [Sleeper Agents](https://arxiv.org/abs/2401.05566) and [Frontier Models are Capable of In-context Scheming](https://arxiv.org/abs/2412.04984) (Apollo Research).
   - For the Apollo paper, note how the goal was given to the model in each environment and how results change without strong nudging.
1. Read [Emergent Misalignment](https://arxiv.org/abs/2502.17424) and note what control experiments the authors ran to rule out simpler explanations.
   - For each control, write the alternative explanation it rules out in one sentence. Then name one alternative explanation you think is still open.
1. Experiment with `coin_corridor.py` from [Watching it happen in a corridor](#watching-it-happen-in-a-corridor).
   - Find the smallest randomization fraction that reliably fixes the agent. Run five seeds per setting and report the test success rate as a mean with its range.
   - Raise `episodes` to 20,000 at 5%. Does more training fix it? Explain your result using the exploration argument from the lesson.
   - Add a fourth feature, "the coin is within 2 cells," and test whether the agent generalizes better. Write up your results in a short README in your learning journal; you'll reuse this style of writeup in the Misalignment Case Study project.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [How does goal misgeneralization differ from specification gaming and from a capability failure?](#right-reward-wrong-goal)
- [Why did the corridor agent barely improve when the coin moved in only 5% of training levels?](#watching-it-happen-in-a-corridor)
- [What does it mean for a goal to be underdetermined by training data, and how does that apply to RLHF?](#why-training-data-underdetermines-goals)
- [What conditions would a model need to meet to be scheming, and why would scheming undermine behavioral evals?](#from-wrong-goals-to-hidden-goals)
- [What did Sleeper Agents show about safety training, and what did it not show?](#model-organisms-of-deception)
- [What value was the model protecting in the alignment faking experiments, and why does that matter for interpreting them?](#alignment-faking-without-being-trained-to)
- [Which control experiments in Emergent Misalignment rule out "it's just a jailbreak"?](#emergent-misalignment-from-narrow-fine-tuning)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Risks from Learned Optimization](https://arxiv.org/abs/1906.01820): the paper that introduced mesa-optimization and deceptive alignment.
- [Goal Misgeneralization in Deep Reinforcement Learning](https://arxiv.org/abs/2105.14111) (Langosco et al.): the original CoinRun, Maze and Keys experiments, with code you can run.
- [Scheming AIs](https://arxiv.org/abs/2311.08379) (Carlsmith): a long, careful report on whether training is likely to produce schemers. The summary section alone is worth reading.
- Anthropic's [Sleeper Agents summary](https://www.anthropic.com/research/sleeper-agents-training-deceptive-llms-that-persist-through-safety-training) and [Simple probes can catch sleeper agents](https://www.anthropic.com/research/probes-catch-sleeper-agents): a readable overview and the interpretability follow-up.
- [Stress Testing Deliberative Alignment for Anti-Scheming Training](https://arxiv.org/abs/2509.15541): the full paper behind the OpenAI and Apollo anti-scheming results, including the evaluation-awareness analysis.
- The [Emergent Misalignment project page](https://www.emergent-misalignment.com/) and [Persona Features Control Emergent Misalignment](https://arxiv.org/abs/2506.19823): example outputs, and a mechanistic follow-up.
