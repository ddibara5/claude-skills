#!/usr/bin/env python3
"""When design work starts, tells Claude which of Dave's design skills to load. Each skill is named once per conversation.
It only adds a note: it never blocks a step, and any error ends quietly."""
import hashlib, json, os, re, sys, tempfile

DESIGN_SKILL = re.compile(r"^(impeccable|croqui|mobbin|design|frontend-design)(:|$)|(^|:)(dave-pages|dataviz|frontend-design|apple-design|emil-design-eng)$")
UI_FILE = re.compile(r"\.(html?|css|scss|tsx|jsx|vue|svelte)$", re.I)
SWIFT_UI = re.compile(r"import SwiftUI|:\s*View\b|some View")
CHART = re.compile(r"import Charts\b|\b(recharts|plotly|echarts|chart\.js|d3-\w+|d3\.\w+|sparkline|polyline)\b|<Chart\b", re.I)
WHY = {
    "dave-design": "Dave's taste, on top of every other design skill, with a check before he sees the work",
    "impeccable": "the lead skill for building or polishing the interface",
    "dataviz": "charts and meters",
    "dave-pages": "the process and limits for his Claude pages",
    "croqui:design": "the last look at type, spacing and signs that it looks AI-made",
}


def due(e):
    """The skills this step calls for, the most important first."""
    tool, args = e.get("tool_name", ""), e.get("tool_input") or {}
    name = args.get("skill") if tool == "Skill" else e.get("command_name")
    if name:
        return ["dave-design"] if DESIGN_SKILL.search(name) else []
    if tool.startswith("mcp__claude-artifacts__"):
        return ["dave-design", "dave-pages", "croqui:design"]
    path = args.get("file_path") or ""
    text = " ".join(str(args.get(k) or "") for k in ("content", "old_string", "new_string"))
    if not (UI_FILE.search(path) or (path.endswith(".swift") and SWIFT_UI.search(text))):
        return []
    return ["dave-design", "impeccable"] + (["dataviz"] if CHART.search(text) else [])


def main():
    e = json.load(sys.stdin)
    event = e["hook_event_name"]
    who = hashlib.sha256(f"{e['session_id']}/{e.get('agent_id', '')}".encode()).hexdigest()[:24]
    seen = os.path.join(tempfile.gettempdir(), f"dave-design-{who}")
    if event == "SessionStart":  # the skills' text is gone after a clear or a compaction
        if os.path.exists(seen):
            os.remove(seen)
        return
    done = set(open(seen).read().split()) if os.path.exists(seen) else set()
    loading = str((e.get("tool_input") or {}).get("skill") or e.get("command_name") or "")
    done |= {s for s in WHY if loading == s or loading.endswith(":" + s.split(":")[0]) or loading.startswith(s.split(":")[0] + ":")}
    new = [s for s in due(e) if s not in done]
    if new or done:
        with open(seen, "w") as f:
            f.write(" ".join(sorted(done | set(new))))
    if new:
        note = ("Design work. Load these with the Skill tool now, unless you already have in this conversation: "
                + "; ".join(f"{s} ({WHY[s]})" for s in new)
                + ". Where they disagree, dave-design wins. Skip them if the change has no visible effect or isn't for Dave,"
                " and skip any that isn't in your skill list.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": note}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
