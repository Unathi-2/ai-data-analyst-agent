"""Save and restore chats as a JSON file."""
import io, json
import pandas as pd


def dump(turns):
    return json.dumps([{"question": t["question"], "answer": t["answer"], "output": t["output"],
                        "plan": t["plan"], "data": t["data"].head(2000).to_json(orient="split", date_format="iso")}
                       for t in turns])


def load(text):
    turns = []
    for t in json.loads(text)[:100]:
        plan = dict(t["plan"])
        plan["sql"] = str(plan.get("sql", ""))
        data = pd.read_json(io.StringIO(t["data"]), orient="split", convert_dates=False)
        turns.append({"question": str(t["question"]), "answer": str(t["answer"]),
                      "output": str(t.get("output", "")), "plan": plan, "data": data})
    return turns
