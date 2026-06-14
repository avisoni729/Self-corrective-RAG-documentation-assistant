from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app.config import get_settings


@dataclass
class SessionData:
    messages: list[BaseMessage] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, SessionData] = {}

    def get_messages(self, session_id: str) -> list[BaseMessage]:
        session = self._sessions.get(session_id)
        if not session:
            return []
        return list(session.messages)

    def append_turn(self, session_id: str, question: str, answer: str) -> None:
        settings = get_settings()
        session = self._sessions.setdefault(session_id, SessionData())
        session.messages.extend(
            [
                HumanMessage(content=question),
                AIMessage(content=answer),
            ]
        )
        max_messages = settings.session_max_messages * 2
        if len(session.messages) > max_messages:
            session.messages = session.messages[-max_messages:]


session_store = SessionStore()
