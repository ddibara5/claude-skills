"""Run: python3 plugins/dave-design-hook/test_remind.py"""
import json, os, re, subprocess, sys, tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hooks", "remind.py")
tmp = tempfile.mkdtemp()


def named(session, event="PreToolUse", **fields):
    e = {"session_id": session, "hook_event_name": event, **fields}
    r = subprocess.run([sys.executable, HOOK], input=json.dumps(e), capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp})
    assert r.returncode == 0 and not r.stderr, r
    return re.findall(r"([\w:-]+) \(", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]) if r.stdout else []


skill = lambda n: dict(tool_name="Skill", tool_input={"skill": n})
write = lambda p, t="": dict(tool_name="Write", tool_input={"file_path": p, "content": t})
publish = dict(tool_name="mcp__claude-artifacts__publish_files", tool_input={})
D, I = "dave-design", "impeccable"
for i, (want, f) in enumerate([
    ([D], skill("impeccable:impeccable")), ([D], skill("croqui:design")), ([D], skill("anthropic-skills:dave-pages")), ([D], skill("dataviz")),
    ([D, I], write("a/index.html")), ([D, I], write("App.tsx")), ([D, I], write("Home.swift", "import SwiftUI")),
    ([D, I, "dataviz"], write("Usage.swift", "import SwiftUI\nimport Charts")), ([D, I, "dataviz"], write("u.tsx", "from 'recharts'")),
    ([D, "dave-pages", "croqui:design"], publish),
    ([], skill("ponytail:ponytail")), ([], skill("mattpocock-skills:codebase-design")), ([], write("server.ts")),
    ([], write("Sync.swift", "import Foundation")), ([], write("notes.md", "recharts")),
]):
    assert named(f"s{i}", **f) == want, (f, named(f"t{i}", **f))
assert named("typed", "UserPromptExpansion", command_name="impeccable:impeccable") == [D]
# Each skill once per conversation, and never one that is already loaded.
assert named("a", **skill("impeccable:impeccable")) == [D] and named("a", **write("x.css")) == []
assert named("a", **skill("anthropic-skills:dave-pages")) == [] and named("a", **publish) == ["croqui:design"] and named("a", **publish) == []
assert named("b", **skill("anthropic-skills:dave-design")) == [] and named("b", **write("x.css")) == [I]
# A subagent has its own context, and a compaction drops the skills' text.
assert named("a", agent_id="1", **write("x.css")) == [D, I]
assert named("a", "SessionStart", source="compact") == [] and named("a", **write("x.css")) == [D, I]
r = subprocess.run([sys.executable, HOOK], input="not json", capture_output=True, text=True)
assert (r.returncode, r.stdout, r.stderr) == (0, "", "")
print("PASS")
