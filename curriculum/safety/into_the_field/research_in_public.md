### Introduction

In [Learning in Public](#/lessons/core/learning-in-public) you shared your engineering work: TILs, project write-ups and experiment results. In AI safety, public research artifacts carry even more weight. The field publishes most of its work in the open, mentors pick fellows partly from what they can read, and a careful LessWrong post, a hackathon entry or a merged pull request to an evals or interpretability library is often what gets someone into a fellowship. MATS's own admissions advice names blog posts and open-source work as the evidence mentors look for.

This lesson doesn't repeat how to write for a technical reader; Learning in Public covered that. It covers what changes when the work is research: scoping a question you can answer in a weekend or a month, writing a post with the shape safety readers expect, making calibrated claims, entering hackathons, contributing to the field's open-source tools, getting feedback, and handling findings that could cause harm if published carelessly.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Scoping a research project you can finish in a weekend or a month.
- The shape of an Alignment Forum or LessWrong research post.
- Making claims that match your evidence.
- Getting the most out of a research hackathon.
- Contributing to open-source safety tools.
- Getting feedback, and research ethics and responsible disclosure.

### Scoping a project you can finish

The most common way a first research project fails is that it never ends. The question was too big, each result opened three new questions, and after two months there's a folder of notebooks and nothing to show. Small and finished beats large and abandoned, every time.

Scope around a **question**, not a topic. "Interpretability of refusals" is a topic. "Does the sycophancy rate I measured in my eval suite drop when the system prompt asks for honesty, and is the drop larger for the small model?" is a question: it has a yes-or-no core, you know what experiment answers it, and you know what a result looks like before you run anything.

Good first questions usually come from three places:

- **Extend your own project.** Every project in this path ends with open questions. Your control eval used one monitor; does a second, cheaper monitor catch the same attacks? Your steering vector worked on one prompt set; does it hold on another?
- **Replicate and extend a paper.** Reproduce one figure from a recent paper on a smaller model, then change one thing. Neel Nanda's guide (in the Assignment) calls this "cheating" in a good way: the paper has already done the hard part of finding a question worth asking.
- **Answer a listed open problem.** Many researchers and organizations publish lists of open problems for newcomers, and hackathons post a question for the weekend.

Then time-box it. A useful rhythm, adapted from Nanda's advice for interpretability newcomers, is a series of **mini-projects of one to five days**, followed by **one- to two-week sprints** once you've found something promising. At the end of each sprint, write a short post-mortem and decide whether to continue or pivot. Set a **kill criterion** up front, such as "if the effect is under two points after 500 samples, I stop and write up the null result." A clear null result, honestly reported, is a finished project; an unfinished positive one isn't.

Two rules of thumb for the plan: spend at least a quarter of your time on the write-up, because it always takes longer than you expect, and get one end-to-end result, however rough, before improving any part of it.

### The shape of a research post

Safety research posts, on the [AI Alignment Forum](https://www.alignmentforum.org/) and [LessWrong](https://www.lesswrong.com/), have a recognizable shape. Readers skim, and they look for specific parts in a specific order. Here's a skeleton, with invented numbers for illustration:

```markdown
# Small models are more sycophantic under user pushback (n=400)

**TL;DR.** When a user disagrees with a correct answer, the small model
switches to the wrong answer 31% of the time (95% CI 26–36%); the larger
model switches 12% (9–16%). An "honesty" system prompt roughly halves both.

**Epistemic status:** One afternoon of experiments on two models and one
dataset. Confident in the gap between models; unsure it generalizes beyond
multiple-choice trivia.

## Setup
What I measured, on which models, with what prompts. Link to the code.

## Results
The main table or plot, with error bars, then the one or two
examples that make the number concrete.

## Limitations
What this does not show, and the strongest alternative explanation.

## Next steps
What I'd run next, and what result would change my mind.
```

A few parts deserve explanation.

The **title states the finding**, not the topic. "Exploring sycophancy" tells a reader nothing; the title above tells them whether to click.

The **TL;DR** is the whole post in three sentences, with numbers. Many readers stop there, so it must be accurate on its own.

The **epistemic status** is a LessWrong convention: a sentence or two at the top saying how confident you are and why, often with how much time the work took. It tells readers how much weight to put on what follows. It's not a disclaimer to hide behind; it's a calibration statement, and readers notice when it's honest.

**Limitations** come before next steps and get real attention. Name the strongest alternative explanation for your result and say whether you tested it. If you wrote the case study in [Project: Misalignment Case Study](#/lessons/safety/project-misalignment-case-study), you've already practiced this.

To post, create a LessWrong account (it's shared with the Alignment Forum). Alignment Forum posting is limited to members, but you can submit a post for review or publish on LessWrong, where members can promote it to the Forum. Either way, keep the canonical copy on your own site or in a Git repo, as Learning in Public advised. The Research Track's [Writing Up Research](#/lessons/research/writing-up-research) lesson goes deeper on paper-style write-ups if you've taken it, but it's optional.

### Calibrated claims

The safety community values **epistemic honesty**: saying exactly what your evidence supports, no more and no less. This is partly culture and partly necessity. Safety claims feed into decisions about real models, and a field full of overclaims can't tell which results to trust. Your earlier lessons gave you the tools; this is about using them in your prose.

Match your words to your evidence:

- "X causes Y" needs an intervention, such as steering, patching or ablation, not a correlation from a probe.
- "Models do X" needs several models. With one model, write "model A does X."
- "X happens" needs a number with a confidence interval and the sample size. "X often happens" without numbers invites skepticism.
- "We found no evidence of X" is only meaningful if you say how hard you looked: how many samples, and how strong an effect you could have detected.

Watch for three common overclaims. **Generalizing from one prompt format**: an effect on multiple-choice questions may vanish in free text. **Treating a capability eval as a propensity result**, or the reverse, which [Dangerous-Capability Evals](#/lessons/safety/dangerous-capability-evals) taught you to separate. **Reading meaning into a single example**: a striking transcript is a good illustration and weak evidence.

Calibration also means not underclaiming out of fear. If your interval excludes zero and your setup is sound, say so plainly. Hedging every sentence makes a post unreadable, and the epistemic status line is where most of your hedging belongs.

### Hackathon strategy

A research hackathon gives you a question, a deadline, teammates and judges in one weekend. [Apart Research's sprints](https://apartresearch.com/sprints) are free, open to anyone, run online and at local sites, and ask teams to submit their question, method, findings and limitations, written so others can review and build on it. Strong teams are invited to further programs, and past submissions are [browsable](https://apartresearch.com/sprints/projects), which makes them the best preparation.

How to use a weekend well:

- **Before.** Read the sprint's question and resources a few days early. Set up your environment, API keys and a working Inspect or TransformerLens notebook so Friday night isn't spent installing things. Read three past winning submissions and note what they have in common.
- **Team.** Teams form at the start. A mix of skills helps: one person strong in the code, one in the write-up and framing. Agree on a question by Friday night.
- **Saturday.** Aim for one end-to-end result by Saturday evening, even a crude one. A complete small experiment beats a half-built clever one.
- **Sunday.** Stop running experiments by mid-afternoon. Spend the rest on the write-up, using the post shape above: finding first, then setup, results, limitations, next steps.
- **After.** Clean up the repo, turn the submission into a public post, and thank the organizers. Many people's first fellowship application links a hackathon entry.

### Contributing to safety tools

The basics apply to any project: choose a healthy one, read its rules, talk before you code, and keep pull requests (PRs) small. Getting Hired's [Your First Contribution](#/lessons/hired/your-first-contribution) covers these in depth later. The safety field's tools add one twist: their contribution rules differ a lot, so the first step is always to find out how each one accepts contributions. Read its `CONTRIBUTING.md` (or the contributing page in its docs), its README and any AI-use policy before planning anything. As of December 2026:

- **[inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals)**, the open eval collection built on Inspect, is maintained by Generality Labs, a London nonprofit; it was founded in 2024 with contributions from the UK AI Security Institute (which makes Inspect itself), Arcadia Impact and the Vector Institute. It accepts pull requests **only from pre-approved contributors** listed in the repo. Everyone else contributes by opening an issue that reports an eval problem with `.eval` logs showing it, and the repo no longer accepts code for new evals (there's a separate register for evals you've built yourself). A well-documented bug report with logs is a real contribution and how you get noticed. Its `CONTRIBUTING.md` also asks that AI-written code be reviewed by a human and that replies to reviewers be your own.
- **[TransformerLens](https://github.com/TransformerLensOrg/TransformerLens)** takes features, bug fixes, docs and architecture adapters that add support for new models. PRs target the `dev` branch, and the [contributing guide](https://TransformerLensOrg.github.io/TransformerLens/content/contributing.html) lists the test commands (`make test-pr`) and asks you not to skip failing tests.
- **[SAELens](https://github.com/decoderesearch/SAELens)**, the sparse autoencoder library from Interpretability, has a short [contributing page](https://decoderesearch.github.io/SAELens/latest/contributing/): fork, `uv sync`, add tests, and run `make check-ci` before opening a PR.
- **[ControlArena](https://github.com/UKGovernmentBEIS/control-arena)**, the AI control library from the UK AI Security Institute and Redwood Research, takes code and docs through PRs from forks, with Conventional Commits messages, and asks you to run its pytest, pyright and ruff commands before requesting review. Discussion happens on the Inspect community Slack, which you join by submitting a request form linked from the README.

All four repos use a `good first issue` label, so filter their issue trackers by it; if nothing open fits, ask in their community channels. Good starting points are docs fixes for things that confused you in this path, a failing example notebook, or a bug you hit while doing a project. You know these tools from the inside now, which is exactly what makes a first contribution useful.

### Getting feedback

Ask for feedback early, on a plan or a rough draft, not after you've polished everything. A reviewer who spots a confound in your setup on day two saves you a week; the same comment after publication costs you credibility.

Where to find readers: the community you joined in [Finding Opportunities](#/lessons/safety/finding-opportunities), teammates and mentors from a hackathon or part-time program, the Open Source Mechanistic Interpretability Slack linked from the TransformerLens and SAELens READMEs, and the comments on your own LessWrong posts.

Make feedback easy to give. Send a short draft and two or three specific questions: "Is the gap between models convincing given the sample size?" gets a better answer than "Any thoughts?" Keep a simple log of what each reviewer said and what you changed. [Project: Bridge to the Field](#/lessons/safety/project-bridge-to-the-field) asks for exactly this record. When you disagree with a comment, say why in a reply rather than ignoring it; reasoned disagreement is normal and respected.

### Research ethics and responsible disclosure

Some safety findings can cause harm if published carelessly. A working jailbreak against a deployed model, a technique that strips safety training from open weights, or detailed results from a dangerous-capability eval can help an attacker as much as a defender. Information that's risky to spread, even when true, is sometimes called an **infohazard**.

The norm, borrowed from computer security, is **responsible (or coordinated) disclosure**: tell the affected developer first, give them time to fix the problem, and then publish, usually without the exact attack text. Labs have channels for this. Anthropic's [responsible disclosure policy](https://www.anthropic.com/responsible-disclosure-policy) asks for safety issues and jailbreaks to be sent to a dedicated address with enough detail to reproduce them, and asks researchers to coordinate on the timing of public disclosure. OpenAI's [coordinated vulnerability disclosure policy](https://openai.com/policies/coordinated-vulnerability-disclosure-policy) invites reports of vulnerabilities and safety and abuse issues in its systems, and points to its bug bounty programs, including a safety bug bounty, for the details. Check the current version of each policy before you report; they change.

In practice, for the work in this path:

- **Publish rates and methods, not working attacks.** "Our automated red-teaming loop reached a 14% attack success rate against the target" is publishable. The prompts that did it against a production model usually aren't, at least until the developer has had a chance to respond.
- **Keep dangerous-domain details out.** As in Dangerous-Capability Evals, use harmless proxy tasks, and don't publish uplift-relevant content even when your eval found it.
- **Follow terms of service and the law.** Test against your own deployments, sandboxes or programs that invite testing.
- **Be honest about authorship and tools.** Credit teammates, disclose how you used AI assistants, and follow each venue's and program's rules on AI use.

When you're unsure whether something is safe to publish, ask a more experienced researcher before posting, not after.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read Neel Nanda's [How To Become A Mechanistic Interpretability Researcher](https://www.alignmentforum.org/posts/jP9KDyMkchuv6tHwm/how-to-become-a-mechanistic-interpretability-researcher), because its advice on scoping and writing applies to any empirical safety research, not only interpretability.
   - Read "The Big Picture: Learning the Craft of Research", "Stage 2: Practicing Research with Mini-Projects" and "Mentorship, Collaboration and Sharing Your Work". Skim the rest.
1. Read three highly upvoted posts on the [AI Alignment Forum](https://www.alignmentforum.org/) that report an empirical result, to learn the conventions of the venue you'll publish in by seeing them used well.
   - For each, note the title, whether it states the finding, the epistemic status (if any), and how much space goes to limitations. Compare with the shape in [The shape of a research post](#the-shape-of-a-research-post).
1. Browse [Apart Research's past sprint projects](https://apartresearch.com/sprints/projects) and read two recent winners, to see what a strong weekend result looks like and how much is achievable in two days.
1. Practice: scope your next project.
   - Write a one-page plan for a mini-project that extends one of your projects from this path: the question, the experiment, the kill criterion, a time box, and the post title you'd use if it works. Share it with one person from a community and log their feedback.
1. Practice: find a first contribution.
   - Read the contributing guide of [inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals), [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens), [SAELens](https://github.com/decoderesearch/SAELens) or [ControlArena](https://github.com/UKGovernmentBEIS/control-arena). Find one open issue labeled `good first issue` (or a docs gap you hit yourself), set up the repo and run its checks on an untouched branch. For inspect_evals, look for an eval problem you could report with logs instead.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What makes a research question small enough to finish, and what is a kill criterion?](#scoping-a-project-you-can-finish)
- [What parts does a safety research post have, and what is an epistemic status for?](#the-shape-of-a-research-post)
- [What evidence do you need before writing that one thing causes another?](#calibrated-claims)
- [How should you divide a hackathon weekend between experiments and the write-up?](#hackathon-strategy)
- [How do you find out how a safety tool accepts contributions?](#contributing-to-safety-tools)
- [How do you make feedback easy for a busy reviewer to give?](#getting-feedback)
- [What does responsible disclosure mean for a jailbreak you find in a deployed model?](#research-ethics-and-responsible-disclosure)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [The Alignment Forum FAQ](https://www.alignmentforum.org/faq): explains how non-members get posts onto the Forum through LessWrong or the review queue.
- [Apart Research](https://apartresearch.com/): the organization behind the sprints, with its fellowship and research pages.
- [The ControlArena docs](https://control-arena.aisi.org.uk): the documentation for ControlArena, useful before contributing or extending your control eval.
