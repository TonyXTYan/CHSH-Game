// Shows how to play on the dashboard, for the host to explain to the room.
// Uses the socket from dashboard.js and the rules from themes.js.
const howToPlay = document.getElementById('how-to-play');
let howToPlayGameStarted = null;

function updateHowToPlay({ mode, theme }) {
    if (theme) window.themeManager.setTheme(theme);
    if (mode) window.themeManager.setMode(mode);
    const guide = window.themeManager.getGuide();
    document.getElementById('how-to-play-role').textContent = guide.role;
    document.getElementById('how-to-play-goal').textContent = guide.goal;
    document.getElementById('how-to-play-tip').textContent = guide.answerTip;
    window.themeManager.renderGuideRules(document.getElementById('how-to-play-rules'), guide);
}

// Make room for the teams table during the game. The host can still open or close it by hand.
function foldHowToPlay(gameStarted) {
    if (gameStarted !== howToPlayGameStarted) {
        howToPlayGameStarted = gameStarted;
        howToPlay.open = !gameStarted;
    }
}

socket.on('dashboard_update', ({ game_state: gameState }) => {
    if (gameState) {
        updateHowToPlay(gameState);
        foldHowToPlay(Boolean(gameState.started));
    }
});
socket.on('game_state_changed', data => foldHowToPlay(Boolean(data.game_started)));
socket.on('game_state_sync', updateHowToPlay);
socket.on('game_mode_changed', ({ mode }) => updateHowToPlay({ mode }));
socket.on('game_theme_changed', ({ theme }) => updateHowToPlay({ theme }));

updateHowToPlay({});
