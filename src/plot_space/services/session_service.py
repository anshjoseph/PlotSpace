"""
implements session manager which allow mutiple chat sessions

"""

from uuid import UUID, uuid4
from plot_space.services.agent_service import AgentService
from plot_space.utils import thread_safe_function
from threading import Lock
from typing import Dict



_lock = Lock()


class Session:
    def __init__(self):
        self._sessions:Dict[UUID, AgentService] = dict()
    @thread_safe_function(_lock)
    def add_session(self, content:str)->UUID:
        """
        create a new session in memory and retrun its id
        args:
            content : str
        return:
            session_id : UUID
        """
        session_id = uuid4()
        self._sessions[session_id] = AgentService(session_id, content)
        return session_id
    @thread_safe_function(_lock)
    def get_session(self, session_id:UUID) -> AgentService:
        """
        gets the session from memory
        args:
            session_id : UUID
        return:
            AgentService
        """
        return self._sessions[session_id]
    
    @thread_safe_function(_lock)    
    def del_session(self, session_id:UUID):
        """
        delete the session when use is done
        args:
            session_id : UUID
        """
        self._sessions.pop(session_id).cleanup()
    
    @thread_safe_function(_lock)
    def is_present(self, session_id:UUID) -> bool:
        """
        check session is in memory or not
        args:
            session_id : UUID
        """
        return self._sessions.get(session_id)!= None




_session = Session()

def get_session():
    return _session