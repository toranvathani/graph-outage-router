import streamlit as st
import json
import os
import ai
import engine

st.set_page_config(page_title="Outage Router", layout="wide")
st.title("Graph-grounded outage router")
st.caption("Prototype for university IT outages. Rules pick the route; Gemini reads questions and words answers.")

upload = st.sidebar.file_uploader("Load your own configuration", type="json")
if not upload:
    st.info("Upload a JSON configuration in the sidebar to begin.")
    st.stop()
source = upload.getvalue().decode("utf-8")
key = st.sidebar.text_input("Gemini API key", os.getenv("GEMINI_API_KEY", ""), type="password")
with st.sidebar.expander("Edit configuration"):
    source = st.text_area("JSON", source, height=300)
try:
    cfg = engine.load(source)
except (ValueError, KeyError, TypeError, AttributeError) as err:
    st.error(f"Configuration problem: {err}")
    st.stop()
SERVICES, TASKS = cfg["services"], cfg["tasks"]
st.sidebar.download_button("Download configuration", source, "config.json")
st.sidebar.header("Services")
tag = str(hash(source))
state = {s: st.sidebar.toggle(v["label"], value=v["on"], key=tag + s) for s, v in SERVICES.items()}
up = engine.effective(cfg, state)

answer, deps, plan, test = st.tabs(["Find a route", "Dependency graph", "Restoration plan", "Evaluation"])
with answer:
    question = st.text_input("Ask in your own words (optional)")
    asked = st.button("Ask Gemini")
    if asked and (not key or not question):
        st.warning("Enter an API key in the sidebar and a question.")
    elif asked:
        try:
            found = ai.match_task(key, question, TASKS)
            if found:
                st.session_state["task"] = found
                n = engine.graph_route(cfg, found, state)
                pick = None if n is None else TASKS[found][n]
                reply = ai.explain(key, question, found, pick and pick["action"],
                                   pick and SERVICES[pick["needs"]]["label"])
                st.success(f"Matched task: {found}")
                st.write(f"Gemini: {reply}")
            else:
                st.warning("No matching task. Choose one below.")
        except Exception as err:
            st.error(f"Gemini request failed: {err}")
    if st.session_state.get("task") not in TASKS:
        st.session_state.pop("task", None)
    task = st.selectbox("Task", list(TASKS), key="task")
    routes, i = TASKS[task], engine.graph_route(cfg, task, state)
    a, b = st.columns(2)
    a.subheader("Graph reasoning")
    if i is None:
        a.error("No modelled route works. Escalate to a person.")
    else:
        a.success(routes[i]["action"])
    b.subheader("Text search baseline")
    pick = routes[engine.text_route(cfg, task)]
    s, text = pick["needs"], pick["action"]
    (b.success if up[s] else b.error)(text + ("" if up[s] else " (This route is blocked.)"))
    st.table([{"Route": r["action"], "Needs": SERVICES[r["needs"]]["label"], "Works": "Yes" if up[r["needs"]] else "No"} for r in routes])
with deps:
    q = json.dumps  # quotes names safely for Graphviz
    dot = ["digraph{rankdir=LR; node[shape=box,style=rounded]"]
    for s, v in SERVICES.items():
        dot.append(f'{q(s)}[label={q(v["label"])}, color={"darkgreen" if up[s] else "red"}]')
        dot += [f"{q(n)}->{q(s)}" for n in v["needs"]]
    for t, rs in TASKS.items():
        node = q("task: " + t)
        dot.append(f"{node}[label={q(t)}, shape=ellipse]")
        dot += [f'{q(r["needs"])}->{node}[style={"solid" if up[r["needs"]] else "dashed"}]' for r in rs]
    st.graphviz_chart("\n".join(dot + ["}"]))
with plan:
    steps = engine.restore_plan(cfg, state)
    st.write("Greedy order by gain in task score. A heuristic, not proven optimal.")
    st.table([{"Step": n + 1, "Restore": name, "Gain": g} for n, (name, g) in enumerate(steps)])
with test:
    p = st.slider("Chance each service is down", 0.0, 0.9, 0.4)
    r = engine.evaluate(cfg, p_down=p)
    x, y = st.columns(2)
    x.metric("Text baseline picks a blocked route", f"{r['text_blocked']:.0%}")
    y.metric("No route exists", f"{r['no_route']:.0%}")
    st.info("The graph never picks a blocked route because its rules forbid it. "
            "This shows the baseline's weakness, not that the graph's model is correct.")
