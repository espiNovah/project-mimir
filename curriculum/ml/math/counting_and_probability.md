### Introduction

You ask a model to write a function five times and keep the first answer that passes the tests. How often will that work? You test a new prompt on five random items from your eval set, and they all pass. How likely is that if the five you drew happened to be the easy ones? A moderation classifier flags a message as harmful. What are the odds it really is?

Each of these is a counting question. Probability, for most of what an AI engineer does, comes down to counting the outcomes you care about and dividing by all the outcomes that could have happened. This lesson teaches the counting tools that make that easy, then uses them on the questions above. You met conditional probability and Bayes' rule as ideas in [Matrices and Probability](#/lessons/ml/matrices-and-probability). Here you'll put numbers through them, and you'll finish by writing a short simulation that checks every answer, a habit that catches more mistakes than any formula.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- The multiplication principle for counting combinations of choices.
- Permutations and combinations, and how to tell which one a question needs.
- Probability as favorable outcomes divided by equally likely outcomes.
- The complement trick for "at least one", and the pass@k metric.
- The difference between independent and mutually exclusive events.
- Bayes' rule worked with a table of 10,000 cases, and the base-rate fallacy.
- The binomial distribution, and checking answers with a Monte Carlo simulation.

### The multiplication principle

Suppose you want to compare prompt setups. You have 3 system prompts, 4 sets of few-shot examples and 2 temperature settings. How many distinct setups is that?

For each of the 3 system prompts you can pick any of the 4 example sets, which gives 12 pairs. For each of those 12 pairs you can pick either temperature, which gives 24. This is the **multiplication principle**: if one choice has $a$ options and a second, separate choice has $b$ options, there are $a \times b$ ways to make both choices. It extends to any number of choices.

$$
\begin{aligned}
3 \text{ system prompts} \times 4 \text{ example sets} \times 2 \text{ temperatures} &= 24 \text{ setups} \\
24 \text{ setups} \times 100 \text{ eval items} &= 2{,}400 \text{ API calls}
\end{aligned}
$$

Experiment grids grow by multiplication, and so do their costs: add one more option with 3 values and 2,400 calls become 7,200. Multiply it out before you launch a sweep.

### Does order matter

Now you have 20 candidate examples for a few-shot prompt and room for 3. How many ways can you fill the prompt?

The first slot has 20 options. Once you've used one example, the second slot has 19, and the third has 18. By the multiplication principle that's $20 \times 19 \times 18 = 6{,}840$ ordered arrangements. An ordered selection like this is a **permutation**. Picking $k$ items in order from $n$ is written $P(n, k)$:

$$
P(n, k) = \frac{n!}{(n - k)!}
\qquad
P(20, 3) = 20 \times 19 \times 18 = 6{,}840
$$

*In words: multiply $n$ by each smaller number until you have filled all $k$ slots.*

Here $n!$ ("n factorial") means $n \times (n - 1) \times \cdots \times 1$, so $4! = 24$.

But perhaps you only care *which* three examples go in, not their order. Each group of 3 shows up in the 6,840 count once for every way to order it, which is $3! = 6$ times. Divide that out and you get the number of **combinations**, unordered selections, written $C(n, k)$ and read "n choose k":

$$
C(n, k) = \frac{n!}{k!\,(n - k)!}
\qquad
C(20, 3) = \frac{6{,}840}{6} = 1{,}140
$$

*In words: count the ordered picks, then divide by the number of ways to shuffle each group, because order no longer counts.*

So before counting anything, ask one question: **does order matter?** If swapping two picks gives a different result (a ranking, a sequence, roles like "first example" and "last example"), count permutations. If swapping gives the same result (a team, a sample of eval items, a hand of cards), count combinations.

Few-shot prompts show why the question deserves thought. On paper, examples form a set, but models are sensitive to example order, so a prompt search may genuinely have 6,840 candidates, not 1,140.

Python's `math` module does this arithmetic for you:

```python
# counting.py: count prompt variants and few-shot picks with the standard library.
import math

# Multiplication principle: 3 system prompts x 4 few-shot sets x 2 temperatures.
configs = 3 * 4 * 2
print(f"configs: {configs}, API calls on 100 items: {configs * 100}")

# 20 candidate examples, 3 slots in the prompt.
print(f"ordered (perm): {math.perm(20, 3)}")      # 20 * 19 * 18
print(f"unordered (comb): {math.comb(20, 3)}")    # perm / 3!
print(f"check: {math.perm(20, 3) // math.factorial(3)}")

# A 50-item eval set with 10 hard items. Draw 5 at random for a smoke test.
total = math.comb(50, 5)
no_hard = math.comb(40, 5)                          # all 5 from the 40 easy items
two_hard = math.comb(10, 2) * math.comb(40, 3)      # 2 of the hard, 3 of the easy
print(f"possible samples: {total}")
print(f"P(no hard items):      {no_hard / total:.3f}")
print(f"P(at least one hard):  {1 - no_hard / total:.3f}")
print(f"P(exactly two hard):   {two_hard / total:.3f}")
```

```text
configs: 24, API calls on 100 items: 2400
ordered (perm): 6840
unordered (comb): 1140
check: 1140
possible samples: 2118760
P(no hard items):      0.311
P(at least one hard):  0.689
P(exactly two hard):   0.210
```

The last four lines are the next section.

### Probability as counting

When every outcome is equally likely, the probability of an event is:

$$
P(\text{event}) = \frac{\text{number of favorable outcomes}}{\text{total number of outcomes}}
$$

Roll a fair die: 3 of the 6 faces are even, so $P(\text{even}) = 3/6 = 1/2$. The words **equally likely** matter: "pass or fail" has two outcomes, but that doesn't make each one $1/2$.

Here is the smoke-test question from the introduction. Your eval set has 50 items, 10 of which you've labeled hard. To get a quick signal on a new prompt, you draw 5 items at random. A random draw makes every group of 5 equally likely, and order doesn't matter, so the total is $C(50, 5) = 2{,}118{,}760$ possible samples.

How many of those contain no hard items? All 5 must come from the 40 easy ones: $C(40, 5) = 658{,}008$. Divide:

$$
P(\text{no hard items}) = \frac{C(40, 5)}{C(50, 5)} = \frac{658{,}008}{2{,}118{,}760} = 0.311
$$

Almost a third of the time, your smoke test never touches the hard cases, and "5 out of 5 passed" tells you nothing about them. When a count needs items from two groups, multiply the choices within each group. Exactly 2 hard items means choosing 2 of the 10 hard and 3 of the 40 easy: $C(10, 2) \times C(40, 3) = 45 \times 9{,}880 = 444{,}600$ samples, a probability of 0.210.

This is one reason the [Eval Statistics](#/lessons/core/eval-statistics) lesson pushed you toward larger samples, and why some teams use **stratified sampling**: drawing a fixed number from each labeled group, so the hard cases can't be skipped by chance.

### The complement trick

"At least one" questions are awkward to count directly. At least one hard item means exactly one, or exactly two, and so on up to five. Instead, count the opposite. The **complement** of an event is everything where it doesn't happen, and the two probabilities add up to 1:

$$
P(\text{at least one}) = 1 - P(\text{none})
$$

*In words: work out the chance that it never happens, and take that away from 1.*

So $P(\text{at least one hard item}) = 1 - 0.311 = 0.689$.

The trick is most useful with repeated tries. Roll a die 4 times. Each roll misses a six with probability $5/6$, and when the rolls don't affect each other you multiply: $P(\text{no sixes}) = (5/6)^4 = 625/1296$. So $P(\text{at least one six}) = 1 - 625/1296 = 671/1296$, about 0.518. A common mistake is to add the chances, $4 \times 1/6 = 0.667$. Adding fails because it counts runs with two sixes twice, and with 7 rolls it would give a "probability" above 1.

Code generation benchmarks use exactly this. **pass@k** is the probability that at least one of $k$ sampled answers passes the tests. If each sample passes with probability $p$, independently:

$$
\text{pass@}k = 1 - (1 - p)^k
\qquad
p = 0.3,\ k = 5: \quad 1 - 0.7^5 = 1 - 0.168 = 0.832
$$

*In words: the chance that all $k$ tries fail is $(1 - p)^k$; everything else is a run where at least one passes.*

A model that solves a problem 30% of the time per try solves it 83% of the time with five tries and a test suite to pick the winner. That's the case for generate-and-test loops, and the reason to check which $k$ a reported score uses.

In practice you don't know $p$. The [HumanEval paper](https://arxiv.org/abs/2107.03374) that introduced pass@k estimates it from real samples: generate $n$ answers, count the $c$ that pass, and ask what fraction of all possible groups of $k$ contains at least one passing answer. That's the smoke-test calculation again, with failures playing the role of easy items:

```python
# pass_at_k.py: chance that at least one of k samples passes.
import math


def pass_at_k_independent(p: float, k: int) -> float:
    """Each sample passes with probability p, independently."""
    return 1 - (1 - p) ** k


def pass_at_k_unbiased(n: int, c: int, k: int) -> float:
    """Estimate from n real samples, c of which passed (Chen et al., 2021)."""
    if n - c < k:
        return 1.0  # too few failures to fill k slots: some pick must pass
    return 1 - math.comb(n - c, k) / math.comb(n, k)


for k in [1, 3, 5, 10]:
    print(f"p=0.3, pass@{k:<2} = {pass_at_k_independent(0.3, k):.3f}")

print(f"n=10, c=3, pass@5 = {pass_at_k_unbiased(10, 3, 5):.3f}")
print(f"n=200, c=60, pass@5 = {pass_at_k_unbiased(200, 60, 5):.3f}")
```

```text
p=0.3, pass@1  = 0.300
p=0.3, pass@3  = 0.657
p=0.3, pass@5  = 0.832
p=0.3, pass@10 = 0.972
n=10, c=3, pass@5 = 0.917
n=200, c=60, pass@5 = 0.836
```

With only 10 samples the estimate (0.917) differs from the formula (0.832), because picking 5 of 10 without putting them back is not the same as 5 fresh tries. With 200 samples, the number the paper itself uses, it gets close. The paper computes this per problem and then averages across problems.

### Independent or mutually exclusive

Two words get confused constantly, and they mean nearly opposite things.

Events are **independent** when knowing one happened doesn't change the probability of the other. Then $P(A \text{ and } B) = P(A) \cdot P(B)$. Say an output fails a format check 10% of the time and fails an LLM judge 20% of the time, and the two failures are independent. The chance it fails both is $0.1 \times 0.2 = 0.02$, and the chance it fails at least one is $1 - 0.9 \times 0.8 = 0.28$.

Events are **mutually exclusive** when they can't both happen. Then $P(A \text{ and } B) = 0$, and $P(A \text{ or } B) = P(A) + P(B)$. A single-label classifier that tags 40% of emails "billing" and 30% "bug" tags 70% as one or the other, because no email gets both tags.

For events that overlap, the general rule subtracts the overlap so it isn't counted twice:

$$
P(A \text{ or } B) = P(A) + P(B) - P(A \text{ and } B)
\qquad
0.1 + 0.2 - 0.02 = 0.28
$$

*In words: add the two chances, then take away the overlap so the cases where both happen aren't counted twice.*

Mutually exclusive events (that can each actually happen) are never independent: if an email is tagged "billing", you know for certain it isn't tagged "bug". So never add probabilities for "or" unless the events can't overlap, and never multiply for "and" unless you have a reason to believe they're independent.

That reason is often missing. The pass@k formula above assumes each sample is an independent try with the same $p$. Across a benchmark that's false: some problems are hard for every sample, so failures cluster. If you average $p$ over a benchmark and plug it into $1 - (1 - p)^k$, you'll overstate pass@k. That's why the paper estimates per problem.

### Bayes with real numbers

A moderation classifier screens user messages for harmful content. About 1% of messages are actually harmful. The classifier catches 95% of harmful messages (its recall), and it wrongly flags 2% of safe ones (its false positive rate). It flags a message. What's the probability the message is harmful?

Most people guess something near 95%. The easiest way to apply Bayes' rule is a **natural-frequency table**: imagine a round number of cases, say 10,000 messages, and count.

- 1% are harmful: 100 messages. The classifier catches 95% of them, so 95 are flagged and 5 slip through.
- The other 9,900 are safe. It flags 2% of them: 198 false alarms. The remaining 9,702 pass.

| | flagged | not flagged | total |
| --- | --- | --- | --- |
| **harmful** | 95 | 5 | 100 |
| **safe** | 198 | 9,702 | 9,900 |
| **total** | 293 | 9,707 | 10,000 |

Now keep only the flagged column. 293 messages were flagged and 95 of them are harmful:

$$
P(\text{harmful} \mid \text{flagged}) = \frac{95}{293} = 0.324
$$

About one flag in three is real. The classifier isn't bad; the problem is that safe messages outnumber harmful ones 99 to 1, so even a small error rate on the big group produces twice as many false alarms as true catches. Ignoring the base rate and trusting the 95% is called the **base-rate fallacy**.

You've seen this number before under another name. $P(\text{harmful} \mid \text{flagged})$ is the classifier's **precision**, from [Eval Statistics](#/lessons/core/eval-statistics), and the table is a confusion matrix with counts filled in. Bayes' rule is how precision depends on the base rate, which is why the same classifier behaves very differently on different traffic. Run it on a queue where 10% of messages are harmful (say, ones users already reported) and the table becomes 950 true flags against 180 false ones: precision $950 / 1{,}130 = 0.841$. Same model, very different flag quality.

The formula version gives the same answer, with the flagged total in the denominator:

$$
\begin{aligned}
P(\text{harmful} \mid \text{flagged}) &= \frac{0.95 \times 0.01}{0.95 \times 0.01 + 0.02 \times 0.99} \\[4pt]
&= \frac{0.0095}{0.0293} = 0.324
\end{aligned}
$$

*In words: of all the flags, true catches plus false alarms, the fraction that are true catches.*

So when you design a review queue, budget human reviewers for the false alarms too.

### The binomial distribution

You run a model on 20 eval items. If its true pass rate is 80% and each item is an independent try, how likely is each score?

One particular sequence with exactly 16 passes and 4 fails has probability $0.8^{16} \times 0.2^4$. But the 16 passes could fall on any 16 of the 20 items, and order doesn't matter, so there are $C(20, 16) = 4{,}845$ such sequences. Multiply:

$$
\begin{aligned}
P(\text{exactly } k \text{ passes out of } n) &= C(n, k) \cdot p^k \, (1 - p)^{n - k} \\[4pt]
P(16 \text{ of } 20) &= 4{,}845 \times 0.8^{16} \times 0.2^4 = 0.218
\end{aligned}
$$

*In words: the chance of one particular run with $k$ passes, times the number of ways those $k$ passes could be arranged.*

That is the **binomial distribution**: the number of successes in $n$ independent tries that each succeed with probability $p$. It's the distribution behind the standard error you used in Eval Statistics.

```python
# binomial.py: how a 20-item eval score spreads when the true pass rate is 80%.
import math


def binom_pmf(k: int, n: int, p: float) -> float:
    """P(exactly k passes out of n), each passing with probability p."""
    return math.comb(n, k) * p**k * (1 - p) ** (n - k)


n, p = 20, 0.8
for k in range(12, 21):
    prob = binom_pmf(k, n, p)
    print(f"{k:2}/20  {prob:.3f}  {'#' * round(prob * 100)}")

at_most_14 = sum(binom_pmf(k, n, p) for k in range(0, 15))
print(f"P(score <= 14/20) = {at_most_14:.3f}")
print(f"total probability = {sum(binom_pmf(k, n, p) for k in range(n + 1)):.3f}")
```

```text
12/20  0.022  ##
13/20  0.055  #####
14/20  0.109  ###########
15/20  0.175  #################
16/20  0.218  ######################
17/20  0.205  #####################
18/20  0.137  ##############
19/20  0.058  ######
20/20  0.012  #
P(score <= 14/20) = 0.196
total probability = 1.000
```

Even the most likely score, 16 out of 20, happens only about a fifth of the time. And a model that is truly 80% good scores 70% or worse about one run in five. If you changed a prompt and the score dropped from 16 to 14, the binomial says that's well within normal noise.

### Checking answers by simulation

Every formula here rests on assumptions, and every hand calculation can hide a slip. A **Monte Carlo simulation** checks both: play out the random process many times in code and count how often the event happens. If the frequency is close to your answer, trust it. If not, the math or your model of the situation is wrong.

Python's `random` module is enough. Seed the generator so the run is reproducible, a habit you'll need again when you train models:

```python
# monte_carlo.py: check the lesson's answers by simulating them.
import random

rng = random.Random(42)  # seeded, so every run prints the same numbers
TRIALS = 100_000

# 1. Smoke test: 5 items from a 50-item set where items 0-9 are hard.
no_hard = sum(
    all(i >= 10 for i in rng.sample(range(50), 5)) for _ in range(TRIALS)
)
print(f"P(no hard items)  sim {no_hard / TRIALS:.3f}   exact 0.311")

# 2. pass@5 when each sample passes with probability 0.3.
hits = sum(
    any(rng.random() < 0.3 for _ in range(5)) for _ in range(TRIALS)
)
print(f"pass@5            sim {hits / TRIALS:.3f}   exact 0.832")

# 3. Moderation: 1% harmful, 95% caught, 2% of safe messages flagged.
flagged = flagged_harmful = 0
for _ in range(TRIALS):
    harmful = rng.random() < 0.01
    flag = rng.random() < (0.95 if harmful else 0.02)
    if flag:
        flagged += 1
        flagged_harmful += harmful
print(f"P(harmful | flag) sim {flagged_harmful / flagged:.3f}   exact 0.324")

# 4. A model with a true 80% pass rate scores 14/20 or worse.
low = sum(
    sum(rng.random() < 0.8 for _ in range(20)) <= 14 for _ in range(TRIALS)
)
print(f"P(score <= 14/20) sim {low / TRIALS:.3f}   exact 0.196")
```

```text
P(no hard items)  sim 0.308   exact 0.311
pass@5            sim 0.833   exact 0.832
P(harmful | flag) sim 0.328   exact 0.324
P(score <= 14/20) sim 0.195   exact 0.196
```

`rng.sample(range(50), 5)` draws 5 different items, which is sampling without replacement, just like the smoke test. `rng.random() < 0.3` is `True` 30% of the time, a standard way to simulate a yes/no event. In Python, `True` counts as 1 when you add it, so `sum(...)` counts the hits.

All four simulated values land within 0.004 of the exact ones. The moderation check is the shakiest, because it has the fewest useful trials: only about 3,000 of the 100,000 messages get flagged, so its estimate is noisier. That's the same lesson as Eval Statistics, from the other side: precision on rare events needs a lot of data.

<div class="lesson-note lesson-note--tip" markdown="1">

#### When the math is hard, simulate

Some questions, like pass@k when samples are correlated, have no tidy formula. A simulation still answers them.

</div>

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Work through the [Khan Academy unit on counting, permutations and combinations](https://www.khanacademy.org/math/statistics-probability/counting-permutations-and-combinations) for practice problems with instant feedback.
   - Do the permutations, combinations and "probability using combinatorics" lessons. Before each problem, say out loud whether order matters.
1. Explore [Seeing Theory's Compound Probability chapter](https://seeing-theory.brown.edu/compound-probability/index.html), which animates counting and conditional probability.
   - Use the counting and conditional probability sections. Then open the binomial distribution in [the Probability Distributions chapter](https://seeing-theory.brown.edu/probability-distributions/index.html) and change $n$ and $p$ to see the shape move.
1. Watch 3Blue1Brown's [The medical test paradox, and redesigning Bayes' rule](https://www.youtube.com/watch?v=lG4VkPoG3ko), which is the natural-frequency table from this lesson told visually, with a useful new way to state Bayes' rule.
1. Build a `probability_lab.py` script that computes and then checks its own answers:
   - Write `pass_at_k(n, c, k)` and `bayes_precision(base_rate, recall, false_positive_rate)`. Check by hand that `bayes_precision(0.01, 0.95, 0.02)` gives about 0.324.
   - For your own eval set size, compute the probability that a random sample of 10 items misses a group of 5 rare items entirely.
   - Write a seeded simulation for each answer, and use pytest (from [Testing with pytest](#/lessons/foundations/testing-with-pytest)) to assert the simulated and exact values agree within 0.01.
   - Pick one assumption your simulation makes, such as independence, break it on purpose, and see how far the answer moves.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [You have 15 candidate examples and room for 4. When would you count permutations and when combinations?](#does-order-matter)
- [Why does a random sample of 5 eval items often miss the hard cases, and how would you calculate how often?](#probability-as-counting)
- [Why is "at least one" easier to compute through its complement, and what does pass@k measure?](#the-complement-trick)
- [Can two events be both mutually exclusive and independent? Why not?](#independent-or-mutually-exclusive)
- [A classifier with 95% recall flags a message. Why might most flags still be false alarms?](#bayes-with-real-numbers)
- [What does the binomial distribution say about a model with an 80% pass rate scoring 14 out of 20?](#the-binomial-distribution)
- [How does a seeded Monte Carlo simulation help you trust a probability calculation?](#checking-answers-by-simulation)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [3Blue1Brown's Bayes theorem lesson](https://www.3blue1brown.com/lessons/bayes-theorem) shows Bayes' rule as the geometry of shrinking a square of possibilities.
- [Grinstead and Snell's Introduction to Probability](https://math.dartmouth.edu/~prob/prob/prob.pdf) is a free textbook that leans on computer simulation from its first chapter. Chapter 3 covers permutations and combinations.
- [Evaluating Large Language Models Trained on Code](https://arxiv.org/abs/2107.03374), the HumanEval paper, defines pass@k in section 2.1 and explains why the naive estimate is biased.
- [Python's math module documentation](https://docs.python.org/3/library/math.html) lists `comb`, `perm` and `factorial`, and [the random module documentation](https://docs.python.org/3/library/random.html) covers seeding and `sample`.
