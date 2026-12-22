import gzip
import os
import pytest
from src.config import app
import src.routes.static  # ensure routes are registered


def test_static_subdirectory_serving(tmp_path):
    client = app.test_client()
    # Ensure subdirectory file exists
    sub_dir = os.path.join(app.static_folder, 'sub')
    os.makedirs(sub_dir, exist_ok=True)
    file_path = os.path.join(sub_dir, 'hello.txt')
    with open(file_path, 'w') as f:
        f.write('hello world')

    resp = client.get('/sub/hello.txt')
    assert resp.status_code == 200
    assert resp.data.decode().strip() == 'hello world'

def test_serve_dashboard():
    client = app.test_client()
    resp = client.get('/dashboard')
    assert resp.status_code == 200
    assert b'Host Dashboard' in resp.data

def test_view_only_dashboard_is_the_dashboard_page():
    client = app.test_client()
    assert client.get('/dashboard/view').data == client.get('/dashboard').data

def test_serve_about():
    client = app.test_client()
    resp = client.get('/about')
    assert resp.status_code == 200
    assert b'url=https://github.com/TonyXTYan/CHSH-Game' in resp.data

def test_serve_index():
    client = app.test_client()
    resp = client.get('/index')
    assert resp.status_code == 200
    assert b'CHSH Game' in resp.data

def test_serve_fallback_to_index():
    client = app.test_client()
    resp = client.get('/nonexistentfile.txt')
    assert resp.status_code == 200
    assert b'CHSH Game' in resp.data

def test_serve_forbidden_traversal():
    client = app.test_client()
    resp = client.get('/../secret.txt')
    assert resp.status_code == 403

def test_serve_missing_index_returns_404(tmp_path, monkeypatch):
    client = app.test_client()
    # Temporarily point static folder to empty temp dir without index.html
    original = app.static_folder
    try:
        tmp_path.mkdir(exist_ok=True)
        monkeypatch.setattr(app, 'static_folder', str(tmp_path))
        resp = client.get('/nonexistent')
        assert resp.status_code == 404
        assert b'index.html not found' in resp.data
    finally:
        monkeypatch.setattr(app, 'static_folder', original)

def test_get_server_id():
    client = app.test_client()
    resp = client.get('/api/server/id')
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'instance_id' in data

@pytest.mark.parametrize('path', ['/app.js', '/static/app.js', '/dashboard'])
def test_static_text_is_compressed_when_accepted(path):
    client = app.test_client()
    plain = client.get(path)
    packed = client.get(path, headers={'Accept-Encoding': 'gzip'})
    assert 'Content-Encoding' not in plain.headers
    assert packed.headers['Content-Encoding'] == 'gzip'
    assert 'Accept-Encoding' in packed.headers['Vary']
    assert gzip.decompress(packed.data) == plain.data
    assert int(packed.headers['Content-Length']) == len(packed.data) < len(plain.data) / 2

def test_compressed_static_file_can_be_revalidated():
    client = app.test_client()
    headers = {'Accept-Encoding': 'gzip'}
    etag = client.get('/static/app.js', headers=headers).headers['ETag']
    resp = client.get('/static/app.js', headers={**headers, 'If-None-Match': etag})
    assert resp.status_code == 304
    assert resp.data == b''

def test_compressed_static_file_is_refreshed_when_it_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(app, 'static_folder', str(tmp_path))
    page = tmp_path / 'page.html'
    client = app.test_client()
    for text in ('first', 'second version'):
        page.write_text(text)
        resp = client.get('/page.html', headers={'Accept-Encoding': 'gzip'})
        assert gzip.decompress(resp.data).decode() == text


def test_join_info_uses_the_address_of_the_request():
    data = app.test_client().get('/api/join', base_url='http://192.168.1.20:8080').get_json()
    assert data['url'] == 'http://192.168.1.20:8080'
    assert data['qr_code'].startswith('data:image/svg+xml')


def test_join_info_uses_https_behind_a_proxy():
    data = app.test_client().get('/api/join', base_url='http://game.example',
                                 headers={'X-Forwarded-Proto': 'https'}).get_json()
    assert data['url'] == 'https://game.example'


def test_join_url_setting_wins(monkeypatch):
    client = app.test_client()
    expected = client.get('/api/join', base_url='https://play.example').get_json()
    monkeypatch.setitem(app.config, 'JOIN_URL', 'https://play.example')
    data = client.get('/api/join', base_url='http://localhost:8080').get_json()
    assert data == expected  # The same link and the same QR code
    monkeypatch.setitem(app.config, 'JOIN_URL', '')
    assert client.get('/api/join', base_url='http://localhost:8080').get_json()['qr_code'] != expected['qr_code']


def test_dashboard_names_no_fixed_host_or_qr_service():
    html = app.test_client().get('/dashboard').get_data(as_text=True)
    assert 'fly.dev' not in html
    assert 'genqrcode' not in html
    assert 'id="join-link"' in html
    assert 'id="join-qr-code"' in html
