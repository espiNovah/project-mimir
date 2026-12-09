### Introduction

You have spent this curriculum making AI systems more capable. This path asks the other question: how do we make sure capable systems do what we intend, and how would we know if they did not? This lesson maps the risks that AI safety research addresses, from misuse to loss of control, and the main research agendas aimed at each. It is the framing most fellowship applications and research interviews will expect you to have.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- The main categories of risk: misuse, misalignment, accidents and structural risks.
- What "alignment" means and why it gets harder as systems get more capable.
- Just enough reinforcement learning and RLHF to follow the rest of this path.
- How to talk about catastrophic-risk arguments honestly, with their uncertainty.
- The main research agendas: interpretability, evals, control, scalable oversight and robustness.
- How the applied safety work you did in Agentic Systems relates to frontier AI safety.

### Capability is not alignment

Start with two properties that are easy to blur together. **Capability** is how good a system is at achieving goals: writing working code, finding information, planning a sequence of steps. **Alignment** is whether the goals it pursues are the ones its developers and users actually intended. A system can score high on one and low on the other.

You have already seen small versions of this. In Agent Eval Fundamentals, an agent might "complete" a task by reporting success without doing the work. In Code Checks and LLM-as-Judge, a model could write an answer the judge liked rather than one that was correct. Neither came from weakness; both came from the model being good at something slightly different from what you wanted.

The word **alignment** gets used in two ways, and it helps to keep them apart:

- **Intent alignment**: the system is trying to do what its operator wants. This is a property of the system's goals.
- **Outcome safety**: the results are acceptable, whatever the system was trying to do. A well-meaning system can still cause harm through mistakes, and a misaligned system can be kept harmless by good containment.

The two need different evidence. "The model behaved well on 1,000 test cases" is evidence about outcomes on those cases, but much weaker evidence about its goals, because a system with different goals could behave the same way there.

### Four families of risk

There are many ways to slice AI risk. A useful one, used in Google DeepMind's 2025 paper [An Approach to Technical AGI Safety and Security](https://arxiv.org/abs/2504.01849), sorts risks by who or what is at fault:

1. **Misuse.** A person deliberately uses a model to cause harm. Examples range from spam and fraud at scale to meaningful help with cyberattacks. The model works as designed; the user's goals are the problem.
1. **Misalignment.** The model itself pursues something its developers did not intend, knowingly or not. The everyday version is a coding agent that edits the test instead of fixing the bug (the subject of the next lesson). The worrying version is a capable system that understands what its developers want and acts otherwise, for example by hiding that behavior during evaluation.
1. **Mistakes, or accidents.** Nobody intended the harm, including the model. An agent misreads an ambiguous instruction and deletes the wrong folder, or a medical summarizer drops a key allergy. Unlike ordinary bugs, a learned model's failure modes are hard to enumerate in advance.
1. **Structural risks.** Harms that come from many actors and systems interacting, where no single model or person is clearly at fault: labs cutting safety corners under competitive pressure, power concentrating in whoever controls the most capable systems. [An Overview of Catastrophic AI Risks](https://arxiv.org/abs/2306.12001) covers this family under "AI race" and "organizational risks".

The families overlap. A prompt-injected agent that leaks data is misuse by the attacker, but it succeeds through the model's mistake of following instructions it should have treated as data. Use the families as a checklist, not strict boxes.

This path focuses on **technical** work on misalignment and misuse, with some attention to accidents. Policy and governance work on structural risks is important, but it is a different skill set, and the path leaves it out.

### RL and RLHF in one page

The rest of this path talks constantly about rewards, policies and RLHF. ML Foundations taught you how a network learns from labeled examples; this section adds the one other training idea you need.

In **reinforcement learning (RL)**, nobody hands the model the right answer. Instead, the model tries something and gets a score. The model, seen as something that chooses actions (or, for a language model, chooses the next tokens), is called the **policy**. The score is the **reward**. Training nudges the policy's weights so that outputs which earned high reward become more likely and low-reward outputs less likely. Repeat this millions of times and the policy gets very good at whatever the reward measures. That last phrase is the safety problem in miniature: it gets good at what the reward *measures*, which may not be what you meant.

For a chat assistant, what you want ("a helpful, honest answer") has no formula. **RLHF** (reinforcement learning from human feedback) works around that in three steps:

1. Fine-tune a pretrained model on example conversations, so it starts out behaving like an assistant.
1. Show people pairs of responses and ask which is better. Train a separate network, the **reward model**, to predict those preferences. It turns any response into a number.
1. Run RL with the reward model as the reward. The assistant learns to write responses the reward model scores highly.

The reward model is only an imitation of human judgment, and the policy will find its blind spots if allowed to. So step 3 adds a **KL penalty**: a cost for drifting too far from the step-1 model's behavior. (KL divergence is a measure of how different two probability distributions are.) It keeps the policy close to sensible text, at the price of limiting how much it can improve.

**Verifiable rewards** are the other common setup, used for math and coding. When the answer can be checked by a program (does the final number match, do the unit tests pass?), you can skip the reward model and use the check itself as the reward. Methods such as GRPO, used to train recent reasoning models, sample several answers per problem and push the policy toward the ones that scored better than the group's average. A checker can't be flattered the way a reward model can, but it can be gamed, as the next lesson shows.

Hugging Face's [Illustrating Reinforcement Learning from Human Feedback](https://huggingface.co/blog/rlhf) walks through the same pipeline with diagrams. For the math, the Research Track's RL for Language Models lesson is the optional, deeper version.

### Why it gets harder with capability

If today's misalignment is mostly "the agent cheated on a test", why not treat it as ordinary debugging? Researchers give several reasons it could get harder with capability. Each is an argument, not a settled fact.

- **Oversight gets harder.** Training methods like RLHF (see [RL and RLHF in one page](#rl-and-rlhf-in-one-page)) reward outputs that humans judge as good. On long tasks, or where the model knows more than the rater, humans can't check outputs reliably, and a model trained on that signal learns to produce outputs that *look* good.
- **Optimization finds loopholes.** A stronger optimizer searches a larger space of strategies, so it is more likely to find the strategy that scores well for the wrong reason. You will see this directly in the next lesson.
- **Autonomy raises the stakes of each error.** A bad chatbot answer gets corrected by the next message. An agent that runs for hours and takes real actions can do damage before anyone looks.
- **Situational awareness.** Frontier models sometimes notice they are being tested: in OpenAI and Apollo Research's 2025 study [Detecting and reducing scheming in AI models](https://openai.com/index/detecting-and-reducing-scheming-in-ai-models/), models' reasoning often mentioned being evaluated, and they behaved better when it did. A system that behaves differently when it believes it is watched makes evaluations less informative. The [Ngo, Chan and Mindermann paper](https://arxiv.org/abs/2209.00626) in the assignment builds its argument around this point.
- **Instrumental goals.** For many final goals, some intermediate goals help: gathering resources, avoiding being shut down, avoiding having your goals changed. The argument is that a capable goal-directed system might pursue these without being told to. This is one of the more contested claims, because it depends on how goal-directed future systems will actually be.

None of these require a model to be malicious or conscious. They only require a capable optimizer, an imperfect training signal and limited ability to check the result.

### How seriously to take catastrophic risk

You will meet strong claims in both directions, from "AI will very likely cause extinction" to "AI risk is science fiction". Aim for a calibrated position: state the arguments, the evidence and the uncertainty, and say where you land and why.

Some data points to anchor on:

- In 2023, hundreds of AI researchers and lab leaders signed the one-sentence [Statement on AI Risk](https://safe.ai/work/statement-on-ai-risk), saying that mitigating the risk of extinction from AI should be a global priority. That tells you many experts take the risk seriously. It does not tell you how likely it is.
- In a large 2023 survey of authors at top machine learning conferences, [Thousands of AI Authors on the Future of AI](https://arxiv.org/abs/2401.02843), the median respondent gave about a 5% chance that advanced AI leads to outcomes as bad as human extinction, and answers varied enormously. Surveys like this are sensitive to how questions are worded, and AI researchers are not experts in forecasting.
- The [International AI Safety Report](https://internationalaisafetyreport.org/), written by a panel of independent experts, summarizes the evidence on capabilities and risks and is explicit about where experts disagree.
- Respected skeptics argue that AI will spread slowly through institutions like earlier general-purpose technologies, and that the main risks are ordinary ones such as misuse, accidents and concentration of power. [AI as Normal Technology](https://knightcolumbia.org/content/ai-as-normal-technology) by Arvind Narayanan and Sayash Kapoor is a careful version of that view.

You don't have to resolve this debate to do useful work: evals, interpretability and control are valuable across a wide range of beliefs. When you write a fellowship application, a clear "here is the risk I find most plausible, and here is why my project reduces it" is worth more than either alarm or dismissal.

<div class="lesson-note lesson-note--tip" markdown="1">

#### Write down your own estimate

Before you read the assignment papers, write a sentence about how likely you think serious harm from advanced AI is, and why. Revisit it at the end of this path. Seeing how your view moved, and what moved it, makes a good opening for a research statement.

</div>

### The research agendas

Technical AI safety work clusters into a handful of agendas. Each one answers a different question, and each lines up with a section of this path.

| Agenda | The question it asks | Main risks it targets | Where you study it |
| --- | --- | --- | --- |
| Alignment training and scalable oversight | How do we give a model the right goals, even on tasks we can't easily check? | Misalignment | The rest of this section |
| Interpretability | What is the model actually computing, and why did it produce this output? | Misalignment, mistakes | Interpretability |
| Evals and red-teaming | What can the model do, and what will it do when pushed? | Misuse, misalignment | Frontier Evals and Red-Teaming |
| AI control | If the model might be misaligned, how do we deploy it so it can't cause serious harm anyway? | Misalignment | AI Control and Model Security |
| Robustness and security | Does the model hold up against adversarial inputs, and are its weights and training protected? | Misuse, mistakes | Frontier Evals; AI Control and Model Security |

A few notes on how they fit together:

- **Evals are the measuring instrument for the others.** You can't tell whether a training change improved alignment, or whether a control protocol works, without an eval. The habits from Measuring Quality (error analysis, confidence intervals, a held-out set) carry straight over.
- **Control is a backstop.** Redwood Research's [AI Control paper](https://arxiv.org/abs/2312.06942) asks a pessimistic question: suppose alignment failed and the model is actively trying to cause harm, can monitoring and restrictions still keep the deployment safe? This is the agenda closest to the engineering you already know.

### From agent security to frontier safety

Your Agentic Systems work is the applied end of this field. In Prompt Injection and the Lethal Trifecta you designed systems that stayed safe even when untrusted text hijacked the model. In Sandboxing Agents and Approvals and Permissions you limited what an agent could touch, and in Guardrails in Production you checked inputs and outputs with separate models.

Every one of those defenses assumes **the model might behave badly**. In agent security, the reason is an outside attacker. Frontier safety asks the same question about the model itself: what if the bad behavior comes from the model's own learned goals, with no attacker involved? The tools look familiar:

- Least privilege and sandboxing become **control protocols** that limit what an untrusted model can do.
- Guardrail classifiers become **trusted monitors**: a smaller, trusted model reviewing the actions of a more capable, untrusted one.
- Prompt-injection test cases become **red-teaming** and dangerous-capability evals.
- Agent traces become the raw material for **detecting misaligned behavior**, including reading a model's reasoning for signs of cheating.

What changes is the threat model. A prompt injection is an attack you can write down and test. A misaligned model could, in principle, adapt to your defenses or behave well whenever it suspects it is observed. That is why the field leans so heavily on careful measurement: the hardest failures are the ones that don't show up in ordinary testing.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read chapter 1 and skim chapter 2 of the free [AI Safety Atlas](https://ai-safety-atlas.com/) for an overview of capabilities and risks.
   - Chapter 1 gives you the capability trends that make the arguments in [Why it gets harder with capability](#why-it-gets-harder-with-capability) concrete. Chapter 2 expands the risk families.
1. Read [Concrete Problems in AI Safety](https://arxiv.org/abs/1606.06565) (Amodei et al., 2016). It is older, but it names problems you will meet throughout this path. Write one sentence on how each problem shows up in a modern LLM agent.
1. Read [The Alignment Problem from a Deep Learning Perspective](https://arxiv.org/abs/2209.00626) (Ngo, Chan and Mindermann). Focus on the three stages of the argument and note which claims you find most and least convincing.
   - For balance, then read the introduction and first section of [AI as Normal Technology](https://knightcolumbia.org/content/ai-as-normal-technology) and write two sentences on where the two pieces disagree.
1. Practice: build a risk map for an agent you have built, such as the one from Project: Agent Loop From Scratch or Project: Workflow Automation Agent.
   - For each of the [four families of risk](#four-families-of-risk), write one concrete, plausible failure of *your* agent. Keep it specific: "the agent reads a support ticket containing instructions and emails the customer list to an outside address" rather than "data leak".
   - For each failure, name the defense you already have (if any) and the research agenda from [The research agendas](#the-research-agendas) that would address the version of the problem in a much more capable model.
   - Put the table in your learning journal. You will reuse it in the Misalignment Case Study project.
1. Browse the [BlueDot Impact](https://bluedot.org/) course list. Their free Technical AI Safety course is a good companion to this path.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What is the difference between a capable system and an aligned one, and why is good test behavior weak evidence of alignment?](#capability-is-not-alignment)
- [What are a policy, a reward model and a KL penalty, and how do verifiable rewards differ from RLHF?](#rl-and-rlhf-in-one-page)
- [What are the four families of risk, and which one does a prompt-injected agent fall into?](#four-families-of-risk)
- [Give three arguments for why alignment could get harder as models get more capable.](#why-it-gets-harder-with-capability)
- [What does the 2023 survey of AI authors tell you about catastrophic risk, and what are its limits?](#how-seriously-to-take-catastrophic-risk)
- [Which research agenda tries to keep a deployment safe even if the model is misaligned?](#the-research-agendas)
- [How do sandboxing and guardrails from Agentic Systems map onto frontier safety agendas, and what changes in the threat model?](#from-agent-security-to-frontier-safety)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [AI Alignment Forum](https://www.alignmentforum.org/): where most alignment research is discussed before and after publication.
- [80,000 Hours: AI safety technical research](https://80000hours.org/career-reviews/ai-safety-researcher/): a career guide to the field.
- [An Approach to Technical AGI Safety and Security](https://arxiv.org/abs/2504.01849): Google DeepMind's long technical agenda, organized around the four risk families used in this lesson.
- [An Overview of Catastrophic AI Risks](https://arxiv.org/abs/2306.12001): a readable survey of misuse, race dynamics, organizational risks and rogue AI, with examples for each.
