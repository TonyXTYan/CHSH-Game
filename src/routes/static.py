import gzip
import os
import uuid
from typing import Dict
import segno
from flask import send_from_directory, abort, jsonify, request
from src.config import app
from src.looks import GAME_LOOKS
from pathlib import Path

# Unique ID for server instance
server_instance_id = str(uuid.uuid4())

COMPRESSIBLE_TYPES = ('text/', 'application/javascript', 'application/json', 'image/svg+xml')
_gzip_cache: Dict[str, bytes] = {}  # {etag: compressed file}. An etag covers a file's name, size and time.

@app.after_request
def compress_static_files(response):
    """Compress files served by serve() and by Flask's own /static route, if the browser accepts that."""
    if request.endpoint not in ('serve', 'static') or not (response.mimetype or '').startswith(COMPRESSIBLE_TYPES):
        return response
    response.vary.add('Accept-Encoding')
    etag, _ = response.get_etag()
    if (request.method != 'GET' or response.status_code != 200 or not etag
            or not request.accept_encodings['gzip']):
        return response

    response.direct_passthrough = False
    if etag not in _gzip_cache:
        _gzip_cache[etag] = gzip.compress(response.get_data())
    response.set_data(_gzip_cache[etag])
    response.headers['Content-Encoding'] = 'gzip'
    response.set_etag(etag, weak=True)  # Weak: the same content, but not the same bytes
    return response

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    assert static_folder_path is not None  # config.py sets it
    
    # Handle root path explicitly
    if path == "":
        return send_from_directory(static_folder_path, 'index.html')
        
    # Handle specific routes
    if path in ("dashboard", "dashboard/view"):  # dashboard.js joins as view-only on the second one
        return send_from_directory(static_folder_path, 'dashboard.html')
    if path == "about":
        return send_from_directory(static_folder_path, 'about.html')
    if path == "index":
        return send_from_directory(static_folder_path, 'index.html')
    
    # Normalize the path to prevent path traversal attacks
    normalized_path = os.path.normpath(path)
    
    # Ensure the normalized path does not contain any ".." segments
    if ".." in normalized_path.split(os.sep):
        abort(403)  # Forbidden - attempt to traverse directories
    
    # Sanitize each path component to avoid directory traversal while still
    # allowing subdirectories (secure_filename strips path separators)
    from werkzeug.utils import secure_filename
    safe_parts = [secure_filename(part) for part in normalized_path.split(os.sep)
                  if part not in ("", ".")]
    safe_path = os.path.join(*safe_parts)
    
    # Resolve the full requested path
    requested_path = os.path.realpath(os.path.join(static_folder_path, safe_path))
    static_folder_realpath = os.path.realpath(static_folder_path)
    if not requested_path.startswith(static_folder_realpath + os.sep) and path != "":  # pragma: no cover (defense-in-depth)
        abort(403)  # Forbidden - attempt to access outside of static folder
    
    # Check if the file exists
    if os.path.exists(requested_path) and os.path.isfile(requested_path):
        # Use safe send_from_directory which handles paths securely
        return send_from_directory(static_folder_path, safe_path)
    else:
        # If the file doesn't exist, serve index.html as fallback
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

@app.route('/api/server/id')
def get_server_id():
    """Return the unique server instance ID"""
    return jsonify({'instance_id': server_instance_id})

@app.route('/api/looks')
def get_looks():
    """Return the looks a host can pick, for the dashboard's menu"""
    return jsonify([{'name': name, 'label': label} for name, label in GAME_LOOKS.items()])

@app.route('/api/join')
def get_join_info():
    """Return the address players open to join, and its QR code as an image data URI."""
    url = app.config['JOIN_URL'] or request.host_url.rstrip('/')
    qr_code = segno.make(url, micro=False).svg_data_uri(scale=6, border=2)
    response = jsonify({'url': url, 'qr_code': qr_code})
    response.headers['Cache-Control'] = 'no-store'  # The answer depends on the address used
    return response
