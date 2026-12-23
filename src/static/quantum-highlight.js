// Highlights AQM Joe teams that both answered Green and never missed, if the host turns it on.
// The server decides which teams qualify (quantum_sign). Uses the socket from dashboard.js and the cards from cards.js.
const quantumToggle = document.getElementById('quantum-toggle');

// Any agreed plan that can give Green with Green is at least as likely to miss,
// so n of them before the first miss happen at most 1 time in 2^n.
function createQuantumBadge(team) {
    const badge = document.createElement('span');
    badge.className = 'quantum-badge';
    const count = document.createElement('span');
    count.textContent = `× ${team.green_green_rounds}, no misses`;
    const odds = document.createElement('span');
    odds.className = 'quantum-odds';
    odds.textContent = `By luck: at most 1 in ${(2 ** team.green_green_rounds).toLocaleString('en')}`;
    badge.append(createChip('Green'), createChip('Green'), count, odds);
    return badge;
}

// The badges are always on the page, and this class shows them
function showQuantumHighlight(enabled) {
    document.body.classList.toggle('highlight-quantum', enabled);
    quantumToggle.checked = enabled;
}

document.querySelectorAll('.quantum-note').forEach(note => {
    note.textContent = 'Highlighted teams both said Green and never missed. An agreed plan can only do that by risking a miss. Entangled partners can do it without any risk.';
});

quantumToggle.addEventListener('change', () => socket.emit('set_quantum_highlight', { enabled: quantumToggle.checked }));
socket.on('connection_established', data => showQuantumHighlight(data.highlight_quantum));
socket.on('quantum_highlight_changed', data => showQuantumHighlight(data.enabled));
