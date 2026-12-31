import itertools, math, random, re
from collections import Counter
import networkx as nx
import json

def validate(cfg):
    services, tasks = cfg["services"], cfg["tasks"]
    if not services or not tasks or not all(tasks.values()):
        raise ValueError("Need at least one service, and every task needs a route.")
    used = [n for v in services.values() for n in v["needs"]]
    used += [r["needs"] for rs in tasks.values() for r in rs]
    unknown = set(used) - set(services)
    if unknown:
        raise ValueError(f"Unknown service ids: {sorted(unknown)}")
    if not nx.is_directed_acyclic_graph(graph(services)):
        raise ValueError("Service dependencies form a loop.")
    return cfg

def load(text):
    return validate(json.loads(text))

def graph(SERVICES):
    g = nx.DiGraph()
    g.add_nodes_from(SERVICES)
    for s, v in SERVICES.items():
        g.add_edges_from((n, s) for n in v["needs"])
    return g

def snapshot(cfg):
    return {s: v["on"] for s, v in cfg["services"].items()}

def effective(cfg, state):
    SERVICES = cfg["services"]
    """A service works only if it is on AND everything it needs works."""
    out = {}
    for s in nx.topological_sort(graph(SERVICES)):
        out[s] = state[s] and all(out[n] for n in SERVICES[s]["needs"])
    return out

def graph_route(cfg, task, state):
    TASKS, up = cfg["tasks"], effective(cfg, state)
    return next((i for i, r in enumerate(TASKS[task]) if up[r["needs"]]), None)

def _words(t):
    return Counter(re.findall(r"[a-z]+", t.lower()))

def text_route(cfg, task):
    """Baseline: TF-IDF text match. It ignores which services are down."""
    TASKS = cfg["tasks"]
    docs = [(t, i, _words(t + " " + r["action"])) for t, rs in TASKS.items() for i, r in enumerate(rs)]
    df = Counter(w for *_, d in docs for w in d)
    vec = lambda c: {w: n * math.log(1 + len(docs) / df[w]) for w, n in c.items() if w in df}
    def cos(a, b):
        dot = sum(v * b.get(w, 0) for w, v in a.items())
        norm = math.hypot(*a.values()) * math.hypot(*b.values())
        return dot / norm if norm else 0
    q = vec(_words(task))
    return max((d for d in docs if d[0] == task), key=lambda d: cos(q, vec(d[2])))[1]

def score(cfg, state):
    """Higher is better: preferred routes are worth more than fallbacks."""
    total = 0
    for t, routes in cfg["tasks"].items():
        i = graph_route(cfg, t, state)
        total += 0 if i is None else 1 - i / len(routes)
    return total

def restore_plan(cfg, state):
    """Greedy: repeatedly restore the service that gives the biggest gain."""
    state, plan = dict(state), []
    while not all(state.values()):
        best = max((s for s in state if not state[s]), key=lambda s: score(cfg, {**state, s: True}))
        gain = score(cfg, {**state, best: True}) - score(cfg, state)
        state[best] = True
        plan.append((cfg["services"][best]["label"], round(gain, 2)))
    return plan

def evaluate(cfg, n=500, p_down=0.4, seed=1):
    rng = random.Random(seed)
    SERVICES, TASKS = cfg["services"], cfg["tasks"]
    picks = {t: text_route(cfg, t) for t in TASKS}
    blocked = none = total = 0
    for _ in range(n):
        state = {s: rng.random() > p_down for s in SERVICES}
        up = effective(cfg, state)
        for t, routes in TASKS.items():
            total += 1
            if graph_route(cfg, t, state) is None:
                none += 1
            elif not up[routes[picks[t]]["needs"]]:
                blocked += 1
    return {"text_blocked": blocked / total, "no_route": none / total, "cases": total}
