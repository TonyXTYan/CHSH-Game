"""The current request inside a Socket.IO handler."""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Request

    class SocketRequest(Request):
        """Flask-SocketIO adds these to Flask's request, whose type does not mention them."""
        sid: str
        namespace: str

    request: SocketRequest
else:
    from flask import request
