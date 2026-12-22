// Shows how to play on the dashboard, for the host to explain to the room.
// Uses the socket from dashboard.js and the rules from themes.js.

function updateHowToPlay({ mode, theme }) {
    if (theme) window.themeManager.setTheme(theme);
    if (mode) window.themeManager.setMode(mode);
    const guide = window.themeManager.getGuide();
    document.getElementById('how-to-play-role').textContent = guide.role;
    document.getElementById('how-to-play-goal').textContent = guide.goal;
    document.getElementById('how-to-play-tip').textContent = guide.answerTip;
    window.themeManager.renderGuideRules(document.getElementById('how-to-play-rules'), guide);
}

// Before the game, the page shows how to join. During it, the teams table takes over.
function showStage(gameStarted) {
    document.body.classList.toggle('game-started', gameStarted);
}

socket.on('dashboard_update', ({ game_state: gameState }) => {
    if (gameState) {
        updateHowToPlay(gameState);
        showStage(Boolean(gameState.started));
    }
});
socket.on('game_state_changed', data => showStage(Boolean(data.game_started)));
socket.on('game_state_sync', updateHowToPlay);
socket.on('game_mode_changed', ({ mode }) => updateHowToPlay({ mode }));
socket.on('game_theme_changed', ({ theme }) => updateHowToPlay({ theme }));

updateHowToPlay({});
