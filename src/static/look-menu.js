// Applies the look to the dashboard, and fills the host's menu of looks in Advanced Controls. Uses the socket from dashboard.js and gameLook from looks.js.
const lookMenu = document.getElementById('look-dropdown');

async function fillLookMenu() {
    try {
        const response = await fetch('/api/looks');
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const looks = await response.json();
        lookMenu.replaceChildren(...looks.map(({ name, label }) => new Option(label, name)));
        lookMenu.value = gameLook;
    } catch (error) {
        console.error('Error loading the looks:', error);
    }
}

lookMenu.addEventListener('change', () => socket.emit('change_game_look', { look: lookMenu.value }));

// First, so that gameLook is up to date when showLook runs
followLook(socket);
const showLook = () => { lookMenu.value = gameLook; };
socket.on('connection_established', showLook);
socket.on('game_look_changed', showLook);

fillLookMenu();
