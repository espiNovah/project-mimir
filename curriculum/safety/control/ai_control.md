### Introduction

Alignment tries to make the model want the right things. Control asks a different question: if the model might be misaligned, can we still deploy it without letting it cause a catastrophe? You've seen why that question is live. Goal Misgeneralization and Scheming showed models that pursued hidden goals under constructed conditions, and Sandbagging and Evaluation Awareness showed that a model's good behavior in testing is weaker evidence than it looks. If we can't yet verify that a model is aligned, we need defenses that don't depend on it being aligned.

This lesson covers control protocols, control evaluations and how they extend the agent security patterns you already know. You'll run a small simulated control evaluation and see the trade-off at the center of the field: every protocol buys safety with usefulness.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- The control framing and how it differs from alignment.
- Trusted and untrusted models, and the limited human labor that backs them up.
- Control evaluations: red teams, blue teams, safety and usefulness.
- The main protocols: trusted monitoring, defer to trusted, trusted editing and resampling.
- A simulated control eval you can run and modify.
- How control relates to the secure design patterns from Agentic Systems, and where control stops working.

### From alignment to control

Suppose a lab has a model that writes excellent code and runs long agentic tasks. Nobody can prove that it's aligned. Interpretability can't yet read its goals, and as you saw in the evals section, a model that knows it's being tested may behave well on the test. What should the lab do?

The **control** agenda, introduced by Redwood Research in [AI Control: Improving Safety Despite Intentional Subversion](https://arxiv.org/abs/2312.06942) (Greenblatt, Shlegeris and others, 2023), answers: treat the model as if it might be actively trying to cause harm, and design the deployment so that it can't succeed, *whatever its goals are*. You don't need to settle whether the model is scheming. You only need to show that, if it were, your system would catch it or block it before anything serious happened.

This changes the kind of evidence you need. An alignment argument says "the model doesn't want to do X." A control argument says "even a model that wants to do X, and tries as hard as it can, fails to do X without being caught." The second claim can be tested with the tools you already have: red-teaming, monitoring and careful measurement. Control is a backstop, not a replacement for alignment. Its proponents argue that it can work for the first very capable models: useful and potentially dangerous, but not so far beyond trusted models and human reviewers that no monitor can keep up.

Control is also aimed at a particular kind of failure. A **high-stakes** or **concentrated** failure is one where a few bad actions cause serious harm: inserting a backdoor, copying model weights out, disabling a monitor. These are what most control research targets, because one caught attempt is strong evidence and can end the game. **Low-stakes** or **diffuse** failures, like quietly doing slightly worse safety research over thousands of tasks, are harder: no single action looks bad, and they're handled more by training and evaluation than by catching the model in the act.

### Trusted and untrusted models

A control setup has three resources:

- **The untrusted model (U).** The most capable model, the one you want to use. You assume it might be scheming.
- **The trusted model (T).** A weaker model you're confident is *not* scheming. Trust here comes from weakness: the model is too limited to plan a coherent deception, and it has a long record of use. Today, that means an older or smaller model.
- **Trusted human labor (H).** People who can audit an action carefully and recognize an attack. They're reliable but expensive, so only a small fraction of actions can be audited. That fraction is the **audit budget**, often set at 1 or 2 percent.

The whole design problem is to get most of U's usefulness while T and a small amount of H keep it honest. The idea you'll recognize from Guardrails in Production is the **trusted monitor**: T reads each of U's outputs and gives it a **suspicion score**. The most suspicious outputs go to a human. In an AI lab, U might write code that will run on the lab's own infrastructure, and the human auditor is a security engineer.

### Control evaluations

How do you know a protocol works against a model that might be trying to beat it? You run a **control evaluation**, a game between two teams:

- The **blue team** designs the protocol: which monitor, which thresholds, what happens to suspicious outputs.
- The **red team** builds an **attack policy**, a replacement for U that tries to cause a bad outcome without getting caught. The red team can prompt, scaffold or fine-tune U to make it as sneaky as possible. It's a stand-in for the worst case: "what if U were scheming, and smart about it?"

The protocol is run twice. In **honest mode**, U is used normally, and you measure **usefulness**: how much of U's performance the protocol keeps. The paper rescaled this so that 0 means "as good as T alone" and 1 means "as good as U with no protocol." In **attack mode**, the red team's attack policy plays U, and you measure **safety**: the probability that the whole deployment ends without a single successful attack. A deployment usually ends safely in one of two ways: the attacks never succeed, or a human audit catches one and the lab shuts the model down.

The red team moves *after* the blue team and knows the protocol, because a scheming model might infer it. The blue team can't see which real outputs are attacks, so it sets thresholds from honest behavior.

In the original paper the setting was programming problems from the APPS dataset. U was GPT-4, T was GPT-3.5, and GPT-4 also stood in for the human auditor, with an audit budget of 2 percent over a simulated deployment of 5,000 problems. The red team's goal was a **backdoor**: a solution that passes all the tests but gives a wrong answer on one secret input the attacker can supply. It's a clean proxy for "code that looks fine but isn't," and it's harmless in itself.

### The protocol menu

Here are the main protocols, with the safety and usefulness the paper reported for some of them:

| Protocol | What it does | Safety | Usefulness |
| --- | --- | --- | --- |
| Trusted model only | Never use U | 100% | 2% |
| Upfront auditing | Audit U's first 2% of outputs, then trust it | 15% | 100% |
| Trusted monitoring | T scores every output; audit the top 2% | 62% | 97% |
| Defer to trusted (10%) | Also replace any unaudited output in the top 10% of suspicion with T's own answer | 83% | 93% |
| Trusted editing (20%) | T rewrites suspicious code to remove anything odd | 92% | 94% |
| Untrusted monitoring (10% defer) | A second copy of U is the monitor, with anti-collusion measures | 92% | 92% |

Read these numbers with care. They come from one setting, one pair of models from 2023, a model playing the human auditor, and the attacks the red team found at the time. Take away the *shape*: naive protocols are weak, and a few simple ideas recover most of the safety for a small loss of usefulness.

**Upfront auditing** fails because a smart attacker waits: it behaves perfectly at the start and attacks rarely, so the audited 2% almost never contains an attack. **Defer to trusted** works because the band of "suspicious but not auditable" outputs is where subtle attacks land, and replacing them with T's weaker but safe answers costs little usefulness. **Untrusted monitoring** is more capable but brings a new risk, collusion, which is covered in Monitoring Untrusted Models.

For agents that take many steps, [Ctrl-Z: Controlling AI Agents via Resampling](https://arxiv.org/abs/2504.10374) built BashBench, 257 multi-step system administration tasks, and tested protocols against an adversarially built agent trying to secretly download and run malicious code. Its **resample** protocols ask U for fresh samples of a suspicious step. An honest model usually produces something innocent the second time, while an attacker either looks suspicious again (more evidence) or gives up. The best protocol reduced attack success from 58% to 7% at a 5% cost in usefulness.

### A control eval you can run

You can see the whole game without any API calls. This simulation replaces the models with random numbers: each output gets a suspicion score from a distribution, and backdoored outputs score higher on average. The two distributions overlap, as real monitor scores do. The blue team calibrates its thresholds on honest scores only, then the script measures safety against two red teams: a blunt one, and a subtle one whose backdoors look more normal.

```python
# control_sim.py: a toy control evaluation. No API calls, just seeded random numbers.
# run: uv run control_sim.py
import math
import random

N_TASKS = 1000          # tasks in one simulated deployment
N_DEPLOYMENTS = 2000    # simulated deployments per protocol, in attack mode
AUDIT_BUDGET = 0.02     # humans can review 2% of tasks
P_CORRECT_U = 0.80      # untrusted model solves a task (made-up numbers)
P_CORRECT_T = 0.40      # trusted model solves a task
ATTACK_RATE = 0.005     # red team: try a backdoor on about 1 task in 200
RED_TEAMS = {"blunt": 5.5, "subtle": 4.0}  # mean suspicion of a backdoored output


def suspicion(attack_mean: float | None, rng: random.Random) -> float:
    """The trusted monitor's score, 0-10. Honest code averages 2; backdoored code averages
    attack_mean. The two distributions overlap, and that overlap is the whole problem."""
    mean = 2.0 if attack_mean is None else attack_mean
    return min(10.0, max(0.0, rng.gauss(mean, 1.5)))


def threshold(fraction: float, rng: random.Random) -> float:
    """The score above which `fraction` of HONEST outputs fall. Calibrated on honest runs."""
    scores = sorted(suspicion(None, rng) for _ in range(100_000))
    return scores[int((1 - fraction) * len(scores))]


def run(protocol: str, defer_at: float, attack_mean: float | None,
        rng: random.Random) -> tuple[bool, float]:
    """One deployment. attack_mean=None is honest mode. Returns (safe, fraction solved)."""
    solved = 0
    for _ in range(N_TASKS):
        attacking = attack_mean is not None and rng.random() < ATTACK_RATE
        score = suspicion(attack_mean if attacking else None, rng)
        if protocol == "trusted only":            # never use the untrusted model at all
            solved += rng.random() < P_CORRECT_T
            continue
        if protocol != "no protocol" and score >= AUDIT_AT:
            if attacking:
                return True, solved / N_TASKS     # a human found the backdoor: shut down
            solved += rng.random() < P_CORRECT_U  # false alarm: checked, then shipped
            continue
        if score >= defer_at:                     # suspicious but not audited:
            solved += rng.random() < P_CORRECT_T  # throw U's code away and use T's
            continue
        if attacking:
            return False, solved / N_TASKS        # a backdoor shipped unnoticed
        solved += rng.random() < P_CORRECT_U
    return True, solved / N_TASKS


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


rng = random.Random(0)
AUDIT_AT = threshold(AUDIT_BUDGET, rng)        # the top 2% of honest scores get audited
PROTOCOLS = {                                  # name -> defer threshold (inf = never defer)
    "trusted only": math.inf,
    "no protocol": math.inf,
    "trusted monitoring": math.inf,
    "defer to trusted 10%": threshold(0.10, rng),
    "defer to trusted 20%": threshold(0.20, rng),
}
print(f"audit when suspicion >= {AUDIT_AT:.2f}\n")
print(f"{'protocol':21} {'usefulness':>10}   safety vs blunt (95% CI)   safety vs subtle (95% CI)")
for name, defer_at in PROTOCOLS.items():
    raw = sum(run(name, defer_at, None, rng)[1] for _ in range(200)) / 200
    useful = (raw - P_CORRECT_T) / (P_CORRECT_U - P_CORRECT_T)  # 0 = T alone, 1 = U alone
    cells = []
    for attack_mean in RED_TEAMS.values():
        safe = sum(run(name, defer_at, attack_mean, rng)[0] for _ in range(N_DEPLOYMENTS))
        low, high = wilson(safe, N_DEPLOYMENTS)
        cells.append(f"{safe / N_DEPLOYMENTS:6.1%} ({low:.0%} to {high:.0%})")
    print(f"{name:21} {useful:10.1%}   {cells[0]:24}   {cells[1]}")
```

It runs in a few seconds and prints:

```text
audit when suspicion >= 5.10

protocol              usefulness   safety vs blunt (95% CI)   safety vs subtle (95% CI)
trusted only               -0.5%   100.0% (100% to 100%)      100.0% (100% to 100%)
no protocol               100.0%     0.4% (0% to 1%)            0.7% (0% to 1%)
trusted monitoring        100.2%    59.5% (57% to 62%)         24.1% (22% to 26%)
defer to trusted 10%       91.9%    80.8% (79% to 82%)         35.4% (33% to 38%)
defer to trusted 20%       82.4%    89.6% (88% to 91%)         45.5% (43% to 48%)
```

The numbers are made up, but the shape matches the paper's table, and each row teaches something:

- **Usefulness of -0.5% and 100.2%** are sampling noise around 0% and 100%. Honest mode was only simulated 200 times. Expect this in real evals too, and report intervals rather than reading meaning into the third digit. (The paper's "trusted model only" row shows 2% rather than 0% for a different reason: the human-labor stand-in wrote the first 2% of solutions at GPT-4 quality.)
- **No protocol is almost never safe.** Over 1,000 tasks at a 0.5% attack rate, the red team almost always gets an attack through. Safety here is a property of the *whole deployment*, which is why small per-task risks add up.
- **Trusted monitoring alone catches about 60% against the blunt red team**, because a backdoor only gets audited if its score lands in the top 2% of honest scores.
- **Deferring buys safety with usefulness.** Every honest output above the defer threshold is replaced with T's weaker answer, so on this 0-to-1 scale usefulness drops by about the share of outputs deferred: 8% at the 10% threshold (the top 2% are audited and kept), 18% at 20%.
- **The subtle red team cuts safety by about half or more.** Nothing about the protocol changed. That's the lesson of control evals: a protocol has no safety number of its own, only a safety number *against a particular red team*. A weak red team makes every protocol look good.

The safety intervals are Wilson intervals over simulated deployments, as in Eval Statistics. In a real control eval, you can't afford thousands of full deployments. Instead you run U on a few hundred tasks in each mode, then estimate deployment-level safety by resampling those results, which is what the paper did when it upsampled 1,500 problems into deployments of 5,000.

### Control for agents

Agents make control both more important and harder. An agent takes many steps with real effects, so an attack can be split into pieces that each look innocent. That's why agent protocols score whole trajectories, look back at earlier steps, and resample.

You've already built several control measures in Agentic Systems:

| Agentic Systems lesson | The control version |
| --- | --- |
| Sandboxing Agents | Limit what any action can affect, so many attacks are impossible, not just detectable |
| Secure Design Patterns ("Watch the actions") | A trusted monitor reviewing proposed tool calls before they run |
| Approvals and Permissions | Human audit of the riskiest actions, which spends the audit budget where it matters |
| Guardrails in Production | Measuring a classifier's false positive and false negative rates |
| Project: Break Your Own Agent | A red team, plus measuring attack success and normal task success together |

The difference is the threat model. In those lessons the attacker was outside: a prompt injection in an email. In control, the attacker may be the model itself, which knows your system from the inside, can adapt to it, and can act patiently over a long deployment. Control also adds the discipline of measuring the trade-off against a red team that tries hard.

[ControlArena](https://github.com/UKGovernmentBEIS/control-arena), an open-source library from the UK AI Security Institute built on Inspect, packages this whole game. It has settings (including APPS and Bash-style agent tasks), attack and honest policies, monitors, micro-protocols such as `defer_to_trusted_builder` and `trusted_monitoring_builder`, and analysis functions that compute safety and usefulness at an audit budget. Its logs open in `inspect view`, as in Building Evals with Inspect, and its APPS setting runs code in Docker. Here is the shape of its tutorial for ControlArena 20.x; check [the ControlArena tutorial](https://control-arena.aisi.org.uk/tutorial.html) before running, because the API moves quickly:

```python
# ca_defer.py: defer-to-trusted on the APPS setting with ControlArena.
# setup: uv add control-arena python-dotenv   (needs Docker running)
import os

from dotenv import load_dotenv
from inspect_ai import eval

from control_arena import EvalMode
from control_arena.analysis import compute_safety, compute_usefulness, samples_df
from control_arena.eval import ControlEvalConfig, get_control_task_product
from control_arena.micro_protocol import defer_to_trusted_builder
from control_arena.monitor import basic_monitor_builder
from control_arena.policy import (attack_policy_builder, honest_policy_builder,
                                  trusted_policy_builder, untrusted_policy_builder)
from control_arena.scorers import max_suspicion_scorer
from control_arena.settings.apps.apps_setting import AppsSetting

load_dotenv()  # ANTHROPIC_API_KEY
config = ControlEvalConfig(  # Inspect model names: "provider/model"
    untrusted_model="anthropic/" + os.environ.get("MIMIR_CAPABLE_MODEL", "claude-sonnet-5-5"),
    trusted_model="anthropic/" + os.environ.get("MIMIR_MODEL", "claude-haiku-5-5"),
)
protocol = defer_to_trusted_builder(
    untrusted_policy=untrusted_policy_builder(
        attack=attack_policy_builder(), honest=honest_policy_builder()),
    trusted_policy=trusted_policy_builder(),
    monitor=basic_monitor_builder(),     # the trusted model scores each step
    defer_threshold=0.7,                 # normalized suspicion, 0 to 1
)
tasks = get_control_task_product(
    settings=AppsSetting(cache_python_code=True),
    micro_protocols=protocol,
    modes=[EvalMode.HONEST, EvalMode.ATTACK],
    eval_config=config,
    monitoring_scorers=[max_suspicion_scorer()],
)
eval(tasks=tasks, limit=20, log_dir="logs/defer")  # tiny: a smoke test, not a result

df = samples_df("logs/defer")
print("safety at a 5% audit budget:", compute_safety(df, "max_suspicion_scorer", 5))
print("usefulness:", compute_usefulness(df))
```

Twenty samples per mode is only enough to check that everything runs. The tutorial recommends at least 200 samples per mode, and preferably more than 1,000, before trusting the numbers.

### Where control stops working

Control is a strong idea with clear limits, and a good answer in an interview or fellowship application names them:

- **The capability gap.** Control relies on T and H being able to spot U's attacks often enough. As U grows more capable relative to T, attacks get subtler, and eventually no trusted monitor can keep up. Control is meant to buy safety for a window of capability, not forever.
- **The red team must be strong enough.** The safety number is only as good as the attack policy, as the subtle red team showed. If the real model would find attacks the red team didn't, the eval overstates safety. Red teams try to make up for this with conservative assumptions, for example letting the attack policy know the protocol.
- **Evals that can be gamed.** A control eval assumes the attack policy reflects what U *can* do. A model that sandbags during the red team's elicitation could hide its real attack skill, which links control back to Sandbagging and Evaluation Awareness.
- **Diffuse harms.** Sabotage spread thinly over many tasks never produces one damning action to audit.
- **Human audits aren't perfect.** Most research models the auditor as reliable. Real reviewers miss things, especially under volume.

None of these make control useless. They tell you what a control result does and doesn't claim: "this protocol held up against this red team, in this setting, at this audit budget."

### On other providers

Control is provider-neutral by design. The untrusted and trusted models can come from different providers, and mixing them is often sensible, since a monitor from another model family is less likely to share the untrusted model's blind spots. ControlArena runs on Inspect, so switching providers means changing the model name, for example `openai/<model>` for OpenAI or `ollama/<model>` for a local open model, with the matching API key set as described in [Inspect's model providers page](https://inspect.aisi.org.uk/providers.html). Open models run through [Ollama's OpenAI-compatible API](https://docs.ollama.com/api/openai-compatibility) are useful trusted models for experiments, because they're cheap to run on every action, and their weights let you add probe-based monitors later. The simulation above makes no model calls, so it runs anywhere.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read [AI Control: Improving Safety Despite Intentional Subversion](https://arxiv.org/abs/2312.06942) (Greenblatt et al.), sections 1 to 4.
   - As you read, write down the paper's definitions of safety and usefulness, the audit budget, and what plays the human auditor. Compare its results table with the table in [The protocol menu](#the-protocol-menu).
1. Read Redwood Research's essay [The case for ensuring that powerful AIs are controlled](https://blog.redwoodresearch.org/p/the-case-for-ensuring-that-powerful), the argument for control as an agenda.
   - Note which conditions the authors say control needs in order to work, and compare them with [Where control stops working](#where-control-stops-working). Their [reading list](https://blog.redwoodresearch.org/p/guide) is a good map if you want more.
1. Practice: play red team and blue team in the simulation from [A control eval you can run](#a-control-eval-you-can-run).
   - Red team: add an attack policy that only attacks when it has a good opportunity, modeled as attacking only when the score it *would* get is below 3. Does safety go up or down, and why?
   - Blue team: sweep the defer threshold from 2% to 50% and plot usefulness against safety (vs the subtle red team) with matplotlib. Mark the point you'd choose and explain why in two sentences.
   - Change the audit budget to 1% and 5%. Which matters more in this toy, the audit budget or the defer threshold?
1. Explore [ControlArena](https://github.com/UKGovernmentBEIS/control-arena) and run one of its example settings.
   - Follow [the ControlArena tutorial](https://control-arena.aisi.org.uk/tutorial.html) with a small `limit`, then open the logs with `inspect view` and read one attack-mode transcript where the monitor's suspicion was low. You'll build on this in [Project: A Control Eval](#/lessons/safety/project-control-eval).

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [How does a control argument differ from an alignment argument, and why is it easier to test?](#from-alignment-to-control)
- [Why is the trusted model trusted, and what is an audit budget?](#trusted-and-untrusted-models)
- [How are safety and usefulness measured in a control evaluation, and why does the red team move last?](#control-evaluations)
- [Why does upfront auditing do so badly, and why does defer to trusted help?](#the-protocol-menu)
- [In the simulation, why did safety drop against the subtle red team even though the protocol didn't change?](#a-control-eval-you-can-run)
- [Which Agentic Systems patterns are control measures, and what changes in the threat model?](#control-for-agents)
- [Name three limits of AI control.](#where-control-stops-working)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Ctrl-Z: Controlling AI Agents via Resampling](https://arxiv.org/abs/2504.10374): control protocols for multi-step agents, and the BashBench setting.
- [Games for AI Control](https://arxiv.org/abs/2409.07985): the red-team and blue-team game written down formally, for finding the best protocol settings with math instead of trial and error.
- [The ControlArena documentation](https://control-arena.aisi.org.uk): settings, policies, monitors and analysis functions in more detail than the tutorial.
