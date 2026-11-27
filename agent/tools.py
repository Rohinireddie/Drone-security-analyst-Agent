"""Local query functions exposed to agent integrations."""
from indexing.index import FrameIndex


def search_frames(index: FrameIndex, object_name: str = "", location: str = "",
                  since: str = "", until: str = "", text: str = "") -> list[dict]:
    return index.search(
        object_name=object_name or None,
        location=location or None,
        since=since or None,
        until=until or None,
        text=text or None,
    )


def list_alerts(index: FrameIndex, severity: str = "") -> list[dict]:
    alerts = index.database.get_alerts()
    if severity:
        severity = severity.lower()
        if severity not in {"low", "medium", "high", "critical"}:
            raise ValueError("severity must be low, medium, high, or critical")
        alerts = [alert for alert in alerts if alert["severity"].lower() == severity]
    return alerts


def build_langchain_tools(index: FrameIndex):
    """Create LangChain tools lazily so the core app works without LangChain installed."""
    try:
        from langchain_core.tools import tool
    except ImportError as exc:
        raise RuntimeError(
            "LangChain tools require langchain-core; install with "
            "pip install -r requirements-agent.txt"
        ) from exc

    @tool
    def search_security_frames(object_name: str = "", location: str = "",
                               since: str = "", until: str = "", text: str = "") -> list[dict]:
        """Search simulated drone frames by object, location, and ISO timestamp bounds."""
        return search_frames(index, object_name, location, since, until, text)

    @tool
    def get_security_alerts(severity: str = "") -> list[dict]:
        """List explainable simulated security alerts, optionally filtered by severity."""
        return list_alerts(index, severity)

    return [search_security_frames, get_security_alerts]
