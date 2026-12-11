"""
video/storyboard.py - the demo video, scene by scene.

Each scene has narration split into caption lines. Every line is synthesized
separately, so captions are exactly in sync with the voice. `say` is the
spoken form (pronunciation fixes); `text` is what appears on screen.

Scene kinds:
  slide  - an animated title slide in video/slides/*.html
  site   - the live website (http://127.0.0.1:8765), driven by `actions`
           (seconds from scene start, JavaScript run in the page via window.__v)
"""

TEAM = "Chaos Cartel"

SCENES = [
    {
        "id": "intro", "kind": "slide", "page": "intro.html",
        "lines": [
            {"text": "We are team Chaos Cartel, and this is GrammaForge."},
            {"text": "Grammar-guided synthetic training data for proprietary languages."},
            {"text": "Our answer to Unisys problem statement 4 at CodeRed'26.",
             "say": "Our answer to Unisys problem statement four, at Code Red twenty six."},
        ],
    },
    {
        "id": "problem", "kind": "slide", "page": "problem.html",
        "lines": [
            {"text": "Banks and enterprises run critical systems on proprietary languages,",
             "say": "Banks and enterprises run critical systems on proprietary languages,"},
            {"text": "like COBOL dialects and in-house DSLs.",
             "say": "like COBOL dialects and in-house D S Ls."},
            {"text": "There is almost no public code to train a model on,"},
            {"text": "and production code is locked away by confidentiality rules."},
            {"text": "Rule-based generators write hollow code. General LLMs hallucinate the syntax.",
             "say": "Rule based generators write hollow code. General L L Ms hallucinate the syntax."},
        ],
    },
    {
        "id": "solution", "kind": "slide", "page": "solution.html",
        "lines": [
            {"text": "GrammaForge needs only three things:"},
            {"text": "the formal grammar, a semantic spec, and 5 to 20 seed programs.",
             "say": "the formal grammar, a semantic spec, and five to twenty seed programs."},
            {"text": "From these it generates instruction and response pairs,"},
            {"text": "and every one is checked by the reference parser and the semantic rules before it ships."},
        ],
    },
    {
        "id": "hero", "kind": "site", "url": "/",
        "actions": [
            [0.2, "__v.top()"], [0.9, "__v.cursorIn()"],
            ["L2+0.1", "__v.hoverHottest(4000)"],
            ["L3+0.4", "__v.clickAt('#graph-tabs button:nth-child(2)')"],
            ["L3+2.4", "__v.clickAt('#graph-tabs button:nth-child(3)')"],
            ["L4+0.3", "__v.clickAt('#graph-tabs button:nth-child(4)')"],
        ],
        "lines": [
            {"text": "This is our live dashboard. That is not decoration:"},
            {"text": "it is the real COBOL grammar, rendered in 3D.",
             "say": "it is the real COBOL grammar, rendered in three D."},
            {"text": "Every node is a grammar rule. Its glow shows how many accepted examples cover it."},
            {"text": "The same engine runs SQL, a workflow language and a query language,",
             "say": "The same engine runs S Q L, a workflow language and a query language,"},
            {"text": "with zero code changes between them."},
        ],
    },
    {
        "id": "pipeline", "kind": "site",
        "actions": [
            [0.2, "__v.scrollTo('.stats', 1600, -140)"],
            ["L1+0.2", "__v.scrollTo('#pipeline', 1800, 40)"],
            ["L2+0.4", "__v.scrollBy(150, 2400)"],
        ],
        "lines": [
            {"text": "Across four languages we generated 1,994 verified training pairs.",
             "say": "Across four languages we generated nineteen ninety four verified training pairs."},
            {"text": "The pipeline learns a probabilistic grammar, naming style and layout from the seeds,"},
            {"text": "samples new programs, verifies every one,"},
            {"text": "and keeps sampling until each grammar construct has enough examples."},
        ],
    },
    {
        "id": "samples", "kind": "site",
        "actions": [
            [0.2, "__v.scrollTo('#samples', 1700, 60)"],
            ["L3+0.4", "__v.pointAt('#pair .pair-foot .check:nth-child(5)')"],
            ["L4+0.1", "__v.clickAt('#task-pills button:nth-child(3)')"],
            ["L4+2.2", "__v.clickAt('#task-pills button:nth-child(5)')"],
            ["L5+0.2", "__v.clickAt('#task-pills button:nth-child(4)')"],
        ],
        "lines": [
            {"text": "Here is the actual exported data."},
            {"text": "Instructions are rendered from each program's parse tree,"},
            {"text": "so they can never mention anything the code does not contain."},
            {"text": "We measured it: 100% of the names in our instructions exist in the response.",
             "say": "We measured it: one hundred percent of the names in our instructions exist in the response."},
            {"text": "Each program also becomes an explanation task, a completion task,"},
            {"text": "and a bug-fix task whose bug is confirmed by the real validator."},
        ],
    },
    {
        "id": "coverage", "kind": "site",
        "actions": [
            [0.2, "__v.scrollTo('#coverage', 1700, 20)"],
            ["L1+0.0", "__v.spinCity(8000)"],
            ["L3+0.2", "__v.clickAt('#cov-tabs button:nth-child(4)')"],
        ],
        "lines": [
            {"text": "Coverage is measured on the data we actually ship."},
            {"text": "Each tower is one grammar construct. Its height is the number of accepted examples."},
            {"text": "Every rule, every branch and every optional element is covered,"},
            {"text": "and anything the semantic spec makes impossible is reported, not hidden."},
        ],
    },
    {
        "id": "brief", "kind": "site",
        "actions": [
            [0.2, "__v.scrollTo('#brief', 1600, 40)"],
            ["L1+0.0", "__v.scrollBy(520, 3000)"],
            ["L2+0.0", "__v.scrollBy(560, 3000)"],
        ],
        "lines": [
            {"text": "Every requirement in the brief maps to evidence from real runs:"},
            {"text": "the inputs, faithful instructions, complete coverage,"},
            {"text": "parser verification, and realistic, diverse code."},
        ],
    },
    {
        "id": "live", "kind": "site",
        "actions": [
            [0.2, "__v.scrollTo('#run', 1600, 30)"],
            ["L1+0.0", "__v.selectLang('sql_dsl')"],
            ["L1+0.6", "__v.clickAt('#run-btn')"],
            ["L2+1.6", "__v.scrollTo('#results', 1400, -120)"],
        ],
        "lines": [
            {"text": "Judges can try it live, right in the browser."},
            {"text": "Pick a language, press run,"},
            {"text": "and the offline engine generates and verifies a full dataset in seconds,"},
            {"text": "entirely on this machine."},
        ],
    },
    {
        "id": "ollama", "kind": "site", "realtime_until": "#results:not([hidden])", "max_record": 150,
        "label": "Sped up",
        "actions": [
            [0.2, "__v.scrollTo('#run', 900, 30)"],
            [1.6, "__v.selectLang('cobol_dsl')"],
            [2.4, "__v.clickAt('label:has(#f-ollama)')"],
            [3.6, "__v.clickAt('#run-btn')"],
            [6.0, "__v.scrollTo('#console', 1000, -96)"],
        ],
        "after": "__v.scrollTo('#results', 1200, -120)",
        "lines": [
            {"text": "Now with a local Ollama model, on COBOL.",
             "say": "Now with a local Ollama model, on COBOL."},
            {"text": "The LLM rewrites programs for realism, and every rewrite is verified the moment it returns.",
             "say": "The L L M rewrites programs for realism, and every rewrite is verified the moment it returns."},
            {"text": "If it breaks the grammar or copies a seed, the verified original is kept instead."},
            {"text": "Nothing ever leaves the machine. This clip is sped up."},
        ],
    },
    {
        "id": "export", "kind": "site",
        "actions": [
            [0.3, "__v.scrollTo('.export-box', 1200, -220)"],
            ["L1+0.1", "__v.pointAt('.export-box .btn')"],
            ["L2+0.0", "__v.scrollTo('#export', 1800, 40)"],
            ["L2+2.0", "__v.pointAt('#export-grid .xtile:nth-child(1) .btn')"],
        ],
        "lines": [
            {"text": "One click exports everything:"},
            {"text": "OpenAI chat and Alpaca formats, a leak-free train and validation split,"},
            {"text": "every rejected candidate with its error, and a dataset card, ready for fine-tuning."},
        ],
    },
    {
        "id": "results", "kind": "slide", "page": "results.html",
        "lines": [
            {"text": "In short: 1,994 verified pairs, 100% instruction precision,",
             "say": "In short: nineteen ninety four verified pairs, one hundred percent instruction precision,"},
            {"text": "up to 100% construct coverage, 4 languages,",
             "say": "up to one hundred percent construct coverage, four languages,"},
            {"text": "and zero lines of proprietary code."},
        ],
    },
    {
        "id": "outro", "kind": "slide", "page": "outro.html",
        "lines": [
            {"text": "GrammaForge. Verified training data for languages the internet never saw."},
            {"text": "Thank you, from team Chaos Cartel."},
        ],
    },
]
