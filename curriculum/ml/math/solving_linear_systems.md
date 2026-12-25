### Introduction

In [Matrices and Probability](#/lessons/ml/matrices-and-probability) you used a matrix to push a vector forward: given $A$ and $\mathbf{x}$, compute $A\mathbf{x}$. A lot of real work runs that question backwards. You know the output and the transformation, and you want the input that produced it. Which mix of data sources hits a token budget exactly? Which weights make a linear model reproduce the scores you measured? Which combination of features explains an embedding? Each of these is a **system of linear equations**, and solving one is among the oldest and most useful tricks in applied math.

This lesson teaches you to solve small systems by hand, so the idea is concrete, and then to hand the job to NumPy, which is what you will do at work. Along the way you will meet three ideas that keep coming back in machine learning: the **determinant** (does this matrix squash space flat?), the **inverse** (can this transformation be undone?) and **eigenvectors** (which directions does this matrix only stretch?). None of this needs more than the school algebra from [Math You Need](#/lessons/ml/math-you-need).

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- How to write several equations at once as $A\mathbf{x} = \mathbf{b}$.
- Solving 2×2 and 3×3 systems by elimination and back-substitution.
- What a determinant measures, and how to compute it for 2×2 and 3×3 matrices.
- The inverse of a matrix, when it doesn't exist, and why a system can have zero, one or infinitely many solutions.
- Rank, as a count of the information a matrix really holds.
- Eigenvalues and eigenvectors of a 2×2 matrix.
- Using `numpy.linalg`, and why you should call `solve` instead of `inv`.

### Equations as a matrix problem

Suppose you are building a fine-tuning dataset from two sources: code examples, which average 500 tokens each, and chat examples, which average 200. You want exactly 1,000 examples and a budget of exactly 380,000 tokens. Call the number of code examples $x$ and the number of chat examples $y$:

$$
\begin{aligned}
x + y &= 1000 && (\text{examples}) \\
500x + 200y &= 380000 && (\text{tokens})
\end{aligned}
$$

Look at the left-hand sides. Each one is a row of fixed numbers (the **coefficients**) times the same unknowns. That is exactly a matrix times a vector:

$$
A = \begin{bmatrix} 1 & 1 \\ 500 & 200 \end{bmatrix}
\qquad
\mathbf{x} = \begin{bmatrix} x \\ y \end{bmatrix}
\qquad
\mathbf{b} = \begin{bmatrix} 1000 \\ 380000 \end{bmatrix}
\qquad
A\mathbf{x} = \mathbf{b}
$$

*In words: the matrix of coefficients times the vector of unknowns equals the vector of targets.*

$A$ holds the coefficients, $\mathbf{x}$ is the vector of unknowns, and $\mathbf{b}$ is the vector of targets. Every linear system, whether it has 2 unknowns or 20,000, has this shape. The skill of turning a word problem into $A$, $\mathbf{x}$ and $\mathbf{b}$ matters more than any solving technique, because once you have that, NumPy does the rest.

The same pattern appears when you fit a model. A linear model predicts $\text{score} = w_1 f_1 + w_2 f_2 + w_3 f_3$. If you have three examples with known features and known scores, each example gives one equation, and the unknown weights $w_1, w_2, w_3$ are your $\mathbf{x}$. The feature table is $A$, and the scores are $\mathbf{b}$.

### Elimination by hand

**Elimination** solves a system by subtracting multiples of one equation from another until each equation has fewer unknowns. Subtracting equations is allowed because both sides of each equation are equal, so you are subtracting equal amounts from both sides.

For the dataset mix, subtract 500 times the first equation from the second. The $x$ terms cancel:

$$
\begin{aligned}
(500x + 200y) - (500x + 500y) &= 380000 - 500000 \\
-300y &= -120000 \\
y &= 400
\end{aligned}
$$

Then put $y = 400$ back into the first equation: $x + 400 = 1000$, so $x = 600$. That last step, solving the bottom equation and substituting upward, is **back-substitution**. Check the answer against the token budget: $500 \times 600 + 200 \times 400 = 300000 + 80000 = 380000$. Always check, because a sign slip is the most common error.

A 3×3 system works the same way, just with more bookkeeping. Here are three equations in three unknowns, which could be the three-example weight-fitting problem from the previous section:

$$
\begin{aligned}
x + 2y + z &= 8 \\
2x + y - z &= 1 \\
x - y + 2z &= 5
\end{aligned}
$$

Write only the numbers, with the right-hand side after a bar. This is the **augmented matrix**. Call its rows $R_1$, $R_2$ and $R_3$:

$$
\left[\begin{array}{rrr|r}
1 & 2 & 1 & 8 \\
2 & 1 & -1 & 1 \\
1 & -1 & 2 & 5
\end{array}\right]
$$

The plan is to make zeros below the diagonal, one column at a time:

| Step | New row |
|---|---|
| $R_2 \leftarrow R_2 - 2R_1$ | $[\,0 \;\; {-3} \;\; {-3} \;\; \vert \;\; {-15}\,]$ |
| $R_3 \leftarrow R_3 - R_1$ | $[\,0 \;\; {-3} \;\; 1 \;\; \vert \;\; {-3}\,]$ |
| $R_2 \leftarrow R_2 / ({-3})$ | $[\,0 \;\; 1 \;\; 1 \;\; \vert \;\; 5\,]$ |
| $R_3 \leftarrow R_3 + 3R_2$ | $[\,0 \;\; 0 \;\; 4 \;\; \vert \;\; 12\,]$ |

The last row now says $4z = 12$, so $z = 3$. Row 2 says $y + z = 5$, so $y = 2$. Row 1 says $x + 2 \cdot 2 + 3 = 8$, so $x = 1$. Check in the third original equation: $1 - 2 + 6 = 5$. The solution is $(x, y, z) = (1, 2, 3)$.

The **pivot** of a row is its first non-zero entry: here, the 1, the 1 and the 4 on the diagonal. Elimination is just "use each pivot to clear the entries below it." This algorithm, called **Gaussian elimination**, is what NumPy runs under the hood (in a carefully optimized form called LU decomposition).

### Determinants measure how space scales

A matrix transforms space. Picture a 1-by-1 square on a grid and push it through a 2×2 matrix: it lands as a parallelogram. The **determinant** of the matrix is the area of that parallelogram. In 3D, it is the volume a unit cube becomes. So the determinant is a single number that says how much the matrix scales area or volume.

For a 2×2 matrix the formula is the product of the main diagonal minus the product of the other diagonal:

$$
\det \begin{bmatrix} a & b \\ c & d \end{bmatrix} = ad - bc
$$

*In words: multiply down the main diagonal, multiply down the other diagonal, and subtract.*

Some examples make the geometry clear:

- $\begin{bmatrix} 2 & 0 \\ 0 & 3 \end{bmatrix}$ stretches x by 2 and y by 3, so areas grow by 6. Its determinant is $2 \cdot 3 - 0 \cdot 0 = 6$.
- $\begin{bmatrix} 0 & 1 \\ 1 & 0 \end{bmatrix}$ swaps the x and y axes, a mirror image. Its determinant is $0 \cdot 0 - 1 \cdot 1 = -1$. Area is unchanged (size 1), and the **negative sign means the space was flipped**.
- $\begin{bmatrix} 1 & 2 \\ 2 & 4 \end{bmatrix}$ has determinant $1 \cdot 4 - 2 \cdot 2 = 0$. The second column is twice the first, so both axes land on the same line. The whole plane gets **squashed flat** onto a line, and the area becomes 0.

The dataset-mix matrix has determinant $1 \cdot 200 - 1 \cdot 500 = -300$. It isn't zero, which (as you will see in the next section) is why the system had exactly one answer.

For a 3×3 matrix, expand along the first row. For each entry in row 1, cover its row and column, take the 2×2 determinant of what's left, and multiply. The signs alternate $+, -, +$. For the system matrix from the elimination example:

$$
\begin{aligned}
\det \begin{bmatrix} 1 & 2 & 1 \\ 2 & 1 & -1 \\ 1 & -1 & 2 \end{bmatrix}
&= +1 \cdot \bigl(1 \cdot 2 - (-1)(-1)\bigr) - 2 \cdot \bigl(2 \cdot 2 - (-1) \cdot 1\bigr) + 1 \cdot \bigl(2 \cdot (-1) - 1 \cdot 1\bigr) \\[4pt]
&= +1 \cdot 1 - 2 \cdot 5 + 1 \cdot (-3) \\
&= 1 - 10 - 3 \\
&= -12
\end{aligned}
$$

Forgetting the minus sign on the middle term is the classic mistake. Two shortcuts save time: if a matrix is triangular (all zeros below or above the diagonal), its determinant is the product of the diagonal; and if two rows are equal or one is a multiple of another, the determinant is 0.

### The inverse and singular matrices

If a matrix $A$ transforms space, its **inverse**, written $A^{-1}$, undoes the transformation. Multiplying them gives the **identity matrix** $I$, which has 1s on the diagonal and 0s elsewhere and leaves every vector unchanged. With an inverse in hand, $A\mathbf{x} = \mathbf{b}$ becomes $\mathbf{x} = A^{-1}\mathbf{b}$.

For a 2×2 matrix there's a formula: swap the diagonal entries, flip the signs of the other two, and divide everything by the determinant.

$$
\begin{bmatrix} a & b \\ c & d \end{bmatrix}^{-1} = \frac{1}{ad - bc} \begin{bmatrix} d & -b \\ -c & a \end{bmatrix}
$$

*In words: swap the two diagonal entries, negate the other two, and divide every entry by the determinant.*

For $A = \begin{bmatrix} 3 & 1 \\ 5 & 2 \end{bmatrix}$, the determinant is $3 \cdot 2 - 1 \cdot 5 = 1$, so:

$$
\begin{aligned}
A^{-1} &= \begin{bmatrix} 2 & -1 \\ -5 & 3 \end{bmatrix} \\[6pt]
\text{check:}\quad A A^{-1} &= \begin{bmatrix} 3 \cdot 2 + 1 \cdot (-5) & 3 \cdot (-1) + 1 \cdot 3 \\ 5 \cdot 2 + 2 \cdot (-5) & 5 \cdot (-1) + 2 \cdot 3 \end{bmatrix} = \begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix}
\end{aligned}
$$

Notice the division by the determinant. When the determinant is 0, the formula breaks, and that's no accident. A matrix with determinant 0 squashed space flat, and once two different inputs land on the same output, there's no way to tell which one you started with. Such a matrix is called **singular** (or non-invertible). A matrix with a non-zero determinant is **invertible**.

For a square system, this gives a clean rule. If $\det(A) \ne 0$, there is **exactly one** solution. If $\det(A) = 0$, there are either **none** or **infinitely many**, and elimination tells you which:

| | Infinitely many | No solution |
|---|---|---|
| Equation 1 | $x + 2y = 3$ | $x + 2y = 3$ |
| Equation 2 | $2x + 4y = 6$ | $2x + 4y = 7$ |
| After $R_2 - 2R_1$ | $0 = 0$ | $0 = 1$ |

On the left, the second equation is just the first one doubled, so it adds no information: any point on the line $x + 2y = 3$ works. On the right, the equations contradict each other.

Here's where this bites in AI work. If two features in your data carry the same information, say a price in dollars and the same price in cents, the columns of your feature matrix are multiples of each other, the matrix is singular, and "the" best weights don't exist: infinitely many weight combinations fit equally well. Statisticians call this **collinearity**, and it's why a model trained on duplicated features can produce wild, unstable weights.

### Rank in one paragraph

The **rank** of a matrix is the number of truly independent rows (equivalently, columns) it has: the number that don't just repeat information from the others. The 3×3 system matrix above has rank 3, called **full rank**, so it's invertible. $\begin{bmatrix} 1 & 2 \\ 2 & 4 \end{bmatrix}$ has rank 1, because its second row is twice the first. Elimination reveals rank directly: it's the number of pivots left at the end, since a row that merely repeats others turns into all zeros. A square matrix is invertible exactly when it has full rank, which is exactly when its determinant isn't 0. Rank also appears later in this path: LoRA fine-tuning works by learning **low-rank** updates, small matrices that carry only a few independent directions of change.

### Eigenvalues and eigenvectors

Push most vectors through a matrix and they change direction. A few special directions don't: the matrix only stretches, shrinks or flips them. A vector $\mathbf{v}$ with this property is an **eigenvector**, and the stretch factor is its **eigenvalue**, written $\lambda$ (lambda):

$$
A\mathbf{v} = \lambda \mathbf{v} \qquad (\mathbf{v} \text{ is not the zero vector})
$$

*In words: multiplying an eigenvector by the matrix gives the same vector back, just scaled by the number $\lambda$.*

To find the eigenvalues, rearrange to $(A - \lambda I)\mathbf{v} = \mathbf{0}$. A non-zero $\mathbf{v}$ gets sent to zero only if $A - \lambda I$ squashes space flat, which means its determinant is 0. That gives the **characteristic equation**, $\det(A - \lambda I) = 0$. For a 2×2 matrix it simplifies to a quadratic that only needs the **trace** (the sum of the diagonal) and the determinant:

$$
\lambda^2 - (\text{trace}) \cdot \lambda + \det = 0
$$

Take $A = \begin{bmatrix} 4 & 1 \\ 2 & 3 \end{bmatrix}$. The trace is $4 + 3 = 7$ and the determinant is $4 \cdot 3 - 1 \cdot 2 = 10$:

$$
\lambda^2 - 7\lambda + 10 = 0 \;\to\; (\lambda - 5)(\lambda - 2) = 0 \;\to\; \lambda = 5 \text{ or } \lambda = 2
$$

A quick check: the eigenvalues always add up to the trace ($5 + 2 = 7$) and multiply to the determinant ($5 \times 2 = 10$). To find each eigenvector, solve $(A - \lambda I)\mathbf{v} = \mathbf{0}$:

$$
\begin{aligned}
\lambda = 5:&\quad A - 5I = \begin{bmatrix} -1 & 1 \\ 2 & -2 \end{bmatrix} && \text{row 1: } -x + y = 0 \;\to\; \mathbf{v} = (1, 1) \\[6pt]
\lambda = 2:&\quad A - 2I = \begin{bmatrix} 2 & 1 \\ 2 & 1 \end{bmatrix} && \text{row 1: } 2x + y = 0 \;\to\; \mathbf{v} = (1, -2) \\[6pt]
\text{check:}&\quad A(1, 1) = (4 + 1,\ 2 + 3) = (5, 5) = 5 \cdot (1, 1) \\
&\quad A(1, -2) = (4 - 2,\ 2 - 6) = (2, -4) = 2 \cdot (1, -2)
\end{aligned}
$$

Any multiple of an eigenvector is also an eigenvector, so $(3, 3)$ is just as correct as $(1, 1)$.

Why should an AI engineer care? Apply a matrix many times and the eigenvector with the largest eigenvalue takes over. That single fact explains PageRank (the long-run importance of web pages), why gradients explode or vanish when a network multiplies by the same weights over and over (eigenvalues above or below 1), and principal component analysis (PCA), which finds the directions in which your embeddings vary most.

### Linear algebra in NumPy

By hand is for understanding; NumPy is for work. The `numpy.linalg` module has a function for each idea in this lesson. This script runs with `uv run python linalg_demo.py` in a project that has NumPy installed:

```python
import numpy as np

# The 3x3 system from the elimination section: A @ w = b
A = np.array([
    [1.0, 2.0, 1.0],
    [2.0, 1.0, -1.0],
    [1.0, -1.0, 2.0],
])
b = np.array([8.0, 1.0, 5.0])

w = np.linalg.solve(A, b)          # the right tool for "find x in Ax = b"
print("solution:", w)              # [1. 2. 3.]
print("check A @ w:", A @ w)       # [8. 1. 5.]
print("det(A):", np.linalg.det(A)) # about -12, with floating-point noise

# Inverse and eigenvalues of the small examples
M = np.array([[3.0, 1.0], [5.0, 2.0]])
print("inverse:\n", np.linalg.inv(M))

E = np.array([[4.0, 1.0], [2.0, 3.0]])
values, vectors = np.linalg.eig(E)
print("eigenvalues:", values.real)  # .real drops a "+0j" some NumPy versions add
print("eigenvectors (columns):\n", vectors.real)

# Two singular matrices: no unique solution exists for either
T = np.array([[1.0, 2.0], [2.0, 4.0]])  # row 2 is exactly 2 x row 1
try:
    np.linalg.solve(T, np.array([3.0, 7.0]))
except np.linalg.LinAlgError as err:
    print("solve failed:", err)          # Singular matrix

S = np.array([
    [1.0, 2.0, 3.0],
    [4.0, 5.0, 6.0],
    [7.0, 8.0, 9.0],
])                                        # row 3 = 2 x row 2 - row 1
print("det(S):", np.linalg.det(S))        # tiny, but not exactly 0
print("rank(S):", np.linalg.matrix_rank(S))  # 2, not 3
print("solve(S):", np.linalg.solve(S, np.array([1.0, 2.0, 4.0])))  # no error, nonsense
```

On our machine the output was:

```text
solution: [1. 2. 3.]
check A @ w: [8. 1. 5.]
det(A): -11.999999999999995
inverse:
 [[ 2. -1.]
 [-5.  3.]]
eigenvalues: [5. 2.]
eigenvectors (columns):
 [[ 0.70710678 -0.4472136 ]
 [ 0.70710678  0.89442719]]
solve failed: Singular matrix
det(S): -9.51619735392994e-16
rank(S): 2
solve(S): [-4.50359963e+15  9.00719925e+15 -4.50359963e+15]
```

Three things in that output deserve a closer look.

First, `eig` returns eigenvectors scaled to length 1, stored as **columns**. The first column, $(0.707, 0.707)$, points the same way as $(1, 1)$. The second, $(-0.447, 0.894)$, is $(1, -2)$ scaled by $-0.447$. Same answers as by hand.

Second, computers store numbers with limited precision (floating point), so results carry tiny rounding errors: the determinant came out as `-11.999999999999995`, not `-12`. That matters most for singular matrices. `det(S)` should be exactly 0, but came out as about `-9.5e-16`. Never test `det(A) == 0`. NumPy caught the 2×2 case because its arithmetic happened to cancel exactly, but for `S` it returned enormous numbers around `1e15` with no error at all. When you suspect a matrix is singular or nearly so, check `np.linalg.matrix_rank` or `np.linalg.cond` (the **condition number**, which grows huge as a matrix gets close to singular) instead of the determinant.

Third, notice that the script never computes `inv(A) @ b` to solve a system, even though the math says $\mathbf{x} = A^{-1}\mathbf{b}$. Computing the full inverse does more work than solving the one system you care about, and it adds more rounding error. `np.linalg.solve` runs elimination directly on `b`. Reach for `inv` only when you truly need the inverse matrix itself, which is rare.

<div class="lesson-note lesson-note--tip" markdown="1">

#### Check every solution

After any `solve`, compute `A @ x` and compare it with `b` using `np.allclose(A @ x, b)`. It takes one line and catches the silent nonsense you saw with `S`.

</div>

### When there are more equations than unknowns

Real data rarely gives you a square system. Fitting a linear model to 10,000 labeled examples with 20 features means 10,000 equations and 20 unknowns, and because the data is noisy, no set of weights satisfies all of them exactly. The question changes from "what solves this?" to "what comes closest?" The standard answer is **least squares**: choose the weights that minimize the sum of squared errors. NumPy provides it as [`np.linalg.lstsq`](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html), and it's the classic way to fit linear regression, the simplest model for the regression problems in [Supervised Learning](#/lessons/core/supervised-learning).

Least squares rests on the same ideas as this lesson: a matrix $A$, a target $\mathbf{b}$, rank, and what happens when columns repeat information. If you continue to the Research Track, [Linear Algebra in Depth](#/lessons/research/linear-algebra-in-depth) derives least squares from geometry and goes further into eigenvectors and the singular value decomposition.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Watch three chapters of 3Blue1Brown's Essence of Linear Algebra. They give you the pictures behind the formulas in this lesson.
   - [The determinant](https://www.3blue1brown.com/lessons/determinant) (chapter 6): watch for the area and flipped-orientation explanations.
   - [Inverse matrices, column space and null space](https://www.3blue1brown.com/lessons/inverse-matrices) (chapter 7): this covers rank and why a zero determinant means no inverse.
   - [Eigenvectors and eigenvalues](https://www.3blue1brown.com/lessons/eigenvalues) (chapter 14): focus on the vectors that stay on their own line.
1. Practice by hand on [Khan Academy Linear Algebra](https://www.khanacademy.org/math/linear-algebra), which has worked videos and exercises.
   - In the "Matrix transformations" unit, do the lessons on determinants and inverses. Skip anything about proofs.
1. Work these on paper, then check them with NumPy:
   - Solve $x + y + z = 6$, $2y + 5z = -4$, $2x + 5y - z = 27$ by elimination.
   - Find the determinant of $\begin{bmatrix} 2 & 1 & 3 \\ 0 & 4 & 1 \\ 1 & 2 & 1 \end{bmatrix}$ by expanding along the first row.
   - Invert $\begin{bmatrix} 2 & 1 \\ 3 & 2 \end{bmatrix}$ with the 2×2 formula, and check that $A A^{-1}$ is the identity.
   - Find the eigenvalues and eigenvectors of $\begin{bmatrix} 2 & 1 \\ 1 & 2 \end{bmatrix}$ with the trace and determinant.
1. Write `systems_lab.py` with NumPy:
   - Implement `gaussian_solve(A, b)` that runs elimination and back-substitution with plain loops (assume no zero pivots). Check it against `np.linalg.solve` on the 3×3 systems in this lesson using `np.allclose`.
   - Implement `eigenvalues_2x2(A)` with the trace-determinant quadratic and the quadratic formula. Compare it with `np.linalg.eig` on `[[4, 1], [2, 3]]` and `[[2, 1], [1, 2]]`.
   - Build a feature matrix whose third column is the first column times 100 (the dollars-and-cents problem). Print its rank and condition number, and explain in a comment what they tell you.
1. Read John D. Cook's short post [Don't invert that matrix](https://www.johndcook.com/blog/2010/01/19/dont-invert-that-matrix/). It explains, from a numerical analyst's view, why `solve` beats `inv`.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [How would you write a word problem with several unknowns as A @ x = b?](#equations-as-a-matrix-problem)
- [What is back-substitution, and when do you use it?](#elimination-by-hand)
- [What does a determinant of 0, or a negative determinant, tell you about a matrix?](#determinants-measure-how-space-scales)
- [Why can a singular matrix have no inverse, and how can a system have no solution or infinitely many?](#the-inverse-and-singular-matrices)
- [What does it mean for a matrix to have full rank?](#rank-in-one-paragraph)
- [How do you find the eigenvalues of a 2×2 matrix from its trace and determinant?](#eigenvalues-and-eigenvectors)
- [Why should you use np.linalg.solve instead of computing the inverse, and why shouldn't you test det(A) == 0?](#linear-algebra-in-numpy)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Mathematics for Machine Learning](https://mml-book.github.io/) is a free book; chapter 2 covers linear systems, Gaussian elimination and rank, and chapter 4 covers determinants and eigenvalues, with exercises.
- [MIT 18.06 Linear Algebra](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/) is Gilbert Strang's full course, free on MIT OpenCourseWare. The first ten lectures cover everything here in more depth.
- [The numpy.linalg reference](https://numpy.org/doc/stable/reference/routines.linalg.html) lists every linear algebra function NumPy provides, including `lstsq`, `cond` and `matrix_rank`.
