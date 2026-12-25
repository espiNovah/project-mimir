### Introduction

Every machine learning model you have trained in this curriculum learned by following gradients. In [Backpropagation and PyTorch](#/paths/ml), you let PyTorch's `autograd` engine compute derivatives automatically.

In academic research and graduate coursework, relying entirely on black-box autodiff is not enough. You will need to derive custom objective functions by hand, check whether a new regularizer is smooth, understand why training becomes unstable when loss curvature spikes, and read research papers whose methodology sections consist of dense matrix derivatives.

This lesson covers the core optimization mathematics behind modern deep learning: multivariable calculus, matrix calculus identities, second-order Taylor approximations, convexity, the mechanics of modern adaptive optimizers (SGD, Momentum, AdamW), and constrained optimization using Lagrange multipliers.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- Partial derivatives, the gradient vector, the Jacobian matrix, and the Hessian curvature matrix.
- How reverse-mode automatic differentiation computes gradients for millions of parameters in a single backward pass.
- Key matrix calculus rules for taking derivatives with respect to vectors and matrices.
- Taylor series expansions and how the maximum eigenvalue of the Hessian dictates learning rate stability.
- Convex optimization versus the non-convex empirical loss landscapes of deep neural networks.
- First-order optimization algorithms: Stochastic Gradient Descent, Momentum, RMSprop, and AdamW.
- Constrained optimization with Lagrange multipliers and their role in KL-regularized objectives (such as RLHF).

### Gradients, Jacobians, and the Hessian matrix

When a function takes multiple inputs, we measure its rates of change using partial derivatives.

Suppose a scalar function $f: \mathbb{R}^n \to \mathbb{R}$ takes a vector of $n$ parameters $x = [x_1, x_2, \ldots, x_n]$. The **gradient** $\nabla f(x)$ is the vector containing all $n$ first-order partial derivatives:

$$
\nabla f(x) = \begin{bmatrix} \dfrac{\partial f}{\partial x_1} & \dfrac{\partial f}{\partial x_2} & \cdots & \dfrac{\partial f}{\partial x_n} \end{bmatrix}^T
$$

Geometrically, the gradient vector points in the direction of **steepest ascent** (maximum rate of increase). Stepping in the opposite direction, $-\nabla f(x)$, moves in the direction of steepest descent.

When a function outputs a vector rather than a single number—such as a neural network layer mapping $n$ inputs to $m$ outputs, $f: \mathbb{R}^n \to \mathbb{R}^m$—its first derivatives form an $m \times n$ matrix called the **Jacobian** $J$:

$$
J_{ij} = \frac{\partial f_i}{\partial x_j}
$$

The Jacobian represents the best linear approximation of the vector-valued function near a point $x$.

To measure how the slope itself is changing, we compute second-order partial derivatives. For a scalar function $f: \mathbb{R}^n \to \mathbb{R}$, these form an $n \times n$ symmetric matrix called the **Hessian** $H$:

$$
H_{ij} = \frac{\partial^2 f}{\partial x_i\, \partial x_j}
$$

*In words: entry $(i, j)$ of the Hessian says how the slope along $x_i$ changes as you move along $x_j$.*

The Hessian describes the local **curvature** of the function:
- If all eigenvalues of $H$ are strictly positive (the Hessian is **positive definite**), the surface curves upward in every direction, indicating a local minimum.
- If all eigenvalues are negative (**negative definite**), the surface curves downward in every direction (a local maximum).
- If some eigenvalues are positive and others are negative (**indefinite**), the point is a **saddle point**—sloping upward along some axes and downward along others. In high-dimensional neural network loss surfaces, most critical points with zero gradient are saddle points rather than local minima.

### Matrix calculus rules for neural network layers

In deep learning papers, deriving gradients element by element using scalar calculus is tedious and error-prone. Modern research uses **matrix calculus**, treating vectors and matrices as atomic units.

The fundamental shape convention in machine learning:
> The derivative of a scalar loss $L$ with respect to a matrix $W$ has the exact same shape as $W$.

A few foundational matrix calculus identities appear in nearly every derivation:

1. **Linear form:** For vectors $x$ and constant vector $a$:

$$
\frac{\partial (a^T x)}{\partial x} = a
$$

2. **Quadratic form:** For symmetric matrix $A$:

$$
\frac{\partial (x^T A x)}{\partial x} = 2 A x
$$

(If $A$ is not symmetric, the derivative is $(A + A^T)\,x$).

3. **Dense linear layer:** Suppose a layer computes $y = Wx + b$, and a scalar loss $L$ depends on $y$. Let $g = \partial L / \partial y$ be the incoming gradient vector:

$$
\begin{aligned}
\frac{\partial L}{\partial b} &= g \\[4pt]
\frac{\partial L}{\partial x} &= W^T g \\[4pt]
\frac{\partial L}{\partial W} &= g\, x^T && (\text{outer product of incoming gradient with input})
\end{aligned}
$$

*In words: the bias gets the incoming gradient as is, the input gets it sent back through $W^T$, and the weights get the incoming gradient times the input.*

Notice how dimensional shapes enforce the algebra:
- If $x$ is $(d_{\text{in}}, 1)$ and $y$ is $(d_{\text{out}}, 1)$, then $W$ is $(d_{\text{out}}, d_{\text{in}})$.
- The incoming gradient $g = \partial L / \partial y$ is $(d_{\text{out}}, 1)$.
- To get a gradient for $W$ with shape $(d_{\text{out}}, d_{\text{in}})$, we multiply $g$ of shape $(d_{\text{out}}, 1)$ by $x^T$ of shape $(1, d_{\text{in}})$. The result $g\,x^T$ has shape $(d_{\text{out}}, d_{\text{in}})$.

Dimensional consistency is your strongest sanity check when verifying mathematical derivations.

### Taylor expansions and learning rate stability

Near any point $x_0$, any smooth function can be approximated by its **Taylor series expansion**:

$$
f(x_0 + \Delta x) \approx f(x_0) + \nabla f(x_0)^T \Delta x + \frac{1}{2}\, \Delta x^T H\, \Delta x
$$

- The first-order term $\nabla f(x_0)^T \Delta x$ is the linear tangent plane.
- The second-order term $\frac{1}{2}\, \Delta x^T H\, \Delta x$ accounts for local curvature.

In standard gradient descent, we take a step $\Delta x = -\eta\, \nabla f(x_0)$, where $\eta$ is the learning rate. Substituting this into the Taylor expansion gives:

$$
f(x_0 - \eta g) \approx f(x_0) - \eta \lVert g \rVert^2 + \frac{1}{2}\, \eta^2\, g^T H g
$$

Notice the battle between the first-order and second-order terms:
- The first-order term $-\eta \lVert g \rVert^2$ always reduces the loss.
- But if the learning rate $\eta$ is chosen too large, the quadratic term $\frac{1}{2}\, \eta^2\, g^T H g$ grows with $\eta^2$ and dominates, causing the loss to explode!

Let $\lambda_{\max}$ be the largest eigenvalue of the Hessian matrix $H$. The maximum mathematically stable learning rate for gradient descent is:

$$
\eta < \frac{2}{\lambda_{\max}}
$$

*In words: the sharper the steepest direction of the loss, the smaller the step you can safely take.*

If $\eta > 2 / \lambda_{\max}$, gradient descent overshoots the valley floor and oscillates toward infinity. This is why loss spikes occur during pre-training: when a batch causes the local curvature $\lambda_{\max}$ to spike, a previously stable learning rate suddenly exceeds the stability threshold.

### Convexity versus non-convex loss surfaces

A set $C$ is **convex** if the line segment connecting any two points in $C$ lies entirely within $C$.

A function $f$ is a **convex function** if its epigraph (the region above the graph) is a convex set:

$$
f\bigl(t x + (1 - t)\, y\bigr) \le t\, f(x) + (1 - t)\, f(y) \qquad \text{for all } t \in [0, 1]
$$

*In words: the chord between any two points on the graph never dips below the graph.*

For twice-differentiable functions, $f$ is convex if and only if its Hessian matrix $H$ is **positive semi-definite** ($x^T H x \ge 0$ for all $x$) everywhere.

Convex optimization is the bedrock of classical machine learning (linear regression, logistic regression, support vector machines) because:
- **Every local minimum is a global minimum.**
- Gradient descent provably converges to the optimal solution.
- Highly efficient interior-point and Newton algorithms can solve problems to machine precision.

Deep neural networks are **strictly non-convex**. With billions or even trillions of parameters, their loss surfaces live in that many dimensions and contain countless saddle points, flat plateaus, and bad local valleys. While theoretical convergence guarantees do not apply to deep networks, empirical optimization works remarkably well in practice because high-dimensional saddle points almost always have escape directions with negative eigenvalues.

### Optimizers: from SGD to Momentum and AdamW

The geometry of neural network loss surfaces is notoriously ill-conditioned: ravines that are extremely steep along some dimensions and nearly flat along others.

![Optimization landscapes: SGD vs Momentum vs Adam navigating a loss valley](assets/images/gradient_descent_optimizers.svg)

1. **Standard Stochastic Gradient Descent (SGD):**

$$
\theta_{t+1} = \theta_t - \eta\, g_t
$$

In an elongated valley, the gradient points almost entirely across the steep walls rather than along the gentle base. Standard SGD oscillates wildly back and forth across the valley, making agonizingly slow forward progress.

2. **SGD with Momentum:**
Momentum introduces a velocity vector $v$ that accumulates past gradients with an exponential decay factor $\beta$ (typically $0.9$):

$$
\begin{aligned}
v_{t+1} &= \beta\, v_t + g_t \\
\theta_{t+1} &= \theta_t - \eta\, v_{t+1}
\end{aligned}
$$

Oscillating gradients across the steep walls cancel each other out in the running sum, while persistent gradients along the valley floor reinforce each other. The optimizer builds momentum and accelerates down the ravine.

3. **AdamW (Adaptive Moment Estimation with Decoupled Weight Decay):**
Adam maintains both a running average of the gradient (**first moment**, momentum $m$) and a running average of the squared gradient (**second moment**, uncentered variance $v$):

$$
\begin{aligned}
m_t &= \beta_1 m_{t-1} + (1 - \beta_1)\, g_t && (\text{typically } \beta_1 = 0.9) \\
v_t &= \beta_2 v_{t-1} + (1 - \beta_2)\, g_t^2 && (\text{typically } \beta_2 = 0.999) \\[6pt]
\hat{m} &= \frac{m_t}{1 - \beta_1^t} && (\text{bias correction}) \\[4pt]
\hat{v} &= \frac{v_t}{1 - \beta_2^t} && (\text{bias correction}) \\[6pt]
\theta_{t+1} &= \theta_t - \eta\, \frac{\hat{m}}{\sqrt{\hat{v}} + \varepsilon} - \eta\, \lambda\, \theta_t
\end{aligned}
$$

Dividing by $\sqrt{\hat{v}}$ automatically rescales the update: parameters with large, erratic gradients receive smaller step sizes, while parameters with infrequent or small gradients receive larger step sizes. **AdamW** decouples the weight decay regularizer $\lambda\, \theta_t$ from the adaptive gradient updates, which is why it serves as the universal default optimizer for training transformers.

### Constrained optimization and Lagrange multipliers

Often, optimization problems require minimizing an objective subject to explicit constraints:

$$
\text{minimize } f(x) \qquad \text{subject to } g(x) = 0
$$

At the constrained optimum, the contour line of the objective $f$ must be tangent to the constraint boundary $g(x) = 0$. That means their gradient vectors must point in the exact same (or opposite) direction:

$$
\nabla f(x) = -\lambda\, \nabla g(x)
$$

The scalar $\lambda$ is called the **Lagrange multiplier**. We combine the objective and constraint into a single function called the **Lagrangian**:

$$
\mathcal{L}(x, \lambda) = f(x) + \lambda\, g(x)
$$

*In words: fold the constraint into the objective with a price $\lambda$ on violating it, then look for a point where nothing can be improved.*

Finding the constrained minimum is converted into finding a stationary point where all partial derivatives of $\mathcal{L}$ are zero: $\partial \mathcal{L} / \partial x = 0$ and $\partial \mathcal{L} / \partial \lambda = 0$.

Where does this appear in modern AI?
- **Support Vector Machines:** Maximizing margin subject to classification constraints.
- **Reinforcement Learning from Human Feedback (RLHF):** In [RL for Language Models](#/paths/research), the objective maximizes expected reward while constraining the policy from drifting too far from the initial model:

$$
\text{maximize } \mathbb{E}[R(x, y)] \qquad \text{subject to} \qquad D_{\mathrm{KL}}\bigl(\pi(y \mid x) \parallel \pi_{\text{ref}}(y \mid x)\bigr) \le \varepsilon
$$

Formulating this with Lagrange multipliers converts the hard constraint into the familiar penalized KL-divergence objective used in InstructGPT and DPO.

### Python comparison: SGD vs. Momentum vs. Adam

The script below demonstrates the performance of SGD, Momentum, and Adam on an ill-conditioned quadratic function $f(x_1, x_2) = 0.1\, x_1^2 + 2.0\, x_2^2$ ($20\times$ steeper along $x_2$ than $x_1$):

```python
# optimizer_comparison.py: Comparing SGD, Momentum, and Adam on an ill-conditioned surface
import numpy as np

def loss_func(x):
    # Elliptical valley: x2 is 20x steeper than x1
    return 0.1 * x[0]**2 + 2.0 * x[1]**2

def grad_func(x):
    return np.array([0.2 * x[0], 4.0 * x[1]])

def run_optimizer(opt_type, lr=0.4, steps=40):
    x = np.array([10.0, 5.0])  # Starting point
    trajectory = [x.copy()]
    
    # State variables
    v = np.zeros(2)
    m = np.zeros(2)
    s = np.zeros(2)
    
    for t in range(1, steps + 1):
        g = grad_func(x)
        if opt_type == "sgd":
            x = x - lr * g
        elif opt_type == "momentum":
            v = 0.85 * v + g
            x = x - lr * v
        elif opt_type == "adam":
            beta1, beta2, eps = 0.9, 0.999, 1e-8
            m = beta1 * m + (1 - beta1) * g
            s = beta2 * s + (1 - beta2) * (g ** 2)
            m_hat = m / (1 - beta1 ** t)
            s_hat = s / (1 - beta2 ** t)
            x = x - lr * (m_hat / (np.sqrt(s_hat) + eps))
            
        trajectory.append(x.copy())
        
    return np.array(trajectory)

traj_sgd = run_optimizer("sgd", lr=0.45, steps=30)
traj_mom = run_optimizer("momentum", lr=0.15, steps=30)
traj_adam = run_optimizer("adam", lr=1.0, steps=30)

print(f"Initial loss: {loss_func(traj_sgd[0]):.2f}")
print(f"Final loss (SGD):      {loss_func(traj_sgd[-1]):.5f}")
print(f"Final loss (Momentum): {loss_func(traj_mom[-1]):.5f}")
print(f"Final loss (Adam):     {loss_func(traj_adam[-1]):.5f}")
```

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Work through the partial derivatives and gradient material in [Khan Academy's Multivariable Calculus](https://www.khanacademy.org/math/multivariable-calculus).
   - Review "Derivatives of multivariable functions" and "Applications of multivariable derivatives" (especially gradients and Lagrange multipliers).
1. Read Chapters 5 and 7 of [Mathematics for Machine Learning](https://mml-book.github.io/).
   - Chapter 5: Matrix calculus, Jacobians, and backpropagation proofs.
   - Chapter 7: Convex optimization, gradient descent convergence, and constrained optimization.
1. Read [The Matrix Calculus You Need For Deep Learning](https://explained.ai/matrix-calculus/) by Terence Parr and Jeremy Howard.
   - Work through the derivation of the gradient of mean squared error with respect to weights for a linear layer, and verify the shapes.
1. Read Chapters 2 and 3 of Boyd and Vandenberghe's [Convex Optimization](https://web.stanford.edu/~boyd/cvxbook/).
   - Understand the definition of convex sets, convex functions, and positive semi-definite Hessians.
1. Explore the interactive visual demonstrations on [Distill: Why Momentum Really Works](https://distill.pub/2017/momentum/).
   - Interact with the sliders to observe how momentum damps oscillations and accelerates through conditioning bottlenecks.
1. Read [The Adam Paper (Kingma & Ba, 2014)](https://arxiv.org/abs/1412.6980).
   - Read Section 2 (Algorithm) and note how the bias correction terms $1 - \beta^t$ prevent step sizes from exploding near step $t = 1$.

</div>

### Knowledge check

The questions below confirm that you have mastered the core ideas in this lesson. Click any question to review the section that explains it.

- [What geometric property does the gradient vector possess?](#gradients-jacobians-and-the-hessian-matrix)
- [What does the Hessian matrix measure, and how do its eigenvalues classify critical points?](#gradients-jacobians-and-the-hessian-matrix)
- [How does the maximum eigenvalue of the Hessian determine the maximum stable learning rate?](#taylor-expansions-and-learning-rate-stability)
- [Why is convex optimization easier to analyze mathematically than neural network optimization?](#convexity-versus-non-convex-loss-surfaces)
- [How does AdamW's second moment estimate prevent oscillations in ill-conditioned loss valleys?](#optimizers-from-sgd-to-momentum-and-adamw)
- [What is the core intuition behind using Lagrange multipliers for constrained optimization?](#constrained-optimization-and-lagrange-multipliers)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Stanford EE364A: Convex Optimization I (Stephen Boyd)](https://see.stanford.edu/Course/EE364A) contains the full video lecture series for the convex optimization textbook.
- [An Overview of Gradient Descent Optimization Algorithms (Sebastian Ruder)](https://ruder.io/optimizing-gradient-descent/) is a classic reference article surveying modern first-order optimizers.
- [Decoupled Weight Decay Regularization (Loshchilov & Hutter, 2019)](https://arxiv.org/abs/1711.05101) is the paper that introduced AdamW, explaining why L2 regularization breaks in standard Adam.