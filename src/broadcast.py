"""Rate limiting for broadcasts that many events can trigger.

Joining, leaving and answering all want to tell every dashboard (or every
player) that something changed. Sending once per event makes the traffic grow
with the square of the number of players, so those sends go through a
Coalescer instead.
"""
import logging
import threading
from time import monotonic
from typing import Callable

from src.config import app, socketio

logger = logging.getLogger(__name__)


class Coalescer:
    """Merge bursts of requests into at most one call of ``func`` per interval.

    An isolated request runs straight away in a background task. Requests that
    arrive during the interval share one later call, so the final state is
    always sent. If ``func`` is slow, the gap grows to ``load_factor`` times
    its duration, which stops broadcasts from starving player traffic.
    """

    def __init__(self, func: Callable[[], None], min_interval: float, load_factor: float = 4.0):
        self._func = func
        self._min_interval = min_interval
        self._load_factor = load_factor
        self._lock = threading.Lock()
        self._pending = False
        self._worker_active = False
        self._next_allowed = 0.0
        self.immediate = False  # Tests set this to call func inline on every request

    def request(self) -> None:
        if self.immediate:
            self._func()
            return
        with self._lock:
            self._pending = True
            if self._worker_active:
                return
            self._worker_active = True
        socketio.start_background_task(self._run)

    def _run(self) -> None:
        while True:
            socketio.sleep(max(0.0, self._next_allowed - monotonic()))  # pyright: ignore[reportArgumentType]  # The stub wrongly wants an int
            with self._lock:
                self._pending = False
            started = monotonic()
            try:
                with app.app_context():
                    self._func()
            except Exception as e:
                logger.error(f"Error in coalesced broadcast: {str(e)}", exc_info=True)
            finished = monotonic()
            gap = max(self._min_interval, self._load_factor * (finished - started))
            self._next_allowed = finished + gap
            with self._lock:
                if not self._pending:
                    self._worker_active = False
                    return
