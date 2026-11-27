"""Optional LangChain wrapper around the deterministic local analyst."""
from indexing.index import FrameIndex


def build_langchain_analyst(index: FrameIndex):
    """Return a LangChain Runnable; callers may compose it with their chosen local model."""
    try:
        from langchain_core.runnables import RunnableLambda
    except ImportError as exc:
        raise RuntimeError(
            "LangChain integration requires langchain-core; install "
            "requirements-agent.txt"
        ) from exc

    from agent.analyst import LocalAnalyst

    analyst = LocalAnalyst(index)
    return RunnableLambda(lambda inputs: analyst.answer(inputs["question"]))
