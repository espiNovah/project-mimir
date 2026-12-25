### Introduction

A lot of the data an AI engineer handles isn't a flat list. A tool call returns JSON with dicts inside lists inside dicts. A docs folder you want to index has folders inside folders. A website you crawl for a RAG pipeline is a web of pages linking to each other, loops included. An agent's plan is a set of steps where some can't start until others finish.

Nested data that branches but never loops back is a **tree**. Things connected in any pattern, loops allowed, form a **graph**. The natural tool for walking both is **recursion**: a function that calls itself on a smaller piece of the problem.

This lesson builds on the previous one. You already know Big-O, stacks, queues and `collections.deque`. Here you'll use them to write recursive functions, build a linked list and a binary search tree from small classes, and search graphs breadth-first and depth-first. Interviewers love these topics, but you'll also walk nested JSON and crawl link graphs in your own projects within weeks.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- How recursion works: base cases, recursive cases and the call stack.
- Python's recursion limit, `RecursionError`, and when a loop is the better choice.
- Walking nested JSON and directory trees recursively.
- Linked lists, and why Python's built-in list usually beats them.
- Binary search trees: insert, search and in-order traversal.
- Graphs as adjacency lists, searched with breadth-first search (BFS) and depth-first search (DFS).
- Dependency graphs and topological order for agent plans.

### Functions that call themselves

A **recursive function** is one that calls itself. That sounds like a recipe for an infinite loop, and it is, unless every recursive function has two parts:

- A **base case**: an input simple enough to answer directly, with no further calls. This is where the recursion stops.
- A **recursive case**: the function does a little work, then calls itself on a *smaller* version of the problem, one that's closer to the base case.

Here are two tiny examples. Save this as `recursion_basics.py` and run it with `uv run recursion_basics.py`:

```python
import sys


def count_down(n: int) -> None:
    if n == 0:  # base case: stop here
        print("liftoff")
        return
    print(n)
    count_down(n - 1)  # recursive case: a smaller version of the same problem


def total_size(n: int) -> int:
    """Add up 1 + 2 + ... + n, recursively."""
    if n == 0:
        return 0
    return n + total_size(n - 1)


count_down(3)
print(total_size(4))  # 10
print(sys.getrecursionlimit())  # 1000 by default

try:
    total_size(5_000)
except RecursionError as error:
    print("RecursionError:", error)
```

It prints `3`, `2`, `1`, `liftoff`, then `10`, then `1000`, then `RecursionError: maximum recursion depth exceeded`. The last two lines are the subject of a later section.

The trick to writing recursive code is to **trust the smaller call**. When you write `n + total_size(n - 1)`, don't follow every call in your head. Assume `total_size(n - 1)` returns the right answer and ask only: "given that, how do I finish the job for `n`?" If the base case is right and every call moves toward it, the whole thing is right.

### The call stack

So where does Python keep track of all those half-finished calls? In the **call stack**, the same stack you met in the last lesson. Each time a function is called, Python pushes a **frame** onto the stack: a record of that call's local variables and where to resume. When the function returns, its frame is popped and its result goes to the frame underneath.

Here's `total_size(3)` traced step by step, with the top of the stack at the bottom of each list:

```text
call total_size(3)    stack: total_size(3)
call total_size(2)    stack: total_size(3), total_size(2)
call total_size(1)    stack: total_size(3), total_size(2), total_size(1)
call total_size(0)    stack: total_size(3), total_size(2), total_size(1), total_size(0)
total_size(0) returns 0                  (base case, no more calls)
total_size(1) returns 1 + 0 = 1
total_size(2) returns 2 + 1 = 3
total_size(3) returns 3 + 3 = 6
```

Notice the two phases. On the way down, nothing is added; each frame waits, holding its own `n`. On the way back up, each frame finishes its sum.

You've already seen this stack: a traceback is a printout of it, with the outermost call first and the call that failed last. Paste the example into [Python Tutor](https://pythontutor.com/visualize.html) and step through it to watch frames pile up and disappear.

### Recursion limits and when a loop is better

Every frame takes memory, so Python caps how deep the stack may grow. `sys.getrecursionlimit()` reports the cap, usually 1,000. Go past it and Python raises `RecursionError` instead of crashing. That's what happened with `total_size(5_000)`: it needed 5,001 frames.

The two common causes of a `RecursionError` are:

- **A missing or unreachable base case.** If the recursive call doesn't shrink the problem, for example `total_size(n)` calling `total_size(n)`, the recursion never ends. This is a bug, and the fix is in your logic.
- **Input that's simply too deep.** Recursing once per item in a 5,000-item list hits the limit even with perfect logic.

You can raise the limit with `sys.setrecursionlimit`, but treat that as a warning sign, not a fix. Ask whether recursion fits:

- If the data is **linear** (a list, a range, a countdown), use a loop. `sum(range(n + 1))` beats `total_size(n)` on every measure: no depth limit, no frame overhead, clearer to read.
- If the data **branches** (a tree, nested JSON, folders, a graph), recursion is often the clearest choice, because the depth is the number of nesting levels, not the number of items. A JSON response nested 10 levels deep with 50,000 values needs only about 10 frames.

Anything recursive can also be written with a loop and your own explicit stack (a list you `append` to and `pop` from). You'll see that version of depth-first search later in this lesson.

### Walking nested JSON and folders

Here's where recursion earns its place. Model APIs and tools hand you deeply nested JSON, and you often need "every value under this key, wherever it is". A dict can contain lists, which contain dicts, which contain more lists. You don't know how deep it goes, so you can't write the right number of nested `for` loops. Recursion handles any depth:

```python
from typing import Any

# A trimmed-down tool result: dicts inside lists inside dicts.
response = {
    "id": "search_42",
    "results": [
        {"title": "Install guide", "url": "https://docs.example.com/install"},
        {
            "title": "API reference",
            "url": "https://docs.example.com/api",
            "children": [
                {"title": "Auth", "url": "https://docs.example.com/api/auth"},
            ],
        },
    ],
    "next": {"cursor": None, "url": "https://docs.example.com/search?page=2"},
}


def find_key(data: Any, key: str) -> list[Any]:
    """Return every value stored under `key`, however deeply it is nested."""
    found = []
    if isinstance(data, dict):
        for k, value in data.items():
            if k == key:
                found.append(value)
            found.extend(find_key(value, key))  # recurse into the value
    elif isinstance(data, list):
        for item in data:
            found.extend(find_key(item, key))  # recurse into each item
    # Anything else (str, int, None) is a leaf: the base case, nothing to search.
    return found


def depth(data: Any) -> int:
    """How many levels of dicts and lists are there?"""
    if isinstance(data, dict):
        return 1 + max((depth(v) for v in data.values()), default=0)
    if isinstance(data, list):
        return 1 + max((depth(v) for v in data), default=0)
    return 0


for url in find_key(response, "url"):
    print(url)
print("depth:", depth(response))
```

It prints the four URLs in the order they appear, then `depth: 5`. Look at the shape of `find_key`: one branch per kind of container, and a base case for everything else. You'll reuse this shape to redact secrets from logs or flatten a tool result before showing it to a model.

A folder on disk is the same kind of tree. A folder holds files (the leaves) and other folders (smaller trees). `pathlib.Path.iterdir()` lists one level, so recursion does the rest:

```python
from pathlib import Path


def markdown_files(folder: Path) -> list[Path]:
    """Every .md file under folder, however deep."""
    found = []
    for entry in sorted(folder.iterdir()):
        if entry.is_dir():
            found.extend(markdown_files(entry))  # a folder is a smaller tree
        elif entry.suffix == ".md":
            found.append(entry)  # a file is a leaf: the base case
    return found


for path in markdown_files(Path(".")):
    print(path)
```

Run it in a folder holding `README.md`, `docs/intro.md` and `docs/api/auth.md` and it prints all three. In real code, `Path(".").rglob("*.md")` does this in one line, but writing it yourself shows you how to change it, for example to skip `.venv` folders while collecting documents to embed.

### Linked lists

Trees are built from **nodes**: small objects that hold a value plus references to other nodes. The simplest node-based structure is a **singly linked list**, where each node points to the next one and the list only remembers the first node, the **head**. You already know classes and dataclasses, so building one takes a few lines:

```python
from dataclasses import dataclass


@dataclass
class Node:
    value: str
    next: "Node | None" = None


class LinkedList:
    def __init__(self) -> None:
        self.head: Node | None = None

    def prepend(self, value: str) -> None:
        self.head = Node(value, self.head)  # O(1): the new node points at the old head

    def append(self, value: str) -> None:
        new = Node(value)
        if self.head is None:
            self.head = new
            return
        current = self.head
        while current.next is not None:  # O(n): walk to the last node
            current = current.next
        current.next = new

    def contains(self, value: str) -> bool:
        current = self.head
        while current is not None:  # O(n): no shortcut, check every node
            if current.value == value:
                return True
            current = current.next
        return False

    def to_list(self) -> list[str]:
        items, current = [], self.head
        while current is not None:
            items.append(current.value)
            current = current.next
        return items


history = LinkedList()
history.append("user: hi")
history.append("assistant: hello!")
history.prepend("system: be brief")
print(history.to_list())
print(history.contains("user: hi"), history.contains("user: bye"))
```

It prints `['system: be brief', 'user: hi', 'assistant: hello!']` and then `True False`. (The quoted `"Node | None"` is needed because the class `Node` doesn't exist yet while Python is still reading its own definition.)

Adding at the front is O(1): no items shift over, unlike `list.insert(0, x)`. But searching is O(n), and so is reading item number 500, because the only way to reach a node is to walk there from the head.

In everyday Python, **the built-in list usually wins**: it's written in C, keeps items side by side in memory, which processors read quickly, and gives O(1) indexing. For fast adds and removes at both ends, `deque` already exists. So you'll rarely write a linked list at work. What matters is the idea of a node that **points to** other nodes. Give each node two pointers instead of one and you have a tree.

### Binary search trees

A **binary tree** is made of nodes that each have at most two children, `left` and `right`. The top node is the **root**, and nodes with no children are **leaves**. A **binary search tree** (BST) adds one rule: everything in a node's left subtree is smaller than the node's key, and everything in its right subtree is larger.

That rule makes searching work like the binary search from the last lesson. At each node you compare and go left or right, throwing away the other subtree. Insert, search and traversal are all naturally recursive, because each subtree is itself a smaller tree:

```python
from dataclasses import dataclass


@dataclass
class TreeNode:
    key: int
    left: "TreeNode | None" = None
    right: "TreeNode | None" = None


def insert(node: TreeNode | None, key: int) -> TreeNode:
    if node is None:  # base case: found an empty spot
        return TreeNode(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    return node  # equal keys are ignored, like a set


def search(node: TreeNode | None, key: int) -> bool:
    if node is None:
        return False
    if key == node.key:
        return True
    if key < node.key:
        return search(node.left, key)  # the right half is skipped entirely
    return search(node.right, key)


def in_order(node: TreeNode | None) -> list[int]:
    if node is None:
        return []
    return in_order(node.left) + [node.key] + in_order(node.right)


def height(node: TreeNode | None) -> int:
    if node is None:
        return 0
    return 1 + max(height(node.left), height(node.right))


root = None
for latency_ms in [50, 30, 70, 20, 40, 60, 80]:
    root = insert(root, latency_ms)

print(in_order(root))  # sorted, though we inserted out of order
print(search(root, 60), search(root, 65))
print("height:", height(root))

chain = None
for latency_ms in [20, 30, 40, 50, 60, 70, 80]:  # already sorted
    chain = insert(chain, latency_ms)
print("height:", height(chain))
```

The output is:

```text
[20, 30, 40, 50, 60, 70, 80]
True False
height: 3
height: 7
```

Three things to notice:

- **In-order traversal gives sorted output.** Visiting the left subtree, then the node, then the right subtree hands you every key from smallest to largest. That's the BST rule paying off.
- **A balanced tree is fast.** The first tree is **balanced**: its seven keys fit in three levels, so a search makes at most three comparisons. In general a balanced tree has a height of about log n, so search and insert are O(log n), about 20 steps for a million keys.
- **A degenerate tree is a slow linked list.** Insert keys that are already sorted and every new key goes to the right. The tree becomes a chain seven levels tall, and search is O(n). Real systems use **self-balancing** trees to prevent this; the indexes in databases such as Postgres are a wide, balanced relative called the B-tree.

You'll rarely build a BST yourself (a dict or `bisect` usually does the job), but trees are everywhere: JSON, HTML pages, folders, and the syntax tree Python builds from your code before running it.

### Graphs as dicts of lists

Drop a tree's rules (one root, no loops) and you get a **graph**: **nodes** (also called vertices) connected by **edges**. Web pages and their links, and agent steps and their dependencies, are graphs. Edges can be **directed** (page A links to B, but not necessarily back) or undirected (a friendship goes both ways).

The most useful way to store a graph in Python is an **adjacency list**: a dict that maps each node to a list of its neighbors.

```python
links = {
    "home": ["docs", "blog"],
    "docs": ["install", "api"],
    "install": ["home"],  # a cycle: home -> docs -> install -> home
}
```

Finding a node's neighbors is an O(1) dict lookup, and it's already the shape of JSON, so you can save and load it as is.

The new danger is the **cycle**: a path that leads back to where it started. Real sites are full of them. A naive recursive walk would go home, docs, install, home, docs, and so on until `RecursionError`. The fix is a **visited set**: before you process a node, check whether you've already seen it. Set membership is O(1), so this check is cheap.

### Breadth-first and depth-first search

There are two classic ways to visit every node you can reach from a start node:

- **Breadth-first search (BFS)** visits nodes in rings: the start, then everything one edge away, then everything two edges away, and so on. It uses a **queue**: take the oldest node from the front, add its unvisited neighbors to the back. Because it goes ring by ring, BFS finds the **shortest path in hops**: the fewest clicks from the home page to any page.
- **Depth-first search (DFS)** follows one path as far as it goes, then backs up and tries the next branch. It uses a **stack**, either the call stack (recursion) or your own list. DFS is the natural fit for "visit everything connected" and for exploring every possibility.

Here are both, plus a tool for the next section:

```python
from collections import deque
from graphlib import TopologicalSorter

# Which pages link to which: an adjacency list.
links = {
    "home": ["docs", "blog"],
    "docs": ["install", "api"],
    "blog": ["post-1"],
    "install": ["home"],  # a cycle: install -> home -> docs -> install
    "api": ["auth"],
    "post-1": ["api"],
    "auth": [],
}


def bfs_hops(graph: dict[str, list[str]], start: str) -> dict[str, int]:
    """Fewest clicks from start to every reachable page."""
    hops = {start: 0}  # doubles as the visited set
    queue = deque([start])
    while queue:
        page = queue.popleft()
        for nxt in graph.get(page, []):
            if nxt not in hops:
                hops[nxt] = hops[page] + 1
                queue.append(nxt)
    return hops


def dfs(graph: dict[str, list[str]], page: str, visited: set[str]) -> list[str]:
    """Follow each path as deep as it goes before backing up."""
    visited.add(page)
    order = [page]
    for nxt in graph.get(page, []):
        if nxt not in visited:
            order += dfs(graph, nxt, visited)
    return order


print(bfs_hops(links, "home"))
print(dfs(links, "home", set()))

# An agent's plan: each step maps to the steps it depends on.
plan = {
    "write_report": ["summarize", "make_chart"],
    "summarize": ["search_web"],
    "make_chart": ["load_csv"],
}
print(list(TopologicalSorter(plan).static_order()))
```

It prints:

```text
{'home': 0, 'docs': 1, 'blog': 1, 'install': 2, 'api': 2, 'post-1': 2, 'auth': 3}
['home', 'docs', 'install', 'api', 'auth', 'blog', 'post-1']
['search_web', 'load_csv', 'summarize', 'make_chart', 'write_report']
```

Compare the first two lines. BFS reports `api` as two hops away, through `docs`, even though there's a longer route through `blog` and `post-1`. DFS dives from `docs` into `install`, finds `home` already visited (so the cycle is harmless), then goes down `api` to `auth` before it looks at `blog`. Both visit every reachable node exactly once, so both are O(V + E): proportional to the number of nodes (V) plus edges (E).

The `deque` matters: with `list.pop(0)` as the queue, each pop is O(n) and the crawl turns quadratic. That's the bug in exercise 04 of the complexity set. For a very deep graph, swap the recursive DFS for a loop with your own stack list, which has no recursion limit.

<div class="lesson-note lesson-note--tip" markdown="1">

#### A crawler is a BFS

When you build a RAG pipeline over a docs site, a simple crawler is this BFS with the dict replaced by "fetch the page and pull out its links". Add a visited set (or you'll fetch the same page forever), a limit on hops or pages (or you'll crawl the whole internet), and a check that links stay on the site you meant to crawl.

</div>

### Dependency graphs and agent plans

The last line of output above solves a problem you'll meet when building agents. An agent that plans a task often produces steps with dependencies: you can't write the report until you've summarized the search results and made the chart. That's a directed graph where an edge means "must happen before". A valid running order, where every step comes after everything it depends on, is called a **topological order**.

Python's standard library has this built in. `graphlib.TopologicalSorter` takes a dict mapping each node to its **predecessors** (the things it depends on, the opposite direction from the `links` dict) and `static_order()` returns a valid order. If the plan contains a cycle, such as step A waiting for B while B waits for A, it raises `graphlib.CycleError` instead of looping forever. That's a useful check on any plan a model hands you before you execute it. `TopologicalSorter` can also report which steps are ready to run at the same time, which matters later when agents run tools in parallel.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Read three chapters of [*Problem Solving with Algorithms and Data Structures using Python*](https://runestone.academy/ns/books/published/pythonds3/index.html), the free interactive textbook from the last lesson. It covers this lesson's topics in more depth, with code you can run in the page.
   - In "Recursion", read the opening sections up to and including the three laws of recursion and the section on stack frames, which shows how Python implements recursion with a stack. Skip the visual turtle examples if you're short on time.
   - In "Basic Data Structures", read the linked-list sections you skipped last time.
   - In "Trees and Tree Algorithms", read the sections on tree vocabulary, traversals and binary search trees. Skip heaps and AVL trees.
   - In "Graphs and Graph Algorithms", read the sections on vocabulary, the adjacency list, breadth-first search and depth-first search. Skip the later algorithms (shortest weighted paths, spanning trees).
1. Watch the recursion part of [CS50x Week 3: Algorithms](https://cs50.harvard.edu/x/weeks/3/) and the linked-list and tree parts of [CS50x Week 5: Data Structures](https://cs50.harvard.edu/x/weeks/5/). The code is in C, but the pictures of nodes and pointers explain why trees are fast and linked lists are slow better than any text.
1. Paste the `total_size` function with a call to `total_size(3)` (leave out the 5,000-call line), and then the BST example, into [Python Tutor](https://pythontutor.com/visualize.html) and step through them. Watch frames get pushed and popped on the call stack, and watch nodes link together. Ten minutes here will make recursion feel much less magical.
1. Read the [graphlib docs](https://docs.python.org/3/library/graphlib.html) up to and including the `static_order` method, and reread the [deque docs](https://docs.python.org/3/library/collections.html#collections.deque) with BFS in mind.
1. Practice:
   - Do [exercise 04, "Crawl a docs site with a queue", in the complexity set](https://github.com/espiNovah/project-mimir/tree/main/exercises/complexity) if you haven't yet: `uv run pytest complexity/04_crawl_queue` from the `exercises/` folder. It's the BFS from this lesson with a slow queue; fix it with a `deque`. If you've already done it, write a recursive DFS version in a separate file and explain in a comment why its tests for breadth-first order would fail.
   - Write `redact(data, keys)`, a recursive function that returns a copy of nested JSON with the value of every key in `keys` (such as `"api_key"` or `"password"`) replaced by `"***"`, at any depth. Test it with pytest on a dict, a list of dicts and a three-level nesting.
   - Change `bfs_hops` into `shortest_path(graph, start, goal)` that returns the actual list of pages, not just the count. Hint: store each node's parent when you first reach it, then walk back from the goal.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What two parts does every recursive function need, and what happens without the first one?](#functions-that-call-themselves)
- [What does Python push onto the call stack for each call, and when is it popped?](#the-call-stack)
- [When should you use a loop instead of recursion, and why is raising the recursion limit a warning sign?](#recursion-limits-and-when-a-loop-is-better)
- [Why can't plain nested for loops walk JSON of unknown depth?](#walking-nested-json-and-folders)
- [Why is search in a binary search tree O(log n) when balanced but O(n) when keys are inserted in sorted order?](#binary-search-trees)
- [Why does a graph search need a visited set when a tree search doesn't?](#graphs-as-dicts-of-lists)
- [Which search finds the fewest hops between two pages, and which data structure does it use?](#breadth-first-and-depth-first-search)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [VisuAlgo's binary search tree visualization](https://visualgo.net/en/bst) animates insert, search and traversals, including what happens when you insert sorted keys.
- [VisuAlgo's graph traversal visualization](https://visualgo.net/en/dfsbfs) runs BFS and DFS on graphs you draw, step by step, so you can compare their visit orders.
- [The pathlib docs on Path.walk](https://docs.python.org/3/library/pathlib.html#pathlib.Path.walk) describe the standard library's built-in directory-tree walker, the production version of `markdown_files`.
- [The sys docs on setrecursionlimit](https://docs.python.org/3/library/sys.html#sys.setrecursionlimit) explain what the limit protects against and why raising it too far can crash Python.
