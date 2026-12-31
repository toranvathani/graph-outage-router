# Graph-grounded outage router
Question: during partial outages, can a dependency graph avoid recommending blocked routes?

## Run
    pip install -r requirements.txt
    streamlit run app.py
    pytest


## Files
- config.json: services, dependencies, tasks and routes (edit or upload in the app)
- engine.py: dependency propagation, routing, TF-IDF baseline, greedy planner, simulation
- app.py: Streamlit interface
- test_engine.py: three checks

## Explain it in four steps
1. A service works only if it is on and everything it depends on works (topological order).
2. For a task, take the first route whose service works.
3. The baseline matches text only, so it cannot see outages.
4. The planner restores whichever service adds the most score next.

## Limits
Small hand-built model; assumed dependencies; weak baseline; the graph's zero blocked
routes is true by construction. The AI only matches a question to a task.

## Next steps
Measure AI matching accuracy, compare with a status-aware RAG baseline, and test
on scenarios labelled by someone else.

## AI
Gemini (ai.py) matches a question to a task and words the answer. The graph picks the route.
Paste your API key in the sidebar. Questions go to Google, so do not enter private data.
