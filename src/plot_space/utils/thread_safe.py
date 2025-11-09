"""
implements thread safe decorator's and gloabl thread lock
"""
from threading import Lock


_global_lock = Lock()


def get_global_lock()->Lock:
    """
    returns the global lock for whole application
    """
    return _global_lock

def thread_safe_function(lock:Lock):
    """
    decorator for makeing function thread safe

    args:
        lock : this lock object from threading.Lock
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            with lock:
                return func(*args, **kwargs)
        return wrapper
    return decorator