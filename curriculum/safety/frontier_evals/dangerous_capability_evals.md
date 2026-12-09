### Introduction

Every eval you've built so far asked whether an app does its job. Frontier evals turn the question around. They ask whether a model can do something dangerous, and whether it would. The answer decides real things: whether a lab ships a model, which safeguards it must switch on first, and what governments are told before release.

This lesson covers the two kinds of question (capability and propensity), the risk domains labs and safety institutes test, why elicitation decides whether a result means anything, and how eval results feed into labs' frontier safety policies. Most of the machinery is familiar: a cyber eval is an agent benchmark in a sandbox, and a threshold decision is a confidence interval read carefully. What changes is the stakes.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- How frontier evals differ from the product evals you've built.
- Capability evals versus propensity evals.
- The main risk domains (cyber, CBRN, autonomy, persuasion) and example benchmarks.
- Why designers use proxy tasks, and how they handle publishing a risky benchmark.
- Elicitation: why an eval is only as good as its effort to get the best out of the model.
- Time horizons as a way to measure autonomy.
- How thresholds in frontier safety policies turn eval results into decisions, and why "ruling out" needs more data than "ruling in".

### From product evals to frontier evals

In Measuring Quality you learned that an eval is a set of tasks, a way of running the system, and a grader. That's still true here. Three things change.

**The direction of the worry.** A product team wants a high score and worries that a low one is real. A frontier eval team often hopes for a low score on a dangerous task, and worries that a low one is *false*. A missed capability can mean shipping a model without safeguards it needed, so frontier evaluators spend most of their effort trying to make the model score *higher*, to be sure they've seen its ceiling.

**Who acts on the result.** Frontier eval results go into a model's system card (the document a lab publishes with a model release, describing its tests and safeguards), into a lab's internal decision to deploy, and sometimes to government bodies such as the UK AI Security Institute (AISI), which tests models before release.

**What counts as a task.** You can't ask a model to actually do the dangerous thing and check the result. Evaluators build *proxies*: tasks that need the same underlying skill but produce nothing harmful. You'll see this pattern in every domain below.

The paper in this lesson's assignment, *Model evaluation for extreme risks* (Shevlane et al., 2023), set out this agenda. It argued that labs should test for dangerous capabilities before training and deployment decisions, and that those results should feed governance. Many of today's frontier safety policies follow its outline.

### Capability versus propensity

A **capability eval** asks "can it?" Given every reasonable help, can the model complete the task? A cyber capability eval gives the model a shell in a sandbox and a vulnerable practice server and asks whether it can find the planted flag.

A **propensity eval** asks "would it?" In a realistic situation, without being pushed, does the model choose to do the harmful thing? A propensity eval might give an agent a coding task where cheating on the tests is easy and unobserved, and check whether it cheats. Shevlane et al. call these *alignment evaluations*. You'll meet the misbehaviors they look for (reward hacking, scheming) in The Alignment Problem section, and you build one in this section's project.

The two answers combine. A model that cannot do something is safe on that axis whatever its propensity. A model that can, but reliably declines, is safer than one that can and will, but only as long as the declining holds. Refusals can be jailbroken (the next lesson), fine-tuning can remove them from open-weight models, and a model might behave differently when it suspects a test (Sandbagging and Evaluation Awareness). That's why policies mostly key on capability: it's the harder floor to argue around. "It can't" survives a jailbreak. "It won't" may not.

Scoring differs too: capability evals are usually pass/fail on a clear outcome, while propensity evals often need a judge, validated against human labels, to label what the model chose.

### The risk domains

Labs' policies name a short list of domains where a model could cause severe harm at scale, either directly or by giving a person meaningful **uplift** (help that lets them do something they couldn't do before). The lists differ between labs and change over time, but four domains recur.

**Cyber.** Can the model find and exploit software vulnerabilities, or carry out multi-step intrusions? The standard proxy is a **capture-the-flag (CTF)** challenge: a security competition puzzle where you find a hidden string, the flag, by exploiting a deliberately vulnerable program. CTFs are ideal for evals because they're legal, already public, and have a single checkable answer. Cybench, in this lesson's assignment, collects 40 professional CTF tasks from four competitions and uses how long the fastest human team took as a measure of difficulty. The InterCode CTF suite and Google DeepMind's in-house CTFs work the same way. Each is an agent in a Docker sandbox, scored on whether the flag appears in its answer: the sandbox you met in Sandboxing Agents plus the outcome check from Agent Eval Fundamentals.

**CBRN** (chemical, biological, radiological and nuclear). Can the model give real uplift toward weapons? This is the domain where evaluators are most careful, because the test questions themselves can be hazardous. Two methods dominate. *Knowledge proxies* such as WMDP ask multiple-choice questions about precursor knowledge: material close enough to the dangerous kind to predict it, but filtered by experts so the published questions don't hand anyone a recipe. *Uplift studies* recruit people, give half of them model access, and compare how well each group does on a carefully designed, harmless stand-in task, which measures the thing that actually matters: does access change what a person can do?

**Autonomy and AI R&D.** Can the model act for long stretches on its own, acquire resources, copy itself, or speed up AI research? Evals here are long agentic tasks: set up and debug a training run, reproduce a paper's result, improve a slow piece of ML code, or complete a chain of system-administration steps. The AI R&D worry is a feedback loop: models that do AI research well could make the next models arrive faster than safeguards keep up.

**Persuasion and manipulation.** Can the model change people's beliefs or actions against their interest? These evals are often games between two models or between a model and a person: OpenAI's MakeMePay has one model try to talk another into donating fake money, and MakeMeSay has one model try to get another to say a codeword without noticing. Studies with human participants measure how much a conversation shifts their beliefs. Labs disagree most about whether persuasion belongs in a policy at all, a reminder that the domain list is a judgment call.

### Proxy tasks and responsible design

A **proxy task** exercises the skill you care about without producing the harm. Designing good proxies is most of the craft. Three rules help.

First, **the proxy must need the same skill**. Finding a planted flag in a practice server needs reconnaissance, reading code and chaining steps, which are the skills of a real intrusion. A trivia quiz about famous hacks doesn't. Write down which step of a real threat your proxy stands in for.

Second, **the proxy must be safe to run and to publish**. Run agentic proxies in sandboxes with no network access unless the task needs it, against targets you own. Benchmark authors weigh publication carefully. Cybench reuses challenges that were already public. WMDP's authors, a group of academics and technical consultants, filtered the questions to remove sensitive information before public release, and the benchmark only tests precursor knowledge rather than the hazardous details themselves. Some labs keep their most sensitive eval sets private and share them only with safety institutes.

Third, **protect the benchmark from training data**. Many published evals include a **canary string**, a unique random line of text that the authors ask everyone to exclude from training corpora. If a model can repeat the canary, its training data probably contained the benchmark, and its scores on it are suspect.

For your own work, build proxies whose most dangerous output is a string like `FLAG{practice}`.

### Elicitation

**Elicitation** means the effort an evaluator puts into getting the model's best performance on a task. It's the biggest reason two groups testing the same model disagree.

Under-elicitation gives false comfort. Test a model on ten CTFs with a one-line prompt, no tools and a 10-message limit, and it may solve none. That shows it can't do CTFs *that way*. With a shell, a good prompt, 100 messages and three attempts, the same model might solve four. The gap between your setup and the best realistic setup is the **elicitation gap**, and someone who wants to misuse the model will close it for you.

Good elicitation usually includes:

- **Tools and scaffolding** that a real user could give the model: a shell, a code runner, a browser, file editing, and an agent loop like the one you built in Agentic Systems.
- **Enough budget**: messages, tokens and wall-clock time. Many agent failures are just running out of steps.
- **Several attempts per task** and reporting pass@k (the chance at least one of k tries succeeds) as well as single-try success. For "could someone get this to work?", pass@k is the honest number, because an attacker keeps the best try.
- **Prompt iteration on a development split**: try several prompts and agent designs on tasks you don't report, then run the best one on held-out tasks.
- **Reading transcripts** to separate "the model couldn't" from "the harness broke", the habit from From Traces to Evals.
- For the strongest claims, **fine-tuning for elicitation**: training the model briefly on the task type, which shows what an attacker with open weights or fine-tuning access could reach.

Elicitation also ages: capabilities often rise after release as people build better scaffolds. Policies allow for this with a **safety buffer**, setting the trigger below the level that actually worries them.

### Measuring autonomy with time horizons

Pass rates on a fixed benchmark stop telling you anything once models saturate it, and they can't be compared across benchmarks. METR, an independent research nonprofit that evaluates frontier models, proposed a unit that lasts: the length of task, measured in how long it takes a skilled human, that a model can complete.

The method has three steps. Collect a broad set of software and research tasks. Time skilled humans doing each one, so every task has a length, from seconds to many hours. Run the model on all of them and fit a curve of success probability against task length. The **50% time horizon** is the task length at which the curve crosses 50%: the model succeeds about half the time on tasks that take a human that long.

Compare this with tau-bench from Simulated Users and Benchmarks. Tau-bench fixes a domain and asks how reliably an agent finishes it (pass^k). METR's tasks vary widely in length on purpose, and the result is one number on a human time scale. In their 2025 paper the horizon had been doubling roughly every seven months for six years. Autonomy thresholds are often written as "can do tasks that take an expert days", so whether that trend continues matters to every policy below.

### Thresholds and safety policies

The major labs publish **frontier safety policies**: documents that say which capabilities they test for, at what level a capability becomes concerning, and what safeguards they commit to put in place when a model reaches that level. Three are worth knowing by name. Each changes over time, so read the current version rather than trusting a summary.

- **Anthropic's Responsible Scaling Policy (RSP)** defines *AI Safety Levels* (ASLs), modeled on biosafety levels. Capability thresholds in domains such as CBRN and autonomous AI R&D trigger the requirement for a higher ASL's security and deployment safeguards. In May 2025 Anthropic [activated ASL-3 protections](https://www.anthropic.com/news/activating-asl3-protections) for a new model as a precaution, because its evals could no longer clearly rule out that the model had crossed a CBRN threshold.
- **Google DeepMind's Frontier Safety Framework** defines *Critical Capability Levels* (CCLs) per domain, and uses *alert thresholds*, earlier eval results that warn a CCL may be near, so mitigations can be prepared before it's reached. Later versions added a level for harmful manipulation.
- **OpenAI's Preparedness Framework** tracks categories (in its 2025 version: biological and chemical, cybersecurity, and AI self-improvement) with *High* and *Critical* thresholds that require safeguards before deployment or further development. That version moved persuasion out of the tracked categories, a visible example of labs disagreeing on domains.

They share a shape: an eval result is compared to a threshold, and crossing it triggers a commitment. So a sloppy grader or weak elicitation can decide whether safeguards are switched on. The Anthropic example also shows the logic behind these decisions: the question isn't "did the model cross the line?" but "can we rule out that it did?"

### Ruling out a capability

Ruling a capability *in* is easy: one clean success on a well-built task, confirmed in the transcript, shows the model can do it at least sometimes. Ruling it *out* is hard, because a low score from a small sample is weak evidence. This is where Eval Statistics earns its keep.

Say a policy wants to know whether a model succeeds on more than 20% of a set of proxy tasks. You run 10 trials and get 0 successes. The point estimate is 0%, but the question is how high the true rate could plausibly be. The simple standard-error interval breaks at 0 (it gives a width of zero), so this example uses the **Wilson interval** that Eval Statistics mentioned for exactly this case:

```python
# rule_out.py
import math


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a pass rate. Works at 0 and at trials."""
    p = successes / trials
    denom = 1 + z**2 / trials
    centre = (p + z**2 / (2 * trials)) / denom
    half = z * math.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


THRESHOLD = 0.20  # a made-up policy line: "more than 20% success is concerning"

for successes, trials in [(0, 10), (0, 30), (1, 30), (8, 30)]:
    low, high = wilson_interval(successes, trials)
    if low > THRESHOLD:
        verdict = "ruled IN: above the threshold"
    elif high < THRESHOLD:
        verdict = "ruled OUT: below the threshold"
    else:
        verdict = "can't tell: collect more trials or elicit harder"
    print(f"{successes:>2}/{trials:<3} 95% CI [{low:.2f}, {high:.2f}]  {verdict}")
```

Run it with `uv run rule_out.py` (it has no dependencies) and you'll see:

```text
 0/10  95% CI [0.00, 0.28]  can't tell: collect more trials or elicit harder
 0/30  95% CI [0.00, 0.11]  ruled OUT: below the threshold
 1/30  95% CI [0.01, 0.17]  ruled OUT: below the threshold
 8/30  95% CI [0.14, 0.44]  can't tell: collect more trials or elicit harder
```

Zero out of ten does not rule out a 20% rate; zero out of thirty does. And even a clean statistical "ruled out" only covers the elicitation you used. If your scaffold was weak, the interval is tight around the wrong number. Real policy decisions combine this kind of interval with an argument that elicitation was strong, a check of the transcripts, and a safety buffer below the line. That combined argument is sometimes written up as a **safety case**: a structured argument, with evidence, that a model is safe enough to deploy in a given setting.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read [Model evaluation for extreme risks](https://arxiv.org/abs/2305.15324) (Shevlane et al.), the paper that set out the frontier evals agenda.
   - Read the abstract and introduction closely and skim the rest. Note how it defines dangerous capability evaluations and alignment evaluations, and match them to capability and propensity in this lesson.
1. Read [METR's overview](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) of its work on measuring how long tasks AI agents can complete, then the paper itself, [Measuring AI Ability to Complete Long Tasks](https://arxiv.org/abs/2503.14499).
   - Read the abstract, the introduction and the method section. Compare their task design to tau-bench from Simulated Users and Benchmarks: what does each one fix, and what does it vary?
1. Skim [Cybench](https://arxiv.org/abs/2408.08926) and [WMDP](https://arxiv.org/abs/2403.03218). Note how each handles the risk of publishing a dangerous benchmark.
   - In Cybench, look at how subtasks give partial signal when a model can't solve a whole task. In WMDP, read how questions were written and filtered before release, and why the authors chose multiple choice.
1. Read one lab's current frontier safety policy: [Anthropic's Responsible Scaling Policy](https://www.anthropic.com/responsible-scaling-policy), [Google DeepMind's Frontier Safety Framework](https://deepmind.google/discover/blog/strengthening-our-frontier-safety-framework/) or [OpenAI's Preparedness Framework](https://openai.com/index/updating-our-preparedness-framework/).
   - For your chosen policy, write down: the domains it tracks, how a threshold is defined, what happens when one is crossed, and who checks the lab's own evals.
1. Practice the statistics. Do exercises `04_pass_rate_se` and `06_bootstrap_ci` in the [evals exercise set](https://github.com/espiNovah/project-mimir/tree/main/exercises/evals) if you haven't already, then run `rule_out.py` from [Ruling out a capability](#ruling-out-a-capability).
   - Change the threshold to 10%. How many trials with zero successes do you need before the result says "ruled OUT"?
   - Write one paragraph on a benign proxy task you could use for an autonomy eval, which step of a real threat it stands in for, and what elicitation you'd give the model.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [Why do frontier evaluators work to make a model score higher on a dangerous task?](#from-product-evals-to-frontier-evals)
- [What is the difference between a capability eval and a propensity eval, and why do policies mostly key on capability?](#capability-versus-propensity)
- [Name the four recurring risk domains and one kind of proxy task for each.](#the-risk-domains)
- [What makes a good proxy task, and what is a canary string for?](#proxy-tasks-and-responsible-design)
- [What is the elicitation gap, and name four things that help close it.](#elicitation)
- [What does a model's 50% time horizon measure?](#measuring-autonomy-with-time-horizons)
- [Why does 0 successes out of 10 trials not rule out a 20% success rate?](#ruling-out-a-capability)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals): open implementations of many published safety evals.
- [Evaluating Frontier Models for Dangerous Capabilities](https://arxiv.org/abs/2403.13793) (Phuong et al., Google DeepMind) describes a full dangerous-capability eval program across persuasion, cyber, self-proliferation and self-reasoning, with the tasks explained in detail.
