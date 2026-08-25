import os
import time
from threading import Lock
from logger import sys_logger

# In-memory thread lock for concurrent threaded environments
_com_lock = Lock()

# File-based lock for cross-process synchronization
LOCK_FILE = "com_word.lock"

class COMLockManager:
    """
    Manages synchronization for Microsoft Word COM interface access.
    Implements a file-based lock mutex to coordinate COM interface calls.
    Ensures multiple threads or processes do not crash winword.exe.
    """
    
    @staticmethod
    def acquire(timeout: int = 60) -> bool:
        """
        Attempts to acquire the COM lock.
        Waits up to 'timeout' seconds.
        """
        start_time = time.time()
        _com_lock.acquire()
        
        while True:
            try:
                # Attempt to exclusively create the lock file
                fd = os.open(LOCK_FILE, os.O_CREAT | os.O_EXCL | os.O_RDWR)
                os.close(fd)
                sys_logger.debug("COM Lock acquired successfully.")
                return True
            except FileExistsError:
                if (time.time() - start_time) > timeout:
                    sys_logger.error("Timeout waiting for COM lock.")
                    _com_lock.release()
                    return False
                sys_logger.debug("COM currently locked, waiting 1s...")
                time.sleep(1)

    @staticmethod
    def release() -> None:
        """
        Releases the COM lock, allowing other threads/processes to use Word.
        """
        try:
            if os.path.exists(LOCK_FILE):
                os.remove(LOCK_FILE)
            sys_logger.debug("COM Lock released successfully.")
        except OSError as e:
            sys_logger.error(f"Error releasing COM lock: {e}")
        finally:
            if _com_lock.locked():
                _com_lock.release()