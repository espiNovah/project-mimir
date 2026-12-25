"""Generate the SEO-friendly static home page (index.html), sitemap.xml and robots.txt
from curriculum/curriculum.json.

Usage:
    python3 scripts/build.py           # write files
    python3 scripts/build.py --check   # exit 1 if the files are out of date (used by CI)
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://espinovah.github.io/project-mimir/"
REPO_URL = "https://github.com/espiNovah/project-mimir"

TITLE = "Project Mímir: Free Curriculum to Learn AI Agents"
DESCRIPTION = (
    "Learn to build AI agents for free, from zero coding to job-ready. "
    "Python, LLMs, RAG, evals, MCP and agentic systems, with a real project every few lessons."
)
H1 = "Learn to build AI agents, from zero to hired"
LEAD = (
    "Project Mímir is a free, open-source curriculum for becoming an AI engineer. Written lessons, "
    "the best free resources on the internet, and a real project every few lessons that "
    "goes straight into your portfolio."
)
# A shorter version for the hero, with one highlighted phrase. LEAD stays the full text for JSON-LD.
HERO_LEAD_HTML = (
    "A free, open-source curriculum for becoming an AI engineer: written lessons, the best free "
    "resources, and <mark>a real project every few lessons</mark>."
)

# The hero terminal: a short agent run of the kind the curriculum teaches you to build.
# Each row is (css class, label, text, mode). app.js plays the run once on first load:
# "type" rows are typed like a person, "stream" rows arrive in chunks like model output,
# "result" rows appear after a short spinner. Without JavaScript the finished run is shown.
TERMINAL = [
    ("u", "user", "Which open issues mention billing?", "type"),
    ("tool", "tool", 'search_issues("billing")', "stream"),
    ("res", "", "← 3 results", "result"),
    ("tool", "tool", "summarize([412, 418, 431])", "stream"),
    ("res", "", '← "2 duplicate charges, 1 refund"', "result"),
    ("ok", "agent", "#412 = #431, one bug. #418 is a refund.", "stream"),
]


def terminal_html():
    rows = []
    for cls, label, text, mode in TERMINAL:
        prefix = f'<span class="{cls}">{label:<5} ›</span> ' if label else '      '
        text_cls = "tx res" if mode == "result" else "tx"
        rows.append(f'<span class="tl" data-mode="{mode}">{prefix}<span class="{text_cls}">{e(text)}</span></span>')
    rows.append('<span class="tl" data-mode="result"><span class="tx"><span class="ok">✓ done</span>'
                '<span class="res"> · 2 tool calls · eval 18/20 · traced</span></span> <span class="cur"></span></span>')
    return "".join(rows)  # each row is display:block, so no newlines between them

FAQ = [
    ("Is Project Mímir really free?",
     "Yes. Every lesson is free, and every linked resource is free to read or watch. The only cost is a few dollars of AI model usage for some projects, and free local models work for nearly everything."),
    ("Do I need coding experience to start?",
     "No. The Foundations path starts from zero: the terminal, Git, Python, how the web works and how language models work. If you already code, skim Foundations and use its projects to test yourself."),
    ("How long does it take to finish?",
     "Project Mímir is completely self-paced. For someone studying 15 to 20 hours a week, completing the core paths typically takes about 20 to 27 months. Some lessons take an evening, others a week; move at whatever pace lets the material stick."),
    ("What jobs does it prepare me for?",
     "Applied AI roles: AI engineer, agent or automation engineer, forward-deployed or AI solutions engineer, and LLMOps engineer. The Research Track adds the theory needed for a master's degree or research work, and the AI Safety path prepares you for AI safety fellowships, hackathons and research engineering roles."),
    ("How is Project Mímir different from a course or a bootcamp?",
     "It follows the method of The Odin Project: one ordered path, written lessons that link the best free material instead of recording new lectures, and a project you build and publish on GitHub every few lessons."),
]

# "Who it's for": one line per role and the paths it leans on most (path ids, or a
# (label, path id) pair when the focus is a section inside a path).
ROLES = [
    ("AI Engineer", "Ship LLM features into real products: retrieval, structured output, evals and APIs.",
     ["core", "production"]),
    ("Agent Engineer", "Design the tools and agent loops that finish multi-step work on their own.",
     ["agentic", "production"]),
    ("Solutions Engineer", "Sit with customers and turn their messy workflows into working AI systems.",
     ["agentic", ("Integrations", "production")]),
    ("Master's & research", "Learn the math, reinforcement learning and planning that a degree or research lab expects.",
     ["ml", "research"]),
    ("AI Safety", "Prepare for safety fellowships and research engineering: evals, red-teaming, interpretability and control.",
     ["ml", "safety"]),
]

# One-line summaries for the electives list on the home page.
ELECTIVE_BLURBS = {
    "ml": "What's under the hood: a tiny GPT, open models and fine-tuning.",
    "research": "Math, reinforcement learning and planning, for a master's or research roles.",
    "safety": "Evals, red-teaming, interpretability and AI control.",
}

e = html.escape


def lesson_count(path):
    lessons = [l for s in path["sections"] for l in s["lessons"]]
    return len(lessons), sum(1 for l in lessons if l.get("project"))


def json_ld(manifest):
    provider = {"@type": "Organization", "name": "Project Mímir", "url": SITE_URL, "sameAs": [REPO_URL]}
    graph = [
        {"@type": "WebSite", "@id": SITE_URL + "#website", "url": SITE_URL, "name": "Project Mímir",
         "description": DESCRIPTION, "inLanguage": "en"},
        {"@type": "Course", "@id": SITE_URL + "#course", "name": "Project Mímir", "url": SITE_URL,
         "description": LEAD, "provider": provider, "isAccessibleForFree": True,
         "inLanguage": "en", "educationalLevel": "Beginner",
         "teaches": ["Python", "Large language models", "Retrieval-augmented generation", "LLM evaluation",
                     "Model Context Protocol", "AI agents", "LLMOps", "Reinforcement learning"],
         "hasPart": [{"@type": "Course", "name": p["title"], "description": p["description"],
                      "provider": provider, "isAccessibleForFree": True} for p in manifest["paths"]]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)


def render_index(manifest):
    paths = {p["id"]: p for p in manifest["paths"]}
    path_rows, elective_rows = [], []
    for i, p in enumerate(manifest["paths"], 1):
        total, projects = lesson_count(p)
        counts = f"{total} lessons · {projects} project{'' if projects == 1 else 's'}"
        if p.get("optional"):
            blurb = ELECTIVE_BLURBS.get(p["id"], p["description"])
            elective_rows.append(f"""          <li><a class="ele-row" href="#/paths/{p['id']}" data-path="{p['id']}">
            <span class="num">{i:02d}</span><h4>{e(p['title'])}</h4><p>{e(blurb)}</p>
            <span class="arrow sm" aria-hidden="true">↗</span>
          </a></li>""")
            continue
        start = i == 1
        badge = ' <span class="badge">Start here</span>' if start else ""
        path_rows.append(f"""          <li><a class="path-row{' start' if start else ''}" href="#/paths/{p['id']}" data-path="{p['id']}">
            <span class="num">{i:02d}</span>
            <div><h3><span class="name">{e(p['title'])}</span>{badge}</h3><div class="meta">{counts}</div><div class="progress" hidden><i></i></div></div>
            <p>{e(p['description'])}</p>
            <span class="arrow" aria-hidden="true">↗</span>
          </a></li>""")

    def focus_link(f):
        label, pid = (f if isinstance(f, tuple) else (paths[f]["title"], f))
        return f'<a href="#/paths/{pid}">{e(label)}</a>'
    tabs, panels = [], []
    for i, (role, line, focus) in enumerate(ROLES):
        sel = "true" if i == 0 else "false"
        tabs.append(f'<button class="seg-b" type="button" role="tab" id="role-tab-{i}" aria-controls="role-{i}" aria-selected="{sel}"{"" if i == 0 else " tabindex=\"-1\""}>{e(role)}</button>')
        panels.append(f"""          <div class="role-panel" role="tabpanel" id="role-{i}" aria-labelledby="role-tab-{i}">
            <p class="role-line">{e(line)}</p>
            <p class="role-focus"><span>Where you'll spend the most time</span>{''.join(focus_link(f) for f in focus)}</p>
          </div>""")
    faq = "\n".join(f"""        <details class="faq-item"{' open' if i == 0 else ''}><summary><h3>{e(q)}</h3></summary><p>{e(a)}</p></details>""" for i, (q, a) in enumerate(FAQ))
    first = manifest["paths"][0]
    total_lessons = sum(lesson_count(p)[0] for p in manifest["paths"])
    total_projects = sum(lesson_count(p)[1] for p in manifest["paths"])

    return f"""<!doctype html>
<!-- Generated by scripts/build.py from curriculum/curriculum.json. Edit the script, not this file. -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(TITLE)}</title>
  <meta name="description" content="{e(DESCRIPTION)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{SITE_URL}">
  <meta name="theme-color" content="#ffd84d">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Project Mímir">
  <meta property="og:title" content="{e(TITLE)}">
  <meta property="og:description" content="{e(DESCRIPTION)}">
  <meta property="og:url" content="{SITE_URL}">
  <meta property="og:locale" content="en_US">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{e(TITLE)}">
  <meta name="twitter:description" content="{e(DESCRIPTION)}">
  <script type="application/ld+json">
{json_ld(manifest)}
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&family=JetBrains+Mono:wght@400;700&family=Public+Sans:ital,wght@0,400..800;1,400..800&display=swap">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css" id="hljs-light">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css" id="hljs-dark">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <link rel="stylesheet" href="assets/css/style.css">
  <script>
    // Theme: a saved choice wins, otherwise follow the system. Runs before paint to avoid a flash.
    (function () {{
      var KEY = "mimir-theme", mq = matchMedia("(prefers-color-scheme: dark)");
      function saved() {{ try {{ return localStorage.getItem(KEY); }} catch (e) {{ return null; }} }}
      function apply(t) {{
        document.documentElement.dataset.theme = t;
        document.getElementById("hljs-light").disabled = t === "dark";
        document.getElementById("hljs-dark").disabled = t !== "dark";
        var b = document.querySelector(".theme-toggle");
        if (b) b.setAttribute("aria-label", t === "dark" ? "Switch to light mode" : "Switch to dark mode");
      }}
      apply(saved() || (mq.matches ? "dark" : "light"));
      mq.addEventListener("change", function (ev) {{ if (!saved()) apply(ev.matches ? "dark" : "light"); }});
      document.addEventListener("DOMContentLoaded", function () {{
        document.getElementById("year").textContent = " " + new Date().getFullYear();
        // Back to top: scroll this page, don't change the route.
        document.querySelector(".to-top").addEventListener("click", function () {{
          var smooth = !matchMedia("(prefers-reduced-motion: reduce)").matches;
          window.scrollTo({{ top: 0, behavior: smooth ? "smooth" : "auto" }});
          document.getElementById("main").focus({{ preventScroll: true }});
        }});
        var b = document.querySelector(".theme-toggle");
        apply(document.documentElement.dataset.theme);
        b.addEventListener("click", function () {{
          var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
          try {{ localStorage.setItem(KEY, next); }} catch (e) {{}}
          apply(next);
        }});
      }});
    }})();
  </script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="topbar">
    <div class="container topbar-inner">
      <a class="brand" href="#/">Project Mímir</a>
      <nav class="topnav" aria-label="Main">
        <a href="#/" data-nav="home">Paths</a>
        <a href="#/about" data-nav="about">About</a>
        <a href="#/models" data-nav="models">Models</a>
        <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
        <button class="theme-toggle" type="button" aria-label="Switch to dark mode">
          <svg class="icon-moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>
          <svg class="icon-sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></g></svg>
        </button>
      </nav>
    </div>
  </header>

  <main id="main" class="container" tabindex="-1">
    <div id="home">
      <section class="hero">
        <div class="eyebrow"><span class="live-dot" aria-hidden="true"></span>Free · Open source · Project-based</div>
        <h1>{e(H1)}<span class="period">.</span></h1>
        <p class="lead">{HERO_LEAD_HTML}</p>
        <div class="actions">
          <a class="btn" href="#/paths/{first['id']}">Start with {e(first['title'])} <span aria-hidden="true">→</span></a>
          <a class="text-link" href="#/about">How it works</a>
        </div>
        <figure class="term">
          <div class="term-bar" aria-hidden="true"><i></i><i></i><i></i><span>agent.py · you'll build this</span></div>
          <pre aria-hidden="true">{terminal_html()}</pre>
          <figcaption class="visually-hidden">Example of what you will build: an agent answers "Which open issues mention billing?" by calling a search tool and a summarize tool, then reports that two issues are the same bug and one is a refund request.</figcaption>
        </figure>
        <ul class="stats" aria-label="At a glance">
          <li><strong>{len(manifest['paths'])}</strong> learning paths</li>
          <li><strong>{total_lessons}</strong> written lessons</li>
          <li><strong>{total_projects}</strong> portfolio projects</li>
          <li><strong>$0</strong> free &amp; open source</li>
        </ul>
        <div class="scroll-cue" aria-hidden="true">Scroll<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></div>
      </section>

      <section class="home-sec" aria-labelledby="paths-title">
        <div class="sec-head">
          <div class="kicker">The curriculum</div>
          <h2 id="paths-title">One path. Zero to hired.</h2>
          <p>Six required paths in order, a real project every few lessons, and three electives for when you want to go deeper.</p>
        </div>
        <ol class="path-rows">
{chr(10).join(path_rows)}
        </ol>
        <div class="deeper">
          <div class="deeper-head"><h3>Go deeper</h3><span>Optional electives, whenever you want the theory</span></div>
          <ol class="ele-rows">
{chr(10).join(elective_rows)}
          </ol>
        </div>
      </section>

      <section class="home-sec" aria-labelledby="who-title">
        <div class="sec-head">
          <div class="kicker">Who it's for</div>
          <h2 id="who-title">Built for the job you want.</h2>
          <p>Every route shares the same foundations, then leans into what your role needs.</p>
        </div>
        <div class="roles">
          <div class="seg-wrap"><div class="seg" role="tablist" aria-label="Choose a role">{''.join(tabs)}</div></div>
{chr(10).join(panels)}
        </div>
      </section>

      <section class="home-sec" aria-labelledby="faq-title">
        <div class="sec-head">
          <div class="kicker">FAQ</div>
          <h2 id="faq-title">Questions, answered.</h2>
        </div>
        <div class="faq">
{faq}
        </div>
      </section>

      <section class="closing" aria-labelledby="cta-title">
        <h2 id="cta-title">Start building today<span class="period">.</span></h2>
        <p>No sign-up and no fees. Open the first lesson and ship your first project this week.</p>
        <div class="actions">
          <a class="btn" href="#/paths/{first['id']}">Start with {e(first['title'])} <span aria-hidden="true">→</span></a>
          <a class="text-link" href="{REPO_URL}" target="_blank" rel="noopener">View on GitHub ↗</a>
        </div>
        <ul class="trust" aria-label="At a glance"><li>Free forever</li><li>Open source</li><li>Self-paced</li><li>Projects on your GitHub</li></ul>
      </section>
    </div>
  </main>

  <footer class="footer">
    <div class="container footer-inner">
      <p>©<span id="year"></span> Project Mímir · Free &amp; open source · <a href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">Contribute on GitHub</a></p>
      <button class="to-top" type="button">Back to top ↑</button>
    </div>
  </footer>

  <script src="https://cdnjs.cloudflare.com/ajax/libs/marked/12.0.2/marked.min.js" defer></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/dompurify/3.1.6/purify.min.js" defer></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js" defer></script>
  <script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" defer></script>
  <script src="assets/js/app.js" defer></script>
</body>
</html>
"""


def render_sitemap():
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE_URL}</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>
</urlset>
"""


def render_robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n"


def main():
    manifest = json.loads((ROOT / "curriculum" / "curriculum.json").read_text(encoding="utf-8"))
    outputs = {
        ROOT / "index.html": render_index(manifest),
        ROOT / "sitemap.xml": render_sitemap(),
        ROOT / "robots.txt": render_robots(),
    }
    if "--check" in sys.argv:
        stale = [p.name for p, text in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        if stale:
            print("Out of date (run python3 scripts/build.py):", ", ".join(stale))
            sys.exit(1)
        print("Generated files are up to date.")
        return
    for p, text in outputs.items():
        p.write_text(text, encoding="utf-8")
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
