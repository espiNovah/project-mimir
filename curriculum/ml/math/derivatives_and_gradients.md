### Introduction

In [Math You Need](#/paths/ml) you estimated the slope of $x^2$ by nudging $x$ a tiny amount and watching how much $y$ moved. That trick, the **finite difference**, works for any function, but it's an estimate, and it needs one extra function call for every input you nudge. A model with a million weights would need a million extra calls per training step.

Calculus gives you a shortcut. A handful of **derivative rules** let you write down the exact slope of a function as a formula, once, and then evaluate it for every input at almost no cost. Training a model is that idea at scale: write the loss, find the derivative of the loss with respect to every weight, and step each weight downhill.

You won't differentiate by hand at work. PyTorch's autograd does it for you. But when a training run diverges, a loss goes flat, or a learning rate needs tuning, the engineers who can reason about gradients fix it in minutes. In this lesson you'll learn the rules, check every one with code, and then train a tiny model with nothing but Python and the derivatives you worked out yourself.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- The derivative rules you actually need: power, sum and constant, exponential, logarithm, product and chain.
- How to check any derivative with a central finite difference in Python.
- Partial derivatives, and the gradient as the direction of steepest increase.
- Deriving the gradient of mean squared error for a straight-line model, by hand.
- One step of gradient descent with real numbers, then a 20-line training loop.
- How the learning rate makes training crawl, converge or explode.
- Why the gradient of the logistic loss is simply $(p - y)\,x$.

### Derivative rules you will actually use

A **derivative** $f'(x)$ is a new function that gives the slope of $f$ at every point. You can find it from scratch with limits, but almost every function in machine learning is built from a few pieces, and each piece has a rule. Here are the six you need:

| Rule | Function | Derivative |
|---|---|---|
| Power | $x^n$ | $n\,x^{n-1}$ |
| Constant | $c\,f(x)$ | $c\,f'(x)$ (a lone constant has slope 0) |
| Sum | $f(x) + g(x)$ | $f'(x) + g'(x)$ |
| Exponential | $e^x$ | $e^x$ |
| Logarithm | $\ln x$ | $\dfrac{1}{x}$ |
| Product | $f(x)\,g(x)$ | $f'(x)\,g(x) + f(x)\,g'(x)$ |
| Chain | $f(g(x))$ | $f'(g(x))\,g'(x)$ |

The first three combine to handle any polynomial. For $3x^2 + 5x + 7$: the power rule turns $x^2$ into $2x$, the constant rule multiplies by 3 to give $6x$, $5x$ becomes $5$, and the constant $7$ doesn't change as $x$ changes, so its slope is 0. The derivative is $6x + 5$, and at $x = 2$ it's $17$.

The exponential is the strange one: $e^x$ is its own derivative. Its height and its slope are always the same number. That's the main reason $e$ shows up in softmax and in the sigmoid you'll meet below: its derivatives stay tidy.

The **product rule** handles two changing things multiplied together. A common mistake is to multiply the two derivatives. Instead, take turns: differentiate the first and keep the second, then keep the first and differentiate the second, and add. For $x^2 e^x$, that's $2x\,e^x + x^2 e^x$. At $x = 1$ it equals $3e$, about $8.1548$.

The **chain rule** is the one that matters most, because neural networks are functions inside functions inside functions. To differentiate $f(g(x))$, take the derivative of the outside function (leaving the inside alone), then multiply by the derivative of the inside. For $(3x^2 + 1)^5$:

$$
\begin{aligned}
\text{outside:}\quad & u^5 && \text{derivative } 5u^4 \\
\text{inside:}\quad & u = 3x^2 + 1 && \text{derivative } 6x \\
\text{result:}\quad & 5\,(3x^2 + 1)^4 \cdot 6x = 30x\,(3x^2 + 1)^4 \\
\text{at } x = 1:\quad & 30 \cdot 1 \cdot 4^4 = 30 \cdot 256 = 7680
\end{aligned}
$$

The chain rule also tells you how `exp` and `ln` behave when something sits inside them: $e^{3x}$ has derivative $3e^{3x}$, and $\ln(x^2 + 1)$ has derivative $\dfrac{2x}{x^2 + 1}$. Forgetting to multiply by the derivative of the inside is the most common slip in all of calculus.

### Checking a derivative with code

You never have to trust your algebra. Math You Need estimated slopes with a forward difference, $\dfrac{f(x + h) - f(x)}{h}$. A **central difference** nudges both ways and divides by the total distance:

$$
\text{slope} \approx \frac{f(x + h) - f(x - h)}{2h}
$$

*In words: step a little to the right and a little to the left, and divide the change in height by the full width of the step.*

Because the errors on the left and the right mostly cancel, it's far more accurate for the same $h$. The script below checks every rule from the previous section. Save it as `rules.py` and run it with `uv run rules.py` or `python3 rules.py`:

```python
import math


def slope(f, x, h=1e-5):
    """Central finite difference: average the slope just left and just right of x."""
    return (f(x + h) - f(x - h)) / (2 * h)


# (name, function, derivative worked out by hand, point to check at)
checks = [
    ("power     x^3",          lambda x: x**3,               lambda x: 3 * x**2,                   2.0),
    ("sum       3x^2 + 5x + 7", lambda x: 3*x**2 + 5*x + 7,  lambda x: 6*x + 5,                    2.0),
    ("exp       e^(3x)",       lambda x: math.exp(3*x),      lambda x: 3 * math.exp(3*x),          0.0),
    ("ln        ln(x^2 + 1)",  lambda x: math.log(x**2 + 1), lambda x: 2*x / (x**2 + 1),           1.0),
    ("product   x^2 * e^x",    lambda x: x**2 * math.exp(x), lambda x: (2*x + x**2) * math.exp(x), 1.0),
    ("chain     (3x^2 + 1)^5", lambda x: (3*x**2 + 1)**5,    lambda x: 30*x * (3*x**2 + 1)**4,     1.0),
]

for name, f, df, x in checks:
    by_hand, numeric = df(x), slope(f, x)
    print(f"{name:26} at x={x}: by hand {by_hand:10.4f}  numeric {numeric:10.4f}")
```

The output:

```text
power     x^3              at x=2.0: by hand    12.0000  numeric    12.0000
sum       3x^2 + 5x + 7    at x=2.0: by hand    17.0000  numeric    17.0000
exp       e^(3x)           at x=0.0: by hand     3.0000  numeric     3.0000
ln        ln(x^2 + 1)      at x=1.0: by hand     1.0000  numeric     1.0000
product   x^2 * e^x        at x=1.0: by hand     8.1548  numeric     8.1548
chain     (3x^2 + 1)^5     at x=1.0: by hand  7680.0000  numeric  7680.0000
```

This is called **gradient checking**, and it's a real engineering habit, not a classroom exercise. People who write custom layers or loss functions compare their hand-written gradient against a finite difference on a few inputs before they trust it. PyTorch ships a helper for exactly this.

### Partial derivatives and the gradient

A model's loss depends on many weights at once. A **partial derivative** asks: if I nudge just one input and freeze all the others, how fast does the output change? You compute it with the same rules, treating every other variable as a constant. It's written with a curly d: $\dfrac{\partial f}{\partial x}$, read "partial f by partial x".

Take $f(x, y) = x^2 + 3xy$ at the point $(1, 2)$, where $f = 7$:

$$
\begin{aligned}
\frac{\partial f}{\partial x} &= 2x + 3y = 2 + 6 = 8 && (y \text{ is frozen, so } 3xy \text{ behaves like } 3y \cdot x) \\[4pt]
\frac{\partial f}{\partial y} &= 3x = 3 && (x \text{ is frozen, and } x^2 \text{ has no } y \text{ in it})
\end{aligned}
$$

Check them by nudging. Moving $x$ from 1 to 1.01 raises $f$ by $0.0801$, which is about $8 \times 0.01$. Moving $y$ from 2 to 2.01 raises it by $0.03$, which is $3 \times 0.01$.

Stack all the partial derivatives into a vector and you have the **gradient**, written $\nabla f$ (say "grad f"). Here it's $[8, 3]$. The gradient has a geometric meaning that makes it the center of training: **it points in the direction in which $f$ increases fastest**, and its length is how steep that climb is. If you take a step of length 0.01 along $[8, 3]$, $f$ rises by about $0.0856$, more than the $0.0801$ from moving along $x$ alone. Step the same distance in the opposite direction and `f` falls by about the same amount. That opposite direction, $-\nabla f$, is the steepest way downhill, and walking it is **gradient descent**.

A loss function with a billion weights has a gradient with a billion entries, one per weight. The idea is identical; only the vector gets longer.

### The loss for a straight line

Time to use this on a model. Suppose you measured how long your API takes to answer prompts of different sizes:

| Prompt length $x$ (thousands of tokens) | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Latency $y$ (seconds) | 1 | 3 | 5 | 7 |

You'll fit a line $\hat{y} = wx + b$, where $w$ is the seconds per thousand tokens, $b$ is the fixed overhead and $\hat{y}$ ("y hat") is the prediction. You can see the answer is $w = 2$, $b = 1$, which makes this a good test: gradient descent should find it without being told.

The loss is the **mean squared error (MSE)**: for each point, take the error $e_i = \hat{y}_i - y_i$, square it, and average:

$$
L(w, b) = \frac{1}{n} \sum_{i=1}^{n} \left( w x_i + b - y_i \right)^2
$$

*In words: for every point, measure how far the line misses, square it so misses in either direction count, and take the average.*

Now differentiate with respect to each weight. Each term is something squared, so use the chain rule: the outside $u^2$ gives $2u$, and the inside $u = w x_i + b - y_i$ has partial derivative $x_i$ with respect to $w$ and $1$ with respect to $b$:

$$
\frac{\partial L}{\partial w} = \frac{2}{n} \sum_{i=1}^{n} e_i\, x_i
\qquad
\frac{\partial L}{\partial b} = \frac{2}{n} \sum_{i=1}^{n} e_i
$$

Read those in words. The gradient for $b$ is twice the average error: if predictions are too low on average, it's negative, and the bias should go up. The gradient for $w$ weights each error by its input, so points with big $x$ get more say over the slope. You'll see this "error times input" shape again in a moment.

### One gradient descent step by hand

The **gradient descent** update moves each weight a small step against its gradient. The step size is the **learning rate**, written $\eta$ (the Greek letter eta) in papers and `lr` in code:

$$
w_{\text{new}} = w - \eta\,\frac{\partial L}{\partial w}
\qquad
b_{\text{new}} = b - \eta\,\frac{\partial L}{\partial b}
$$

*In words: take a small step in the direction that lowers the loss. The minus sign is what turns "uphill" into "downhill".*

Start from $w = 0$, $b = 0$ with $\eta = 0.1$. Every prediction is 0, so the errors are $-1, -3, -5, -7$:

$$
\begin{aligned}
L &= \frac{1 + 9 + 25 + 49}{4} = 21 \\[4pt]
\frac{\partial L}{\partial w} &= \frac{2}{4}\,(0 - 3 - 10 - 21) = 0.5 \times (-34) = -17 \\[4pt]
\frac{\partial L}{\partial b} &= \frac{2}{4}\,(-1 - 3 - 5 - 7) = 0.5 \times (-16) = -8 \\[6pt]
w_{\text{new}} &= 0 - 0.1 \times (-17) = 1.7 \\
b_{\text{new}} &= 0 - 0.1 \times (-8) = 0.8
\end{aligned}
$$

Both gradients are negative, so the minus sign in the update pushes both weights up, which is right, since the model was predicting too low. With $w = 1.7$, $b = 0.8$, the predictions are $0.8, 2.5, 4.2, 5.9$, the errors are $-0.2, -0.5, -0.8, -1.1$, and the loss is $(0.04 + 0.25 + 0.64 + 1.21) / 4 = 0.535$. One step took the loss from 21 to 0.535.

### Gradient descent in twenty lines

Repeating that by hand gets old, so let a loop do it. This is the whole training algorithm with no libraries. Save it as `fit_line.py`:

```python
# Fit latency = w * tokens + b with plain gradient descent. No libraries.
xs = [0.0, 1.0, 2.0, 3.0]   # prompt length, thousands of tokens
ys = [1.0, 3.0, 5.0, 7.0]   # latency, seconds
n = len(xs)


def fit(lr, steps, show=()):
    w, b = 0.0, 0.0                                       # start knowing nothing
    for step in range(1, steps + 1):
        errors = [w * x + b - y for x, y in zip(xs, ys)]  # y_hat - y for each point
        loss = sum(e * e for e in errors) / n             # MSE before this step
        dw = 2 / n * sum(e * x for e, x in zip(errors, xs))
        db = 2 / n * sum(errors)
        w, b = w - lr * dw, b - lr * db                   # step against the gradient
        if step in show:
            print(f"step {step:3}  loss {loss:8.4f}  dw {dw:8.4f}  db {db:7.4f}  ->  w {w:.4f}  b {b:.4f}")
    return w, b, loss


if __name__ == "__main__":
    fit(lr=0.1, steps=100, show=(1, 2, 3, 10, 30, 100))
```

The output:

```text
step   1  loss  21.0000  dw -17.0000  db -8.0000  ->  w 1.7000  b 0.8000
step   2  loss   0.5350  dw  -2.7000  db -1.3000  ->  w 1.9700  b 0.9300
step   3  loss   0.0143  dw  -0.4200  db -0.2300  ->  w 2.0120  b 0.9530
step  10  loss   0.0003  dw   0.0083  db -0.0178  ->  w 2.0132  b 0.9719
step  30  loss   0.0000  dw   0.0024  db -0.0052  ->  w 2.0039  b 0.9918
step 100  loss   0.0000  dw   0.0000  db -0.0001  ->  w 2.0001  b 0.9999
```

Step 1 matches the hand calculation exactly. Notice what happens around step 3: $w$ overshoots 2 slightly while $b$ is still catching up, then the two settle together at $w = 2$, $b = 1$. Also notice the gradients shrink as the loss falls, so the steps get smaller on their own near the bottom.

Every training run you'll ever launch, including fine-tuning an open model with billions of weights, is this loop. The model is bigger, the data comes in batches, and the gradients come from autograd instead of your algebra, but the four moves are the same: predict, measure the loss, compute the gradient, step.

### Choosing the learning rate

The learning rate is the one number in that loop you chose by hand, and it matters a lot. Replace the `if __name__` block at the bottom of `fit_line.py` with this comparison:

```python
if __name__ == "__main__":
    for lr in (0.001, 0.1, 0.3):
        w, b, loss = fit(lr, steps=50)
        print(f"lr {lr:<5}  after 50 steps: loss {loss:.4g}  w {w:.3g}  b {b:.3g}")
```

```text
lr 0.001  after 50 steps: loss 9.183  w 0.696  b 0.328
lr 0.1    after 50 steps: loss 2.394e-06  w 2  b 0.998
lr 0.3    after 50 steps: loss 1.534e+19  w -2.63e+09  b -1.23e+09
```

Three different stories:

- **Too small (0.001):** the loss is falling, but after 50 steps it's still 9.2. Training is correct but wastes time and money.
- **About right (0.1):** the loss is essentially zero.
- **Too big (0.3):** each step jumps past the bottom of the valley and lands higher on the other side, so the next gradient is bigger, so the next jump is bigger. The weights reach billions and the loss explodes. In a real run you'd see the loss climb and then turn into `nan` (not a number).

For this data the cutoff sits between 0.23 (converges) and 0.24 (explodes). The cutoff depends on how steeply curved the loss is, which is why there's no universal good learning rate. When a training run in your job shows a loss that spikes or goes `nan`, lowering the learning rate is the first thing to try. When the loss is falling smoothly but painfully slowly, try raising it.

### The sigmoid and the logistic loss

In [Supervised Learning](#/paths/core) you used logistic regression, which turns a weighted sum $z = wx + b$ into a probability with the **sigmoid**:

$$
\sigma(z) = \frac{1}{1 + e^{-z}}
$$

Its derivative comes straight from the chain rule. Write $\sigma(z)$ as $(1 + e^{-z})^{-1}$. The outside power gives $-(1 + e^{-z})^{-2}$, and the inside $1 + e^{-z}$ has derivative $-e^{-z}$. Multiply them:

$$
\begin{aligned}
\sigma'(z) &= \frac{e^{-z}}{(1 + e^{-z})^2} \\[4pt]
&= \frac{1}{1 + e^{-z}} \cdot \frac{e^{-z}}{1 + e^{-z}} \\[4pt]
&= \sigma(z)\,\bigl(1 - \sigma(z)\bigr)
\end{aligned}
$$

The second fraction equals $1 - \sigma(z)$, because $1 - \frac{1}{1 + e^{-z}}$ has $e^{-z}$ left on top. So the slope of the sigmoid is just $\sigma(1 - \sigma)$, computed from a value you already have. It's largest, 0.25, at $z = 0$, and almost zero when $z$ is very large or very negative. A saturated sigmoid barely passes any gradient back, which is one reason deep networks use ReLU in their hidden layers.

The classifier's loss is the **log loss** (cross-entropy) you met in Supervised Learning. For one example with true label $y$ (0 or 1) and predicted probability $p = \sigma(z)$:

$$
L = -\bigl( y \ln p + (1 - y) \ln(1 - p) \bigr)
$$

*In words: if the true label is 1, the loss is $-\ln p$, which is small when $p$ is near 1. If the label is 0, it's $-\ln(1 - p)$, which is small when $p$ is near 0.*

Now chain three links together, from the loss back to the weight:

$$
\begin{aligned}
\frac{\partial L}{\partial p} &= -\frac{y}{p} + \frac{1 - y}{1 - p} = \frac{p - y}{p\,(1 - p)} \\[4pt]
\frac{\partial p}{\partial z} &= p\,(1 - p) \\[4pt]
\frac{\partial z}{\partial w} &= x \\[6pt]
\frac{\partial L}{\partial w} &= \frac{p - y}{p\,(1 - p)} \cdot p\,(1 - p) \cdot x = (p - y)\,x
\end{aligned}
$$

The $p\,(1 - p)$ terms cancel, and what's left is beautifully simple: **prediction minus truth, times the input**. It's the same "error times input" shape as the MSE gradient for a line. For $\partial L / \partial b$, the last link is 1 instead of $x$, so it's just $p - y$. Check it with numbers: $w = 0.5$, $b = 0$, one example with $x = 2$ and $y = 1$:

```python
import math


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def log_loss(w, b, x, y):
    p = sigmoid(w * x + b)
    return -(y * math.log(p) + (1 - y) * math.log(1 - p))


w, b, x, y = 0.5, 0.0, 2.0, 1          # one example: feature 2.0, true label 1
z = w * x + b
p = sigmoid(z)
h = 1e-5

print(f"p = {p:.4f}")
print(f"sigmoid slope: by hand p*(1-p) = {p * (1 - p):.4f}  "
      f"numeric = {(sigmoid(z + h) - sigmoid(z - h)) / (2 * h):.4f}")
print(f"dL/dw: by hand (p-y)*x = {(p - y) * x:.4f}  "
      f"numeric = {(log_loss(w + h, b, x, y) - log_loss(w - h, b, x, y)) / (2 * h):.4f}")
print(f"dL/db: by hand (p-y)   = {p - y:.4f}  "
      f"numeric = {(log_loss(w, b + h, x, y) - log_loss(w, b - h, x, y)) / (2 * h):.4f}")
```

```text
p = 0.7311
sigmoid slope: by hand p*(1-p) = 0.1966  numeric = 0.1966
dL/dw: by hand (p-y)*x = -0.5379  numeric = -0.5379
dL/db: by hand (p-y)   = -0.2689  numeric = -0.2689
```

The model said 73% for an example that's really a 1, so $p - y$ is negative and gradient descent will raise $w$, pushing the next prediction closer to 1. This cancellation isn't luck: the log loss was designed to pair with the sigmoid (and softmax), and it's why classifiers and language models train on cross-entropy.

### From hand derivatives to autograd

Look at what you did in the logistic example: you broke the calculation into links ($w \to z \to p \to L$), found the local derivative of each link, and multiplied them from the loss backward. That procedure, run automatically over every operation in a network, is **backpropagation**, and the PyTorch engine that runs it is **autograd**. At the start of the next section, in [Backpropagation and PyTorch](#/paths/ml), you'll replace the `dw` and `db` lines of `fit_line.py` with a single `loss.backward()` call. Autograd does this chain rule for you, for every weight at once, and your finite-difference checks are how you'd confirm it got the right answer.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Watch ["Visualizing the chain rule and product rule"](https://www.3blue1brown.com/lessons/chain-rule-and-product-rule) from [3Blue1Brown's Essence of Calculus](https://www.3blue1brown.com/topics/calculus).
   - It shows *why* the sum, product and chain rules are true with pictures, so the table in this lesson stops being something to memorize. The next chapter, ["What's so special about Euler's number e?"](https://www.3blue1brown.com/lessons/eulers-number), explains why $e^x$ is its own derivative and is a good optional extra.
1. Work through the partial derivatives and gradient lessons in [Khan Academy's unit on derivatives of multivariable functions](https://www.khanacademy.org/math/multivariable-calculus/multivariable-derivatives).
   - Do the "Partial derivatives" and "Gradient and directional derivatives" lessons, and their practice problems. Skip the later material on curvature and the Jacobian.
1. Read the [gradient descent](https://developers.google.com/machine-learning/crash-course/linear-regression/gradient-descent) and [hyperparameters](https://developers.google.com/machine-learning/crash-course/linear-regression/hyperparameters) pages of Google's Machine Learning Crash Course.
   - They cover the same line-fitting loop you just wrote, with interactive plots of loss curves and learning rates that are too small or too large.
1. Practice by hand, then check with code. In a file `gradients_practice.py`:
   - Differentiate $\ln(3x^2 + 2)$, $x^3 e^{2x}$ and $\dfrac{1}{1 + x^2}$ on paper, then add each to the `checks` list from `rules.py` and confirm the numbers match.
   - Change the data in `fit_line.py` to `ys = [2.0, 2.5, 3.0, 3.5]`. Work out step 1 by hand (loss, $\partial L/\partial w$, $\partial L/\partial b$, new $w$ and $b$) before running it, then confirm the loop prints the same numbers and finds the line.
   - Write `fit_logistic.py`: train $w$ and $b$ with gradient descent on four examples, $x = [-2, -1, 1, 2]$ with labels $y = [0, 0, 1, 1]$, using the $(p - y)\,x$ gradient averaged over the examples. Print the loss every 50 steps and confirm it falls.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What does the chain rule say, and what's the most common mistake when using it?](#derivative-rules-you-will-actually-use)
- [How can you check a derivative you worked out by hand, and why is a central difference better than a forward one?](#checking-a-derivative-with-code)
- [What is the gradient of a function, and which direction does it point?](#partial-derivatives-and-the-gradient)
- [For a line fitted with mean squared error, what are dL/dw and dL/db?](#the-loss-for-a-straight-line)
- [Why does a negative gradient make gradient descent increase a weight?](#one-gradient-descent-step-by-hand)
- [What do you see in the loss when the learning rate is too small, and when it's too big?](#choosing-the-learning-rate)
- [Why does the gradient of the logistic loss simplify to (p - y) times x?](#the-sigmoid-and-the-logistic-loss)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Dive into Deep Learning: Calculus](https://d2l.ai/chapter_preliminaries/calculus.html) is a free textbook chapter covering derivatives, partial derivatives, gradients and the chain rule, with runnable code and the notation you'll see in papers.
- [StatQuest: Gradient Descent, Step-by-Step](https://www.youtube.com/watch?v=sDv4f4s2SB8) walks through fitting a line with gradient descent one calculation at a time, much like this lesson's hand step.
- [3Blue1Brown: Gradient descent, how neural networks learn](https://www.youtube.com/watch?v=IHZwWFHWa-w) shows the same downhill idea on a real neural network, and is a good bridge into the next lesson.
