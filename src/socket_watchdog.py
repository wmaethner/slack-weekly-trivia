import json
import logging
import os
import threading
import time

from slack_sdk.socket_mode.builtin import SocketModeClient

logger = logging.getLogger(__name__)


class SocketWatchdog:
    """Tracks Slack Socket Mode health and exits the process if it stays broken.

    A session counts as stable once it has been alive for `stable_secs`. If no
    stable session is seen for `max_unhealthy_secs`, the process exits non-zero
    so Fly's restart policy brings it back.
    """

    def __init__(
        self,
        client: SocketModeClient,
        stable_secs: float = 30,
        max_unhealthy_secs: float = 180,
        poll_secs: float = 5,
    ) -> None:
        self._client = client
        self._stable_secs = stable_secs
        self._max_unhealthy_secs = max_unhealthy_secs
        self._poll_secs = poll_secs
        now = time.monotonic()
        self._session_id: str | None = None
        self._session_since = now
        self._last_ok = now  # startup grace
        self._healthy = True

    def is_healthy(self) -> bool:
        return self._healthy

    def start(self) -> None:
        self._client.on_message_listeners.append(self._log_control_message)
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        while True:
            time.sleep(self._poll_secs)
            self._check()
            if not self._healthy:
                logger.error(
                    "Socket Mode unhealthy for >%ss, exiting for restart",
                    self._max_unhealthy_secs,
                )
                logging.shutdown()
                os._exit(1)

    def _check(self) -> None:
        now = time.monotonic()
        session_id = self._client.session_id()
        if session_id != self._session_id:
            self._session_id = session_id
            self._session_since = now
        if (
            self._client.is_connected()
            and now - self._session_since >= self._stable_secs
        ):
            self._last_ok = now
        self._healthy = now - self._last_ok < self._max_unhealthy_secs

    @staticmethod
    def _log_control_message(raw: str) -> None:
        """Log Slack's hello/disconnect messages to show why connections drop."""
        try:
            msg = json.loads(raw)
        except ValueError:
            return
        if msg.get("type") in ("hello", "disconnect"):
            logger.info("Slack socket control message: %s", raw)
