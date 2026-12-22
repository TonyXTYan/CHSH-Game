// Applies the look the host picked. Loaded in the head, so the page starts with the last look and does not flash.
const darkDevice = window.matchMedia('(prefers-color-scheme: dark)');
let gameLook = 'clean';

function applyLook(look) {
    if (look) gameLook = look;
    const root = document.documentElement;
    root.dataset.look = gameLook === 'clean' ? (darkDevice.matches ? 'clean-dark' : 'clean-light') : gameLook;
}

// Every page gets the look when it connects, and again when the host changes it
function followLook(socket) {
    const follow = look => {
        applyLook(look);
        try {
            localStorage.setItem('game_look', gameLook);
        } catch (error) {
            console.warn('Could not remember the look:', error);
        }
    };
    socket.on('connection_established', data => follow(data.game_look));
    socket.on('game_look_changed', data => follow(data.look));
}

darkDevice.addEventListener('change', () => applyLook());

try {
    applyLook(localStorage.getItem('game_look'));
} catch {
    applyLook(); // Storage is blocked
}
