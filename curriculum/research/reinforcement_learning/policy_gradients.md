### Introduction

Value-based methods like Q-learning must first learn the expected return for every possible action before deriving a policy by taking the greedy $\arg\max$. While effective in discrete domains with small action sets, value-based methods face fundamental limitations:
1. They cannot easily scale to continuous action spaces (such as robotics torque controls) or combinatorially large action spaces (such as generating tokens from a 128,000-word vocabulary).
2. They cannot natively represent stochastic policies, which are required in competitive games with imperfect information (such as poker).
3. A tiny perturbation in estimated Q-values can cause a discontinuous change in the greedy action selected, inducing training instability.

**Policy gradient methods** overcome these hurdles by parameterizing the policy directly as $\pi_\theta(a \mid s)$. Instead of estimating values to pick actions, we perform gradient ascent directly on the expected cumulative return $J(\theta)$.

This lesson derives the Policy Gradient Theorem from first principles, examines why REINFORCE exhibits severe variance, introduces variance-reduction baselines and actor-critic architectures, and details Proximal Policy Optimization (PPO)—the algorithm that enabled early breakthroughs in conversational AI and RLHF.

### Parameterized policies and the objective function

We parameterize a stochastic policy $\pi_\theta(a \mid s)$ using weights $\theta$:
- For **discrete actions**, the neural network outputs logits $z = f_\theta(s)$ passed through a softmax:

  $$
  \pi_\theta(a_i \mid s) = \frac{\exp(z_i)}{\sum_j \exp(z_j)}
  $$

- For **continuous actions**, the network outputs the mean $\mu_\theta(s)$ and standard deviation $\sigma_\theta(s)$ of a Gaussian distribution:

  $$
  a \sim \mathcal{N}\bigl( \mu_\theta(s), \sigma_\theta(s)^2 \bigr)
  $$

Let $\tau = (s_0, a_0, r_1, s_1, a_1, \ldots, s_T)$ denote an entire trajectory. The probability of trajectory $\tau$ under policy $\theta$ and environment transition dynamics $P$ is:

$$
P(\tau; \theta) = \mu(s_0) \prod_{t=0}^{T-1} \pi_\theta(a_t \mid s_t)\, P(s_{t+1} \mid s_t, a_t)
$$

The objective is to maximize the expected total discounted return over trajectories:

$$
J(\theta) = \mathbb{E}_{\tau \sim \pi_\theta}\bigl[ R(\tau) \bigr] = \int P(\tau; \theta)\, R(\tau)\, d\tau
$$

where $R(\tau) = \sum_{t=0}^{T-1} \gamma^t r_{t+1}$.

*In words: $J(\theta)$ is the average discounted reward you would collect if you ran the policy many times.*

### The policy gradient theorem and the log-derivative trick

To optimize $J(\theta)$ via gradient ascent, we compute $\nabla_\theta J(\theta)$:

$$
\nabla_\theta J(\theta) = \nabla_\theta \int P(\tau; \theta)\, R(\tau)\, d\tau = \int \nabla_\theta P(\tau; \theta)\, R(\tau)\, d\tau
$$

We cannot evaluate this integral directly because $\nabla_\theta P(\tau; \theta)$ is not a valid probability distribution. Here enters the **log-derivative trick** (also known as the likelihood ratio or REINFORCE trick):

$$
\nabla_\theta P(\tau; \theta) = P(\tau; \theta)\, \frac{\nabla_\theta P(\tau; \theta)}{P(\tau; \theta)} = P(\tau; \theta)\, \nabla_\theta \log P(\tau; \theta)
$$

Substituting this identity converts the integral back into an expectation:

$$
\nabla_\theta J(\theta) = \int P(\tau; \theta)\, \nabla_\theta \log P(\tau; \theta)\, R(\tau)\, d\tau = \mathbb{E}_{\tau \sim \pi_\theta}\bigl[ \nabla_\theta \log P(\tau; \theta)\, R(\tau) \bigr]
$$

Now expand the log-probability of the trajectory $\tau$:

$$
\log P(\tau; \theta) = \log \mu(s_0) + \sum_{t=0}^{T-1} \log \pi_\theta(a_t \mid s_t) + \sum_{t=0}^{T-1} \log P(s_{t+1} \mid s_t, a_t)
$$

Taking the gradient with respect to $\theta$:
- $\nabla_\theta \log \mu(s_0) = 0$ (initial state distribution does not depend on $\theta$).
- $\nabla_\theta \log P(s_{t+1} \mid s_t, a_t) = 0$ (environment physics do not depend on $\theta$).

The unknown transition dynamics vanish completely:

$$
\nabla_\theta \log P(\tau; \theta) = \sum_{t=0}^{T-1} \nabla_\theta \log \pi_\theta(a_t \mid s_t)
$$

This leads to the **Policy Gradient Theorem**:

$$
\nabla_\theta J(\theta) = \mathbb{E}_{\tau \sim \pi_\theta}\Biggl[ \sum_{t=0}^{T-1} \nabla_\theta \log \pi_\theta(a_t \mid s_t)\, G_t \Biggr]
$$

*In words: to improve the policy, raise the log-probability of each action you took in proportion to the return that followed it.*

where $G_t = \sum_{k=t}^{T-1} \gamma^{k-t} r_{k+1}$ is the return following step $t$ (causality dictates that actions taken at time $t$ cannot be reinforced by rewards received prior to time $t$).

### REINFORCE and variance reduction via baselines

The classic **REINFORCE** algorithm (Williams, 1992) approximates $\nabla_\theta J(\theta)$ using Monte Carlo samples of complete episodes:

$$
\theta \leftarrow \theta + \alpha \sum_{t=0}^{T-1} \nabla_\theta \log \pi_\theta(a_t \mid s_t)\, G_t
$$

#### The variance problem

Because $G_t$ accumulates random rewards over an entire rollout, empirical returns vary widely from run to run. Even if an action was mediocre, if the rest of the rollout happened to hit high rewards by chance, REINFORCE will strongly increase the probability of that mediocre action.

#### Subtracting a baseline

To reduce variance without introducing bias, we subtract a state-dependent baseline $b(s)$ from the return:

$$
\nabla_\theta J(\theta) = \mathbb{E}\bigl[ \nabla_\theta \log \pi_\theta(a_t \mid s_t)\, \bigl( G_t - b(s_t) \bigr) \bigr]
$$

**Proof that baseline leaves expectation unbiased:**
For any baseline function $b(s)$ that does not depend on action $a$:

$$
\begin{aligned}
\mathbb{E}_{a \sim \pi_\theta}\bigl[ \nabla_\theta \log \pi_\theta(a \mid s)\, b(s) \bigr]
&= b(s) \sum_a \pi_\theta(a \mid s)\, \frac{\nabla_\theta \pi_\theta(a \mid s)}{\pi_\theta(a \mid s)} \\[4pt]
&= b(s) \sum_a \nabla_\theta \pi_\theta(a \mid s) \\[4pt]
&= b(s)\, \nabla_\theta \Bigl[ \sum_a \pi_\theta(a \mid s) \Bigr] \\[4pt]
&= b(s)\, \nabla_\theta [1] = 0
\end{aligned}
$$

The standard choice for $b(s)$ is an estimate of the state value $V(s)$. It isn't exactly the baseline that minimizes variance (that one weights each return by the squared size of its gradient), but it comes close, it's easy to learn, and it gives the quantity actor-critic methods are built on. The term $G_t - V(s_t)$ is an empirical sample of the **advantage function**:

$$
A(s, a) = Q(s, a) - V(s)
$$

*In words: the advantage measures how much better taking action $a$ is than the policy's average behavior in state $s$.*

If $A(s_t, a_t) > 0$, the action performed better than the average action from that state, and its log-probability is increased. If $A(s_t, a_t) < 0$, its probability is decreased.

### Actor-critic architectures and generalized advantage estimation (GAE)

Instead of waiting until the end of an episode to compute Monte Carlo returns $G_t$, **Actor-Critic** methods train two separate models:
1. **The Actor $\pi_\theta(a \mid s)$:** The parameterized policy that selects actions.
2. **The Critic $V_\phi(s)$:** A learned value network parameterized by $\phi$ that evaluates states.

The one-step TD error from the critic serves as an immediate estimate of the advantage:

$$
\delta_t^V = r_{t+1} + \gamma V_\phi(s_{t+1}) - V_\phi(s_t)
$$

#### Generalized Advantage Estimation (GAE)

Schulman et al. (2015) introduced **GAE**, which computes an exponentially weighted average of multi-step TD advantages, governed by hyperparameter $\lambda \in [0, 1]$:

$$
\hat{A}_t^{\text{GAE}(\gamma, \lambda)} = \sum_{l=0}^{T-t-1} (\gamma \lambda)^l \, \delta_{t+l}^V
$$

- When $\lambda = 0$: $\hat{A}_t = \delta_t^V = r_{t+1} + \gamma V(s_{t+1}) - V(s_t)$ (one-step TD, lowest variance, highest bias).
- When $\lambda = 1$: $\hat{A}_t = \sum_{l=0}^{T-t-1} \gamma^l r_{t+l+1} - V(s_t)$ (Monte Carlo advantage, zero bias, highest variance).
- Intermediate values (typically $\lambda = 0.95$, $\gamma = 0.99$) achieve an optimal Pareto tradeoff between variance and bias.

### Trust regions and proximal policy optimization (PPO)

In supervised learning, if a gradient update takes a slightly sub-optimal step, the loss increases slightly, and the next mini-batch can recover. In reinforcement learning, a single oversized policy update can cause performance to collapse: the altered policy visits poor states, gathers uninformative data, and cannot recover.

**Trust Region Policy Optimization (TRPO)** constrained policy updates using the Kullback-Leibler (KL) divergence:

$$
\max_\theta \; \mathbb{E}\left[ \frac{\pi_\theta(a \mid s)}{\pi_{\theta_{\text{old}}}(a \mid s)}\, \hat{A} \right]
\quad \text{subject to} \quad
\mathbb{E}\bigl[ D_{\text{KL}}( \pi_{\theta_{\text{old}}} \,\Vert\, \pi_\theta ) \bigr] \le \delta
$$

While theoretically grounded, TRPO requires computing second-order Fisher Information matrix inversions (conjugate gradient).

#### PPO clipped objective

Schulman et al. (2017) proposed **Proximal Policy Optimization (PPO)**, achieving trust-region stability with first-order stochastic gradient descent.

Define the probability ratio:

$$
r_t(\theta) = \frac{\pi_\theta(a_t \mid s_t)}{\pi_{\theta_{\text{old}}}(a_t \mid s_t)}
$$

At the beginning of an update epoch, $r_t(\theta_{\text{old}}) = 1.0$. PPO penalizes changes that push $r_t(\theta)$ far from 1 using a **clipped surrogate objective**:

$$
L^{\text{CLIP}}(\theta) = \mathbb{E}_t\Bigl[ \min\bigl( r_t(\theta)\, \hat{A}_t,\; \operatorname{clip}\bigl( r_t(\theta), 1 - \varepsilon, 1 + \varepsilon \bigr)\, \hat{A}_t \bigr) \Bigr]
$$

*In words: let the policy improve on an action only until its probability has moved by a factor of $1 \pm \varepsilon$ from the old policy; beyond that, the objective stops paying out.*

![PPO Clipped Surrogate Objective](assets/images/ppo_clipping_objective.svg)

The $\min$ operator acts as a pessimistic bound:
1. **Positive Advantage ($\hat{A} > 0$):** The action yielded better-than-average return. The objective increases as $r_t(\theta)$ grows, but is capped at $(1 + \varepsilon)\, \hat{A}$. The policy is not rewarded for pushing $r_t(\theta)$ beyond $1 + \varepsilon$.
2. **Negative Advantage ($\hat{A} < 0$):** The action was worse than average. The objective decreases as $r_t(\theta)$ grows. If $r_t(\theta)$ drops below $1 - \varepsilon$, the objective is capped at $(1 - \varepsilon)\, \hat{A}$, so the policy gains nothing more from making the action even less likely. If instead the action becomes *more* likely, the objective keeps falling with no cap, so a bad move is always fully penalized.

PPO trains on the joint loss:

$$
L^{\text{PPO}}(\theta, \phi) = \mathbb{E}_t\Bigl[ L^{\text{CLIP}}(\theta) - c_1 \bigl( V_\phi(s_t) - V_t^{\text{target}} \bigr)^2 + c_2\, S[\pi_\theta](s_t) \Bigr]
$$

where $S[\pi_\theta]$ is the entropy of the policy (encouraging exploration) and $c_1, c_2$ are weighting coefficients.

### PyTorch implementation: REINFORCE with baseline

Here is a clean PyTorch implementation of REINFORCE with a learned state-value baseline:

```python
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical

class PolicyNetwork(nn.Module):
    def __init__(self, obs_dim: int, action_dim: int, hidden_dim: int = 128):
        super().__init__()
        self.actor = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, action_dim),
        )
        self.critic = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, state: torch.Tensor):
        logits = self.actor(state)
        value = self.critic(state)
        return Categorical(logits=logits), value

def train_step(
    model: PolicyNetwork,
    optimizer: optim.Optimizer,
    states: list[torch.Tensor],
    actions: list[int],
    rewards: list[float],
    gamma: float = 0.99,
):
    # Compute discounted returns G_t
    discounted_returns = []
    g = 0.0
    for r in reversed(rewards):
        g = r + gamma * g
        discounted_returns.insert(0, g)
    
    returns = torch.tensor(discounted_returns, dtype=torch.float32)
    # Normalize returns for training stability
    returns = (returns - returns.mean()) / (returns.std() + 1e-8)

    state_tensor = torch.stack(states)
    action_tensor = torch.tensor(actions, dtype=torch.long)

    dist, values = model(state_tensor)
    log_probs = dist.log_prob(action_tensor)
    values = values.squeeze(-1)

    # Advantage: return minus baseline V(s)
    advantages = returns - values.detach()

    # Actor loss (policy gradient) and Critic loss (MSE)
    actor_loss = -(log_probs * advantages).mean()
    critic_loss = nn.functional.mse_loss(values, returns)
    total_loss = actor_loss + 0.5 * critic_loss

    optimizer.zero_grad()
    total_loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=0.5)
    optimizer.step()

    return actor_loss.item(), critic_loss.item()
```

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read chapter 13 (Policy Gradient Methods) of [Sutton and Barto: Reinforcement Learning: An Introduction](http://incompleteideas.net/book/the-book-2nd.html).
   - Trace the proof of the Policy Gradient Theorem in section 13.2 carefully line by line.
   - Note why the gradient of the state distribution $\nabla_\theta d^\pi(s)$ does not appear in the final expectation.
2. Read [Part 3: Intro to Policy Optimization](https://spinningup.openai.com/en/latest/spinningup/rl_intro3.html) from OpenAI's Spinning Up.
   - Verify how the trajectory-level policy gradient reduces to advantage-weighted log-probabilities.
3. Complete Unit 4 (REINFORCE) and Unit 8 (PPO) of the [Hugging Face Deep RL Course](https://huggingface.co/learn/deep-rl-course/unit0/introduction).
4. Read the original PPO paper: [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347) (Schulman et al., 2017).
5. Read [The 37 Implementation Details of Proximal Policy Optimization](https://iclr-blog-track.github.io/2022/03/25/ppo-implementation-details/) and summarize the five details with the largest impact on policy convergence.

</div>

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Policy Gradient Algorithms](https://lilianweng.github.io/posts/2018-04-08-policy-gradient/) by Lilian Weng: Detailed, unified mathematical survey of REINFORCE, DDPG, TRPO, and PPO.
- [High-Dimensional Continuous Control Using Generalized Advantage Estimation](https://arxiv.org/abs/1506.02438): Schulman et al.'s original derivation of GAE.
- [CleanRL PPO Implementation](https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/ppo.py): Heavily referenced, single-file PyTorch implementation documenting all standard PPO engineering tricks.

### Knowledge check

Use these questions to verify your understanding of policy gradient methods:

1. [Why can policy gradient methods directly handle continuous action spaces while value-based methods struggle?](#introduction)
2. [How does the log-derivative trick allow us to compute gradients of expected returns without differentiating through the environment transition dynamics?](#the-policy-gradient-theorem-and-the-log-derivative-trick)
3. [Why does subtracting an arbitrary state-dependent baseline b(s) leave the expected policy gradient completely unbiased?](#reinforce-and-variance-reduction-via-baselines)
4. [What role does the lambda hyperparameter play in Generalized Advantage Estimation (GAE)?](#actor-critic-architectures-and-generalized-advantage-estimation-gae)
5. [In PPO's clipped surrogate objective, why does the loss stop rewarding probability ratio increases beyond 1 + epsilon when advantage is positive?](#trust-regions-and-proximal-policy-optimization-ppo)
