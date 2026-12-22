// Shows the join link and QR code. Kept out of dashboard.js, which needs the Socket.IO script from a CDN.
async function showJoinInfo() {
    const joinLink = document.getElementById('join-link');
    try {
        const response = await fetch('/api/join');
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const {url, qr_code} = await response.json();
        joinLink.href = url;
        joinLink.textContent = url.replace(/^https?:\/\//, '');
        const qrCode = document.getElementById('join-qr-code');
        qrCode.src = qr_code;
        qrCode.hidden = false;
    } catch (error) {
        console.error('Error loading the join link:', error);
        joinLink.href = window.location.origin;
        joinLink.textContent = window.location.host;
    }
}

showJoinInfo();
