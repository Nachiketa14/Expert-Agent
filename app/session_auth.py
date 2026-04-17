"""
Session manager for handling multiple user sessions with Cognito authentication.
Each user session is tracked with a unique session token.
"""

import secrets
import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Dict, Optional, Any


@dataclass
class UserSession:
    """Represents a single user's session."""
    session_token: str
    user_sub: str
    username: str
    email: str
    name: str
    created_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary for API responses."""
        return {
            "session_token": self.session_token,
            "user_sub": self.user_sub,
            "username": self.username,
            "email": self.email,
            "name": self.name,
            "created_at": self.created_at,
            "last_activity": self.last_activity,
        }
    
    def update_activity(self):
        """Update last activity timestamp."""
        self.last_activity = time.time()


class SessionManager:
    """Manages multiple user sessions with thread-safe operations."""
    
    SESSION_TIMEOUT = 24 * 60 * 60  # 24 hours in seconds
    
    def __init__(self):
        self._sessions: Dict[str, UserSession] = {}
        self._user_sessions: Dict[str, set] = {}  # username -> set of session tokens
        self._lock = Lock()
    
    def create_session(
        self,
        user_sub: str,
        username: str,
        email: str,
        name: str
    ) -> UserSession:
        """Create a new user session and return the session token."""
        session_token = secrets.token_urlsafe(32)
        
        with self._lock:
            session = UserSession(
                session_token=session_token,
                user_sub=user_sub,
                username=username,
                email=email,
                name=name,
            )
            self._sessions[session_token] = session
            
            # Track sessions per user
            if username not in self._user_sessions:
                self._user_sessions[username] = set()
            self._user_sessions[username].add(session_token)
            
            print(f"[Session] Created session for user: {username}, token: {session_token[:8]}...")
            return session
    
    def get_session(self, session_token: str) -> Optional[UserSession]:
        """Get a user session by token and update activity."""
        session = self._sessions.get(session_token)
        if session:
            # Check if session has expired
            if time.time() - session.last_activity > self.SESSION_TIMEOUT:
                self.remove_session(session_token)
                return None
            session.update_activity()
        return session
    
    def validate_session(self, session_token: str) -> Optional[UserSession]:
        """Validate a session token and return session if valid."""
        if not session_token:
            return None
        return self.get_session(session_token)
    
    def remove_session(self, session_token: str) -> bool:
        """Remove a specific session."""
        with self._lock:
            session = self._sessions.pop(session_token, None)
            if session:
                # Remove from user's session set
                if session.username in self._user_sessions:
                    self._user_sessions[session.username].discard(session_token)
                    if not self._user_sessions[session.username]:
                        del self._user_sessions[session.username]
                print(f"[Session] Removed session for user: {session.username}")
                return True
            return False
    
    def remove_all_user_sessions(self, username: str) -> int:
        """Remove all sessions for a specific user (e.g., on password change)."""
        removed = 0
        with self._lock:
            tokens = list(self._user_sessions.get(username, set()))
            for token in tokens:
                if self._sessions.pop(token, None):
                    removed += 1
            if username in self._user_sessions:
                del self._user_sessions[username]
        print(f"[Session] Removed {removed} sessions for user: {username}")
        return removed
    
    def get_user_session_count(self, username: str) -> int:
        """Get the number of active sessions for a user."""
        return len(self._user_sessions.get(username, set()))
    
    def get_active_sessions_count(self) -> int:
        """Get total count of active sessions."""
        return len(self._sessions)
    
    def get_sessions_info(self) -> list:
        """Get info about all active sessions (for admin view)."""
        sessions_info = []
        for token, session in self._sessions.items():
            sessions_info.append({
                "username": session.username,
                "email": session.email,
                "name": session.name,
                "created_at": session.created_at,
                "last_activity": session.last_activity,
                "token_prefix": token[:8] + "...",
            })
        return sessions_info
    
    def cleanup_expired_sessions(self) -> int:
        """Remove all expired sessions. Call periodically."""
        removed = 0
        current_time = time.time()
        with self._lock:
            expired_tokens = [
                token for token, session in self._sessions.items()
                if current_time - session.last_activity > self.SESSION_TIMEOUT
            ]
            for token in expired_tokens:
                session = self._sessions.pop(token, None)
                if session:
                    if session.username in self._user_sessions:
                        self._user_sessions[session.username].discard(token)
                        if not self._user_sessions[session.username]:
                            del self._user_sessions[session.username]
                    removed += 1
        if removed:
            print(f"[Session] Cleaned up {removed} expired sessions")
        return removed


# Singleton instance
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get the singleton session manager instance."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
