### Introduction

Everything in ML Essentials so far has been supervised: each example came with a label, and the model learned to predict it. Often you don't have labels. You have 4,000 support tickets nobody has tagged, 600 failed traces from last week, or a pile of user questions, and you want to know what's in there before you decide what to build or fix.

**Unsupervised learning** finds structure in data without labels. The most common kind is **clustering**: putting similar examples into groups so you can read a few from each group instead of all of them. This lesson teaches the classic clustering algorithm, k-means, first by hand and then with scikit-learn. You'll also learn the habits that make clustering trustworthy: scaling your features, choosing the number of clusters with evidence, and looking at the result before you believe it.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- What makes learning unsupervised, and where clustering shows up in AI engineering.
- Euclidean distance, the measure of "similar" that k-means uses.
- The k-means algorithm, worked by hand on six points.
- Running k-means in scikit-learn, and what `n_init` and `random_state` do.
- Why features must be scaled before clustering.
- Choosing the number of clusters with inertia, the elbow and the silhouette score.
- PCA for plotting, clustering text, and where k-means fails.

### Learning without labels

In supervised learning you have features $X$ and labels $y$, and you can grade every prediction against the right answer. In unsupervised learning you only have $X$. There is no right answer to grade against, so the algorithm's job is different: describe how the data is organized. Which examples resemble each other? Are there natural groups? Which examples are unusual?

That missing answer key changes how you work. A classifier comes with a score you can trust, such as test accuracy. A clustering has no accuracy, only measures of how tidy the groups are, and a tidy grouping can still be useless. So clustering is mainly a tool for **exploration**: it proposes groups, and a human reads them and decides what they mean. Keep that division of labor in mind for the rest of the lesson.

### Where clustering helps an AI engineer

You won't often ship a clustering model to users. You'll use clustering to understand data faster:

- **Error analysis at scale.** In [Error Analysis and Labeling](#/lessons/core/error-analysis-and-labeling) you read traces one by one and grouped your notes into failure categories. With 100 traces that's an afternoon. With 5,000 it isn't. Clustering the failed traces first gives you candidate groups, and reading five traces from each group is a fast way to find failure modes you hadn't seen. You still name and define the categories yourself.
- **Finding topics.** Cluster a month of user queries or support tickets to see what people actually ask about. A large cluster you have no prompt, tool or document for is a gap in your product.
- **Deduplication.** Near-identical examples land in the same tiny, tight cluster. That's how you find the same templated message repeated 300 times in your eval set, or copies that crossed your train and test splits.
- **Exploring embeddings.** In the RAG section you'll turn text into embeddings, vectors that capture meaning. Clustering and plotting those vectors is the standard way to see what a collection of documents contains.

### Measuring distance

Clustering needs a definition of "similar." K-means uses **Euclidean distance**: the straight-line distance between two points, the one you'd measure with a ruler. Each example is a point whose coordinates are its feature values. For two points with two features each:

$$
d(p, q) = \sqrt{(p_1 - q_1)^2 + (p_2 - q_2)^2}
$$

Subtract each coordinate, square the differences, add them up and take the square root. With more features you add more squared terms; nothing else changes. For example, the distance from $(2, 1)$ to $(7, 9)$ is $\sqrt{5^2 + 8^2} = \sqrt{89} \approx 9.43$.

When you only need to know which of two points is closer, you can skip the square root. The **squared distance** is smaller whenever the distance is smaller, so it gives the same answer with less arithmetic. That's what the hand example below uses. (The RAG section's Vectors and Similarity lesson adds cosine similarity, the other common measure, and shows how the two relate.)

### K-means by hand

**K-means** splits the data into $k$ clusters, where you choose $k$. Each cluster has a **centroid**, its center point, which is the average of the points in it. The algorithm repeats two steps:

1. **Assign:** put each point in the cluster whose centroid is nearest.
1. **Update:** move each centroid to the average of the points now assigned to it.

It stops when an assign step changes nothing. To start, it needs $k$ initial centroids, and the simplest choice is $k$ of the points themselves, picked at random.

Here are six failed agent traces, each described by two numbers: how many tool calls it made, and how many thousand tokens it used.

| Trace | Tool calls | Thousand tokens |
|---|---|---|
| A | 2 | 1 |
| B | 1 | 3 |
| C | 3 | 2 |
| D | 7 | 9 |
| E | 8 | 6 |
| F | 6 | 6 |

Use $k = 2$, and suppose the random start picked A and B, so the starting centroids are $c_1 = (2, 1)$ and $c_2 = (1, 3)$.

**Round 1, assign.** Squared distance from each point to each centroid:

| Point | To $c_1$ | To $c_2$ | Nearest |
|---|---|---|---|
| A $(2, 1)$ | $0^2 + 0^2 = 0$ | $1^2 + 2^2 = 5$ | $c_1$ |
| B $(1, 3)$ | $1^2 + 2^2 = 5$ | $0$ | $c_2$ |
| C $(3, 2)$ | $1^2 + 1^2 = 2$ | $2^2 + 1^2 = 5$ | $c_1$ |
| D $(7, 9)$ | $5^2 + 8^2 = 89$ | $6^2 + 6^2 = 72$ | $c_2$ |
| E $(8, 6)$ | $6^2 + 5^2 = 61$ | $7^2 + 3^2 = 58$ | $c_2$ |
| F $(6, 6)$ | $4^2 + 5^2 = 41$ | $5^2 + 3^2 = 34$ | $c_2$ |

**Round 1, update.** Cluster 1 is $\{A, C\}$ and cluster 2 is $\{B, D, E, F\}$. Average each coordinate:

$$
\begin{aligned}
c_1 &= \left( \frac{2 + 3}{2},\ \frac{1 + 2}{2} \right) = (2.5,\ 1.5) \\[4pt]
c_2 &= \left( \frac{1 + 7 + 8 + 6}{4},\ \frac{3 + 9 + 6 + 6}{4} \right) = (5.5,\ 6)
\end{aligned}
$$

A bad start put B with the big traces, but the update already pulled $c_2$ toward them.

**Round 2, assign.**

| Point | To $c_1$ | To $c_2$ | Nearest |
|---|---|---|---|
| A $(2, 1)$ | $0.5$ | $37.25$ | $c_1$ |
| B $(1, 3)$ | $4.5$ | $29.25$ | $c_1$ (moved) |
| C $(3, 2)$ | $0.5$ | $22.25$ | $c_1$ |
| D $(7, 9)$ | $76.5$ | $11.25$ | $c_2$ |
| E $(8, 6)$ | $50.5$ | $6.25$ | $c_2$ |
| F $(6, 6)$ | $32.5$ | $0.25$ | $c_2$ |

B is closer to $c_1$ now (for B: $(1 - 2.5)^2 + (3 - 1.5)^2 = 2.25 + 2.25 = 4.5$), so it switches cluster.

**Round 2, update.** The clusters are $\{A, B, C\}$ and $\{D, E, F\}$:

$$
\begin{aligned}
c_1 &= \left( \frac{2 + 1 + 3}{3},\ \frac{1 + 3 + 2}{3} \right) = (2,\ 2) \\[4pt]
c_2 &= \left( \frac{7 + 8 + 6}{3},\ \frac{9 + 6 + 6}{3} \right) = (7,\ 7)
\end{aligned}
$$

**Round 3, assign.** Every point stays where it is (A is 1 from $c_1$ and 61 from $c_2$, D is 74 from $c_1$ and 4 from $c_2$, and so on), so the algorithm stops. It found the two groups you'd draw by eye: small, cheap failures and big, expensive ones.

One more number is worth computing: the **inertia**, the sum of each point's squared distance to its own centroid. Here it's $1 + 2 + 1$ for cluster 1 plus $4 + 2 + 2$ for cluster 2, which is $12$. Lower inertia means tighter clusters. Each assign and update step can only lower it or leave it alone, which is why k-means always stops.

### K-means in scikit-learn

The same six points in scikit-learn. Make a new project with `uv init` and `uv add scikit-learn numpy`.

```python
# kmeans_by_hand.py: the six traces from the hand example, clustered by scikit-learn.
# setup: uv add scikit-learn numpy
import numpy as np
from sklearn.cluster import KMeans

# One row per failed trace: [tool calls, thousands of tokens].
X = np.array([[2, 1], [1, 3], [3, 2], [7, 9], [8, 6], [6, 6]])
names = ["A", "B", "C", "D", "E", "F"]

kmeans = KMeans(n_clusters=2, n_init=10, random_state=0)
labels = kmeans.fit_predict(X)     # fit, then return the cluster of each row

for name, point, label in zip(names, X, labels):
    print(f"{name} {point} -> cluster {label}")
print("centroids:", kmeans.cluster_centers_.tolist())
print("inertia:", kmeans.inertia_)
print("new trace [4, 3] -> cluster", kmeans.predict([[4, 3]])[0])
```

```text
A [2 1] -> cluster 1
B [1 3] -> cluster 1
C [3 2] -> cluster 1
D [7 9] -> cluster 0
E [8 6] -> cluster 0
F [6 6] -> cluster 0
centroids: [[7.0, 7.0], [2.0, 2.0]]
inertia: 12.0
new trace [4, 3] -> cluster 1
```

Same groups, same centroids, same inertia as by hand. Notice that the small traces are "cluster 1" here, not cluster 0. Cluster numbers are arbitrary names, and a different run can swap them, so never hard-code "cluster 2 means timeouts" without checking.

Two settings matter:

- **`n_init=10`** runs the whole algorithm 10 times from different starting centroids and keeps the run with the lowest inertia. A single run can get stuck in a poor grouping when it starts badly. scikit-learn also picks smarter starting points than "any $k$ points at random": its default, **k-means++**, chooses starting centroids that are spread far apart.
- **`random_state=0`** fixes the random choices so you get the same clusters every run, just as it fixed the train/test split in Supervised Learning.

`predict` assigns a new point to the nearest centroid, so a fitted model can sort next week's traces into this week's groups.

### Scaling features first

Real features come in different units. A trace might have 7,000 tokens, 45 seconds of latency and 3 tool calls. Euclidean distance adds the squared differences together, so a difference of 1,500 tokens completely swamps a difference of 40 seconds. In effect, k-means only looks at the feature with the biggest numbers.

The fix is **standardization**: for each feature, subtract its mean and divide by its standard deviation (how spread out it is). Afterward every feature has mean 0 and standard deviation 1, so each one counts about equally. scikit-learn's `StandardScaler` does this, and putting it in a pipeline (from Overfitting and Baselines) makes sure it's fit and applied consistently.

This script makes 300 fake failed traces of three hidden kinds, then clusters them with and without scaling:

```python
# cluster_traces.py: 300 made-up failed traces, clustered with and without scaling.
# setup: uv add scikit-learn numpy matplotlib
import numpy as np
from sklearn.cluster import KMeans
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(seed=0)


def make_traces(n, tokens, seconds, tool_calls):
    """n fake traces scattered around a typical (tokens, seconds, tool calls)."""
    return np.column_stack([rng.normal(tokens, 1500, n),
                            rng.normal(seconds, 3, n),
                            rng.normal(tool_calls, 1.5, n)])


# Three hidden kinds of failure. KMeans is never told about them.
X = np.vstack([make_traces(100, 6000, 8, 2),     # quick wrong answers
               make_traces(100, 7000, 45, 3),    # timeouts on a slow tool
               make_traces(100, 9000, 20, 14)])  # loops that call tools again and again
kind = np.repeat([0, 1, 2], 100)                 # kept only to check the result

for name, model in [("raw", KMeans(n_clusters=3, n_init=10, random_state=0)),
                    ("scaled", make_pipeline(StandardScaler(),
                                             KMeans(n_clusters=3, n_init=10, random_state=0)))]:
    labels = model.fit_predict(X)
    # One row per hidden kind; how many of its 100 traces landed in each cluster.
    table = np.array([np.bincount(labels[kind == t], minlength=3) for t in range(3)])
    print(f"{name}:\n{table}")
```

```text
raw:
[[39 57  4]
 [56 33 11]
 [37  3 60]]
scaled:
[[  0   1  99]
 [100   0   0]
 [  0 100   0]]
```

Each row is one hidden kind of failure, and each column is a cluster. Without scaling, every kind is smeared across several clusters, because k-means grouped the traces almost entirely by token count. With scaling, each kind gets its own cluster and only one trace out of 300 is misplaced. Same data, same algorithm, one line of preprocessing.

### Choosing k

K-means makes you pick $k$, and when exploring you rarely know the right answer. Two measures help.

**Inertia and the elbow.** Inertia always falls as $k$ grows: with one cluster per point it reaches zero. So don't look for the lowest value. Look for the **elbow**, the $k$ after which adding clusters stops helping much.

The **silhouette score** asks, for each point, how much closer it is to its own cluster than to the next-nearest cluster. It runs from $-1$ to $1$: near 1 means tight, well-separated clusters; near 0 means points sit on the borders; negative means many points are probably in the wrong cluster. Unlike inertia, it can go down as $k$ grows, so you can look for a peak.

Add this to the end of `cluster_traces.py`:

```python
# Add to cluster_traces.py: try several k and print both scores.
from sklearn.metrics import silhouette_score

print(" k   inertia  silhouette")
for k in range(2, 7):
    model = make_pipeline(StandardScaler(), KMeans(n_clusters=k, n_init=10, random_state=0))
    labels = model.fit_predict(X)
    scaled = model[0].transform(X)   # step 0 of the pipeline is the scaler
    print(f"{k:2} {model[-1].inertia_:9.1f}  {silhouette_score(scaled, labels):10.3f}")
```

```text
 k   inertia  silhouette
 2     492.7       0.460
 3     204.9       0.617
 4     163.7       0.552
 5     123.8       0.503
 6      89.6       0.449
```

Going from 2 to 3 clusters cuts inertia by more than half; after that, each extra cluster buys much less. That's the elbow, at 3. The silhouette score agrees: it peaks at $k = 3$. On real data the signals are rarely this clean, and the two measures can disagree. Treat them as a shortlist, then read examples from each cluster and keep the $k$ whose groups you can actually name. For error analysis, a slightly too large $k$ is fine: merging two clusters that turn out to be the same failure is easy.

### Seeing clusters with PCA

You can only plot two or three features at once, and real data often has dozens (embeddings have hundreds). **PCA** (principal component analysis) squashes many features into a few new ones, called **components**, chosen to keep as much of the spread in the data as possible. The first component is the direction along which the points vary the most; the second is the next-most-varied direction at a right angle to the first. You don't need the math to use it: think of PCA as finding the best camera angle for a photo of a cloud of points.

Add this to the end of `cluster_traces.py`:

```python
# Add to cluster_traces.py: squash 3 scaled features into 2 and plot them.
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA

model = make_pipeline(StandardScaler(), KMeans(n_clusters=3, n_init=10, random_state=0))
labels = model.fit_predict(X)
pca = PCA(n_components=2)
points = pca.fit_transform(model[0].transform(X))
print("share of variance kept:", pca.explained_variance_ratio_.round(3))

plt.scatter(points[:, 0], points[:, 1], c=labels, s=12)
plt.xlabel("component 1")
plt.ylabel("component 2")
plt.title("300 failed traces, colored by k-means cluster")
plt.savefig("clusters.png", dpi=120)
```

```text
share of variance kept: [0.54  0.338]
```

The two components keep 54% and 34% of the variation, about 88% together, and `clusters.png` shows three separate blobs in three colors. Use PCA for looking, and be careful about reading too much into it: points that overlap in 2-D may be far apart in the full data, and the components don't mean "tokens" or "seconds" anymore, just mixtures of them.

### Clustering text

You can cluster text the same way once it's numbers. You already know one way to make text into numbers: TF-IDF from Supervised Learning. This optional example clusters the 20 Newsgroups posts from that lesson, pretending we don't have their labels:

```python
# cluster_posts.py: find topics in text nobody has labeled.
# setup: uv add scikit-learn pandas
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.datasets import fetch_20newsgroups
from sklearn.feature_extraction.text import TfidfVectorizer

CATEGORIES = ["comp.graphics", "rec.autos", "sci.med", "talk.politics.guns"]
data = fetch_20newsgroups(subset="train", categories=CATEGORIES,
                          remove=("headers", "footers", "quotes"), random_state=0)

# TF-IDF rows already have length 1, so no StandardScaler here.
vectorizer = TfidfVectorizer(stop_words="english", min_df=5, max_df=0.5)
X = vectorizer.fit_transform(data.data)
kmeans = KMeans(n_clusters=4, n_init=10, random_state=0).fit(X)

# Describe each cluster by the words closest to its centroid.
words = vectorizer.get_feature_names_out()
for k, centroid in enumerate(kmeans.cluster_centers_):
    top = centroid.argsort()[-6:][::-1]
    size = (kmeans.labels_ == k).sum()
    print(f"cluster {k} ({size:4} posts): {', '.join(words[top])}")

# Only now peek at the real labels, to see how well the clusters match.
topic = [data.target_names[t] for t in data.target]
print(pd.crosstab(topic, kmeans.labels_, rownames=["true topic"], colnames=["cluster"]))
```

```text
cluster 0 ( 519 posts): thanks, graphics, know, files, image, does
cluster 1 ( 269 posts): gun, guns, people, don, law, weapons
cluster 2 (1459 posts): car, just, like, don, think, know
cluster 3 (  71 posts): dsl, cadre, chastity, shameful, n3jxp, skepticism
cluster               0    1    2   3
true topic                           
comp.graphics       461    0  123   0
rec.autos            19   10  565   0
sci.med              34    0  489  71
talk.politics.guns    5  259  282   0
```

This is what real clustering output looks like, and it's instructive. Clusters 0 and 1 found graphics and guns. Cluster 2 is a catch-all of 1,459 chatty posts, which swallowed almost all of autos and medicine. Cluster 3 is the surprise: 71 medical posts that share one person's email signature, which the footer removal missed. Nobody asked for a "signature" cluster, but it's exactly the kind of near-duplicate you'd want to find before training or evaluating anything. Clustering on **embeddings**, which you'll meet in the RAG section, usually gives cleaner topics than TF-IDF, because posts that say the same thing in different words end up close together.

### Where k-means struggles

K-means is fast and simple, and its assumptions show in the results:

- **It expects round, similar-sized blobs.** Every point goes to its nearest centroid, so clusters are carved by straight boundaries halfway between centroids. Long, curved or nested shapes get chopped up, and one huge cluster next to a small one tends to be split wrongly.
- **You must choose $k$.** The elbow and silhouette help, but the choice is still yours.
- **It's sensitive to the start.** A bad initialization can leave it in a poor grouping. `n_init` and k-means++ reduce this, and `random_state` makes it repeatable.
- **Every point must join a cluster.** Outliers and junk get forced into some group and drag its centroid around. The catch-all cluster above is a milder version of this.
- **It depends on scale and on your features.** Unscaled numbers, or features that don't capture what you care about, give confident-looking nonsense.

When these bite, scikit-learn has other clustering algorithms. **DBSCAN** and **HDBSCAN** find clusters of any shape, pick the number of clusters themselves, and label outliers as noise; **agglomerative clustering** builds a tree of merges that you can cut at any level. Whatever you use, the final check is the same as in error analysis: read examples from each cluster.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Watch [StatQuest's k-means clustering video](https://www.youtube.com/watch?v=4b5d3muPQmA). It animates the assign and update steps and the elbow plot, which is a good check on your hand calculation.
1. Work through the k-means pages of [Google's clustering course](https://developers.google.com/machine-learning/clustering), a free short course from the team behind the Machine Learning Crash Course.
   - Read the pages on what clustering is, preparing data, and the [advantages and disadvantages of k-means](https://developers.google.com/machine-learning/clustering/kmeans/advantages-disadvantages). The data-preparation pages cover scaling in more depth than this lesson.
1. Read the overview table and the K-means section of [scikit-learn's clustering guide](https://scikit-learn.org/stable/modules/clustering.html).
   - The table at the top compares algorithms by the cluster shapes they handle. Then look at the plots in [Demonstration of k-means assumptions](https://scikit-learn.org/stable/auto_examples/cluster/plot_kmeans_assumptions.html), which shows each limitation from this lesson on real output.
1. Practice: write k-means yourself in NumPy, in about 20 lines.
   - Write `kmeans(X, initial_centroids)` that loops assign and update until the assignments stop changing, and returns the labels and centroids. Use the `argmin` of squared distances for the assign step.
   - Check it on the six traces with A and B as starting centroids. It should reproduce every round of the hand example. Then start from D and E instead and see whether it takes fewer rounds.
   - If NumPy broadcasting feels shaky, redo `02_cosine_top_k` in the [data exercise set](https://github.com/espiNovah/project-mimir/tree/main/exercises/data) first. Computing every point-to-centroid distance at once uses the same trick.
1. Practice: cluster something real.
   - Take the traces you labeled in Error Analysis and Labeling (or the 20 Newsgroups posts). Turn them into numbers, with TF-IDF for text or a few numeric fields such as tokens, latency and tool calls, scaled. Run k-means for several values of $k$, choose one using inertia, silhouette and reading, and write one sentence naming each cluster. Did any cluster match one of your hand-made failure categories? Did any reveal something you'd missed?

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What makes learning unsupervised, and why can't you report an accuracy for a clustering?](#learning-without-labels)
- [Name three ways an AI engineer might use clustering.](#where-clustering-helps-an-ai-engineer)
- [How do you compute the Euclidean distance between two points, and why can you skip the square root when comparing distances?](#measuring-distance)
- [What are the two repeated steps of k-means, and when does it stop?](#k-means-by-hand)
- [What do `n_init` and `random_state` do in scikit-learn's `KMeans`?](#k-means-in-scikit-learn)
- [Why does k-means give poor clusters on unscaled features measured in different units?](#scaling-features-first)
- [Why can't you choose k by picking the lowest inertia, and what does the silhouette score add?](#choosing-k)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [StatQuest's step-by-step PCA video](https://www.youtube.com/watch?v=FgakZw6K1QQ) explains where the components come from, with pictures instead of linear algebra.
- [scikit-learn's silhouette analysis example](https://scikit-learn.org/stable/auto_examples/cluster/plot_kmeans_silhouette_analysis.html) draws a silhouette plot for each candidate $k$, a more detailed way to compare choices than one average score.
- [Clustering text documents using k-means](https://scikit-learn.org/stable/auto_examples/text/plot_document_clustering.html), from scikit-learn's gallery, extends `cluster_posts.py` with dimensionality reduction and clustering quality scores on the same 20 Newsgroups data.
- [scikit-learn's preprocessing guide](https://scikit-learn.org/stable/modules/preprocessing.html) covers `StandardScaler` and its alternatives, such as `MinMaxScaler` and `RobustScaler` for data with outliers.
