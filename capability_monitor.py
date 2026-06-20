"""
RETIRED (Tier 1.5, second pass): superseded by mentor_analyzer.py.

CapabilityMonitor did a narrow, cheap scan of the last few memory
strings, looking for one specific hardcoded pattern (3+ failures
mentioning "read_file.py"). mentor_analyzer.MentorAnalyzer replaced it
as the organism's single mentor brain: it reasons over every tracked
skill's full attempt history (not a short window of recent strings),
produces a structured {"problem", "cause", "confidence",
"recommendation"} report for whichever skill needs attention most, and
(via MentorAnalyzer.to_message()) renders that into the natural-
language message injected into StudentLM's prompt -- something
CapabilityMonitor's single hardcoded string never did.

agent.py no longer imports this. Left in place for reference / in case
anything external still imports CapabilityMonitor directly.
"""


class CapabilityMonitor:

    def analyze(
        self,
        memories
    ):
        failures = [
            m
            for m in memories
            if "Failed:" in m
        ]
        if len(failures) < 3:
            return None
        latest = failures[-1]
        if "read_file.py" in latest:
            return (
                "Need capability: File Reading"
            )
        return None
