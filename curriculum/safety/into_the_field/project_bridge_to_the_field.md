### Introduction

This project turns the AI Safety path into a real step into the field. You'll produce one public research artifact, get feedback on it from someone in an AI safety community, and then use it, with your other projects from this path, in an actual application to a program, fellowship, hackathon follow-on, job or grant.

It brings together the three Into the Field lessons. [The AI Safety Landscape](#/lessons/safety/the-ai-safety-landscape) helped you pick a lane, [Finding Opportunities](#/lessons/safety/finding-opportunities) gave you the directories and the tracker, and [Research in Public](#/lessons/safety/research-in-public) taught you to scope, write up and contribute. The measure of success is a finished public artifact and a submitted application. Getting in is not the measure: acceptance rates for many programs are low, and a rejection usually says more about the number of applicants than about you.

### Before you start

- Create a new repo named `mimir-bridge-to-the-field` as a `uv` project, with `pytest` and `ruff` as dev dependencies. It holds your plan, tracker, feedback record and retrospective. The artifact itself can live elsewhere (a post, a hackathon page, a PR in someone else's repo) as long as this repo links to it.
- Copy `tracker.py` and your `opportunities.csv` from [Finding Opportunities](#/lessons/safety/finding-opportunities). Update the CSV with what's open now: check the live listings on the program sites, not last month's notes.
- Choose one route for your artifact. Pick the one that matches your lane and the opportunity you're aiming at:
   - **Hackathon entry.** Enter an [Apart Research sprint](https://apartresearch.com/sprints) or a similar research hackathon listed on AISafety.com or AI Safety Bridge, and submit a write-up with question, method, findings and limitations. Prepare as Hackathon strategy in Research in Public describes.
   - **Contribution to a safety tool.** Follow the tool's current `CONTRIBUTING.md`. For [inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals), which takes pull requests only from pre-approved contributors, the artifact is a well-documented issue that reports an eval problem with `.eval` logs showing it. For tools that take outside pull requests, such as TransformerLens, SAELens or ControlArena, the artifact is a pull request, ideally merged. Rules change, so read the guide again before you start.
   - **Research post.** Extend one of this path's four projects, [Misalignment Case Study](#/lessons/safety/project-misalignment-case-study), [Find and Steer a Feature](#/lessons/safety/project-find-and-steer-a-feature), [A Safety Eval Suite](#/lessons/safety/project-safety-eval-suite) or [A Control Eval](#/lessons/safety/project-control-eval), with one new, scoped question, and publish it on LessWrong (optionally submitting it to the Alignment Forum), keeping the canonical copy on your own site or in a Git repo.
- Pick at least one real opportunity whose deadline you can meet, or one with rolling applications. Focus on technical opportunities; policy and governance programs exist but are outside this path.
- Keep personal details private throughout. Nothing in the public repo should include your address, phone number, references' contact details or private application answers you'd rather not share.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Write `PLAN.md` before you start the artifact. State the route, the artifact's question or scope in one or two sentences, a time box and a kill criterion (Scoping a project you can finish in Research in Public), the opportunity you'll apply to with its deadline and entry bar, and two sentences on how the artifact strengthens that application.
1. Run `tracker.py` on your updated `opportunities.csv` and commit both. The CSV needs at least ten real opportunities with links to the programs' own pages. Add a `fit_reason` column, and fill it in for the opportunity you chose and for at least two you decided against, saying why in one sentence each.
1. Add pytest tests for the tracker in `tests/`: a blank deadline and `Rolling` both count as rolling, `Low` and `low` give the same entry bar, `evals; python` matches the skill `evals`, and a past deadline is dropped. The past-deadline filter lives in `main()`, so either factor it into a small function such as `open_rows(rows, today)` and test that, or call `main()` with arguments and check the printed output with pytest's `capsys` fixture. Fix the script if any test fails.
1. Produce the artifact and make it public.
   - **Hackathon:** submit before the deadline, then publish a cleaned-up version of the write-up and the code.
   - **Tool contribution:** talk to maintainers before writing code where the guide asks for it, run the project's own checks, and respond to review. If the pull request isn't merged by the time you apply, link it with its review status, and say so honestly in the application.
   - **Research post:** follow The shape of a research post: a title that states the finding, a TL;DR with numbers, an epistemic status, setup, results with confidence intervals, limitations and next steps.
1. Get feedback from at least one person in an AI safety community: a hackathon teammate or judge, a maintainer, someone from a community on AISafety.com, or an advising call. Send a short draft with two or three specific questions. Record what they said and what you changed in `FEEDBACK.md`, including suggestions you decided not to take and why. Ask their permission before quoting them by name; otherwise describe them by role.
1. Write and submit your application. Lead with evidence: link the artifact and your strongest projects from this path, and answer each question specifically for that program. Follow the program's rules exactly, including any rule against AI-written answers. In `APPLICATION.md`, record the program, the round, the date you submitted, which artifacts you linked and why, and what the application asked for. Don't paste answers you'd rather keep private.
1. Write `RETROSPECTIVE.md`: what you learned from producing the artifact and from applying, what you'd do differently, and your next three targets from the tracker, at least one at a different entry bar from this one, each with its deadline (or "rolling") and the evidence you'll use or still need to build.
1. Push the repo to GitHub with a README that links the artifact in its first line, summarizes the route and the result in three sentences, and links `PLAN.md`, `FEEDBACK.md`, `APPLICATION.md` and `RETROSPECTIVE.md`.

#### Evidence

- A public link to the artifact at the top of the README: the hackathon submission, the issue with logs, the pull request (with its status), or the published post.
- A GitHub Actions workflow runs `ruff check` and `pytest` on every push to this repo, and the latest run on `main` passes. Show its status badge at the top of the README. (Linting, Formatting and CI)
- If the artifact contains code of yours, its repo keeps the same bar: pytest tests and a passing ruff-and-pytest workflow with a badge. If that code calls models, it also keeps the evidence the earlier safety projects require: saved traces or logs of the model calls, an eval score reported with a 95% confidence interval, and at least one injection-style test on any grader, judge or monitor (an input that tries to talk it into the wrong verdict) with its result. A contribution to someone else's tool follows that project's own checks instead.
- `opportunities.csv` and `tracker.py`, with the chosen opportunity's row and the `fit_reason` entries.
- `FEEDBACK.md`, recording who gave feedback (by role if they prefer), what they said, and what you changed.
- `APPLICATION.md`, confirming you submitted: program, round, date and the evidence you linked, with no personal details.
- `RETROSPECTIVE.md`, with your next three targets and their deadlines.

#### Extra credit

- Apply to a second opportunity with a different entry bar, and compare what each asked for.
- Turn the feedback into a second version of the artifact, and note what changed between versions.
- Mentor someone starting the AI Safety path, or run a reading group for one of its sections.

</div>

### Submitting your work

A strong submission is a real, public piece of work used in a real application. A reader of your README can open the artifact in one click and see within a minute what question it asked and what it found, stated with honest confidence. The feedback record shows you changed something because of another person's view, and the application shows that you led with evidence rather than enthusiasm. The retrospective is specific enough that you could pick up your next target tomorrow. Getting in is not the measure of success here; a finished artifact, honest feedback and a clear plan for what comes next are. When you reach Getting Hired later in the curriculum, reuse this artifact as a case study on your portfolio site.
