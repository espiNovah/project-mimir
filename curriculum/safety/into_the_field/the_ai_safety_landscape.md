### Introduction

AI safety is a small field with many organizations and a lot of jargon. This lesson maps it: frontier lab safety teams, government safety and security institutes, evaluation organizations, independent research nonprofits and academic groups. For each type you'll see which agendas from this path it works on, what kind of people it hires, and where its work shows up in public. Knowing the map helps you pick where your skills fit, and it makes the next two lessons, Finding Opportunities and Research in Public, much easier to act on.

A warning before you start: this field changes fast. Organizations launch, merge, rename and change focus within a year. Treat every example here as a starting point to check, not as a ranking or a permanent fact.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Why a map of the field is useful, and why any map goes out of date.
- The main types of organizations and what each does.
- Which agendas from this path each type works on.
- What kinds of roles each type hires for.
- Where research is published and discussed.
- How to keep up without drowning.

### A map, not a ranking

When people first look at AI safety, they often see a blur of acronyms and assume every organization does roughly the same thing. In practice, organizations differ along three axes that matter for you:

1. **Access.** Does the organization train frontier models, get early access to them, or work only with open models and public APIs? Access shapes which research questions it can answer.
1. **Agenda.** Which of the questions from Why AI Safety does it work on: alignment training and oversight, interpretability, evals and red-teaming, control, or robustness and security?
1. **Outputs.** Does it publish papers, ship open-source tools, write evaluation reports for model releases, or advise decision-makers?

The rest of this lesson sorts organizations into five broad types. Real organizations blur these lines: an evaluation nonprofit may also do control research, and a government institute may publish open-source tools. Use the types as a way to ask good questions, not as strict boxes.

For the full, current picture, use the [AISafety.com field map](https://www.aisafety.com/map). It lists hundreds of organizations, programs and resources, tagged by category, and it is kept more up to date than any lesson can be. Policy, governance and advocacy organizations make up a large part of that map; they matter, but this path doesn't cover them.

### Frontier lab safety teams

The companies that train the most capable models, such as Anthropic, Google DeepMind and OpenAI, each have internal teams working on safety. Their names and structures change, but the work usually falls into a few groups:

- **Alignment research:** training methods, scalable oversight, model organisms of misalignment (like Sleeper Agents and the alignment faking work in Goal Misgeneralization and Scheming).
- **Interpretability:** understanding model internals, often at a scale outsiders can't reach.
- **Frontier evals and red-teaming:** the dangerous-capability testing from Dangerous-Capability Evals that feeds system cards and safety policies.
- **Safeguards:** classifiers, monitoring and abuse detection in deployed products, the production version of Guardrails in Production.
- **Security:** protecting weights and infrastructure, as in Securing Models and Training.

What makes lab teams distinctive is **access**: they work on the newest models, with internal tools and large compute budgets. That also means some of their work stays internal. Much of it is published, though, on research blogs such as Anthropic's [Alignment Science Blog](https://alignment.anthropic.com/) and [Transformer Circuits Thread](https://transformer-circuits.pub/), and Google DeepMind's [safety research blog](https://deepmindsafetyresearch.medium.com/).

Lab safety teams hire research scientists and **research engineers**: people who build training and eval infrastructure, run experiments at scale and turn research ideas into working code. Bars are high and competition is intense, but strong engineering is exactly what they test for.

A point worth holding with care: lab safety teams sit inside companies with commercial incentives. People in the field disagree about how much that matters. You don't need to settle it, but you should be able to discuss it calmly in an interview.

### Government safety and security institutes

Since 2023, several governments have set up technical bodies to test and study advanced AI. They are not regulators in the usual sense; their core work is technical evaluation and research.

- The **UK AI Security Institute** (AISI) describes itself as a research organization within the UK's Department for Science, Innovation and Technology, with a mission to equip governments with a scientific understanding of the risks posed by advanced AI. Its [research areas](https://www.aisi.gov.uk/research) include assessing risks to national security and public safety, and developing safeguards, alignment and control methods. It also built Inspect, the eval framework from Building Evals with Inspect.
- In the US, the equivalent center sits within NIST. It is currently the [Center for Advancing Innovation and Standards for Super Intelligence](https://www.nist.gov/caissi) (CAISSI), and has been renamed more than once (most recently from the Center for AI Standards and Innovation), a good example of how quickly names in this field change. It describes leading unclassified evaluations of capabilities with national security implications, such as cybersecurity, biosecurity and chemical weapons.
- Other countries, including Japan, Canada and Singapore, have set up similar bodies, with different sizes and focus.

These institutes work on **evals and red-teaming** most of all, often testing models before release under agreements with developers, plus growing work on safeguards and control. They hire research engineers and research scientists, especially people who can build and run evals. As public bodies, they may have nationality, residency or security-clearance requirements, so check each posting.

### Evaluation organizations

A few independent organizations specialize in evaluating frontier models, often working with labs before a release.

- **[METR](https://metr.org/about)** describes itself as a nonprofit that studies advanced AI agents to assess whether developers might lose control of them. You met its time-horizon measurements in Dangerous-Capability Evals.
- **[Apollo Research](https://www.apolloresearch.ai/)** states its mission as reducing the risk of misaligned AI, with a focus on scheming. Its in-context scheming evaluations appeared in Goal Misgeneralization and Scheming, and it also works on monitoring tools for AI agents.

Evaluation organizations sit at the intersection of the Frontier Evals and AI Control sections of this path. Their outputs are evaluation reports, papers and open-source task suites. They hire research engineers who can build agentic task environments, run models at scale and write careful reports, which is very close to what the Safety Eval Suite project asked of you.

### Independent research nonprofits

Many safety research organizations are nonprofits that don't train frontier models. They work with open-weight models and public APIs, and they can pick agendas that labs underinvest in. A few examples, in their own words:

- **[Redwood Research](https://www.redwoodresearch.org/)** calls itself a nonprofit dedicated to AI safety and security research, and introduced the AI control agenda you studied in AI Control and Monitoring Untrusted Models.
- **[FAR.AI](https://www.far.ai/)** describes itself as a research and education nonprofit; its featured work spans alignment, robustness (such as attacks on layered safety filters) and model evaluations.
- **[EleutherAI](https://www.eleuther.ai/)** describes its work as independent AI research done in the open, including open models and data, interpretability and open-weight safety. Deep Ignorance, the pretraining-data filtering study from Securing Models and Training, was a collaboration between EleutherAI, the UK AI Security Institute and the University of Oxford.

Nonprofits vary a lot in size. Smaller ones often need people who can work independently, scope their own experiments and write them up, which is what Research in Public trains. Many also run fellowships or host visiting researchers, which Finding Opportunities covers.

Safety work also happens at startups that build interpretability, monitoring or evaluation products. Treat them like any other employer: read what they publish and ship.

### Academic groups

Universities host a lot of safety-relevant research, often under other names: robustness, interpretability, machine learning security, or human-AI interaction. Some groups are explicitly safety-focused. For example, the **[Center for Human-Compatible AI](https://humancompatible.ai/)** (CHAI) at UC Berkeley describes itself as a research lab devoted to the theory, practice and policy of beneficial AI.

Academic groups publish at the major machine learning conferences (NeurIPS, ICML, ICLR) and their workshops, and on arXiv. The main route in is a PhD or a research assistant position, but many professors collaborate with outside engineers on open-source tools and replication studies. Academia's advantage is freedom to work on long-term or unfashionable questions; its limit is usually compute and model access.

### Matching agendas to organizations

Here's how the sections of this path line up with the types above. "Main" means it is a common focus for that type; "Some" means several organizations of that type work on it, but it isn't their usual focus; blank means it is rare for that type.

| Path section | Lab safety teams | Government institutes | Evaluation orgs | Research nonprofits | Academic groups |
| --- | --- | --- | --- | --- | --- |
| The Alignment Problem (training, oversight, model organisms) | Main | Some | Some | Main | Main |
| Interpretability | Main | Some | | Main | Main |
| Frontier Evals and Red-Teaming | Main | Main | Main | Some | Some |
| AI Control and Model Security | Main | Main | Some | Main | Some |

Use the table in reverse when you plan your next step. If interpretability was the part of this path you enjoyed most, look first at lab interpretability teams, research nonprofits and academic groups. If you loved building the eval suite, government institutes and evaluation organizations are the closest fit.

Across all types, one thing holds: the [80,000 Hours AI safety technical research review](https://80000hours.org/career-reviews/ai-safety-technical-research/) says the field has a strong need for skilled researchers and engineers, and that strong software engineers can apply for empirical research contributor roles without a machine learning background. Your evals, tracing and infrastructure skills from this curriculum count.

### Where research is published

Most AI safety research is free to read. It appears in a few places, each with its own style:

- **[arXiv](https://arxiv.org/)** preprints are the standard format for papers. Most papers linked in this path are arXiv preprints, and many never go through formal peer review.
- **The [AI Alignment Forum](https://www.alignmentforum.org/)** is where many researchers post work in progress, research agendas and critiques, often with long comment threads by other researchers. Its posts are also visible on **[LessWrong](https://www.lesswrong.com/)**, a broader community forum with more beginner-friendly and more speculative writing.
- **Organization blogs** such as the ones linked above carry research notes, early results and readable summaries of papers.
- **Conference workshops** at NeurIPS, ICML and ICLR often have safety-themed tracks, where early-career researchers publish short papers.

Read these with the calibration habits from Goal Misgeneralization and Scheming. A blog summary is written to be persuasive, a forum post may be a first draft, and a preprint hasn't necessarily been checked by anyone outside the authors. Read the limitations section, look at what the experiments actually measured, and check the comments for critiques.

### Keeping up without drowning

Reading Job Postings gave you a general system in [Staying current without drowning](#/lessons/core/reading-job-postings/staying-current-without-drowning): one digest, a few trusted sources, a weekly deep dive, and building to learn. Here is the safety-specific version of that system:

1. **A safety digest for breadth.** For example, the Center for AI Safety's [AI Safety Newsletter](https://newsletter.safe.ai/). Jack Clark's weekly [Import AI](https://jack-clark.net/) adds wider AI research news with a safety lens.
1. **One or two sources for your lane.** The blog of an organization whose agenda you care about, or a tag on the Alignment Forum, where you can also read the critiques in the comments.
1. **A claim-and-evidence note.** For each piece you read properly, write three sentences in your learning journal: the claim, what the experiment actually measured, and one limitation or open question. This is the calibration habit from Goal Misgeneralization and Scheming, applied every week.
1. **One reproduction a month.** Choose a paper close to your interests and reproduce one figure or result. This is the safety version of building to learn, and it turns reading into the public artifacts Research in Public asks for.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Explore the field map on [AISafety.com](https://www.aisafety.com/) and list five organizations whose work matches what you enjoyed in this path.
   - Use the [field map](https://www.aisafety.com/map) and filter for the "Empirical research" and "Conceptual research" categories. For each organization, note which type from this lesson it is and which path section it matches.
1. Read the 80,000 Hours [AI safety technical research](https://80000hours.org/career-reviews/ai-safety-technical-research/) career review.
   - Focus on the sections about the kinds of roles and how to get started. Write two sentences on whether you'd aim first for a research lead or a research contributor role, and why.
1. Practice: build your personal field map.
   - Make a table (a spreadsheet or `field_map.md`) of 6–10 organizations, covering at least three of the five types. Columns: name, type, main agendas, roles they hire for (from their careers page), one artifact of theirs you read (a paper, post, eval report or tool), and one sentence on what you learned from it.
   - Check every description against the organization's own site, not this lesson, and add the date you checked. You'll use this table in Finding Opportunities and Project: Bridge to the Field.
1. Subscribe to two sources from the [AI Alignment Forum](https://www.alignmentforum.org/) or organization blogs and read them for two weeks.
   - Follow the routine from [Keeping up without drowning](#keeping-up-without-drowning). At the end, look back at your notes and write which source was most useful and which you'll drop.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What three axes help you tell AI safety organizations apart?](#a-map-not-a-ranking)
- [What gives frontier lab safety teams an advantage, and what limits what they publish?](#frontier-lab-safety-teams)
- [What do government safety and security institutes mainly do, and what extra requirements might their roles have?](#government-safety-and-security-institutes)
- [Which path sections are closest to the work of evaluation organizations?](#evaluation-organizations)
- [If interpretability was your favorite part of this path, which types of organizations should you look at first?](#matching-agendas-to-organizations)
- [Why should you read a forum post or preprint differently from a peer-reviewed paper?](#where-research-is-published)
- [What does a sustainable routine for keeping up with the field look like?](#keeping-up-without-drowning)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [LessWrong](https://www.lesswrong.com/): the broader community forum where much safety writing appears.
- [80,000 Hours job board](https://jobs.80000hours.org/): a filterable list of open roles, including many technical AI safety positions.
- Anthropic's [Alignment Science Blog](https://alignment.anthropic.com/): research notes and early results from one lab's alignment team, useful for seeing what lab safety work looks like week to week.
- The UK AI Security Institute's [research page](https://www.aisi.gov.uk/research): a government institute's published evaluations, tools and papers.
