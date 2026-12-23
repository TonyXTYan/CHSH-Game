// Ends the game and shows the final leaderboard on the dashboard. Uses the socket from dashboard.js and the words from standings.js.
const podium = document.getElementById('podium');
const leaderboardRest = document.getElementById('leaderboard-rest');
const leaderboardNote = document.getElementById('leaderboard-note');

function createText(tag, className, text) {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    return element;
}

// The team's name, with its badge if it has one. quantum-highlight.js shows or hides the badges.
function createName(team) {
    const name = createText('strong', '', team.team_name);
    if (team.quantum_sign) name.append(createQuantumBadge(team));
    return name;
}

// One step for each of the first three places. Tied teams stand on the same step.
function createStep(place, teams, mode) {
    const step = document.createElement('li');
    step.className = `step place-${place}`;
    step.append(createText('span', 'step-place', `${teams.length > 1 ? 'Joint ' : ''}${formatPlace(place)}`));
    const names = createText('div', 'step-names', '');
    names.classList.toggle('many', teams.length > 3);
    names.append(...teams.map(createName));
    step.append(names, createText('span', 'step-score', formatScore(teams[0], mode)));
    if (teams.length === 1) {
        step.append(createText('span', 'step-rounds', `${teams[0].scored} of ${teams[0].total} rounds`));
    }
    return step;
}

function showLeaderboard(scores) {
    document.body.classList.toggle('game-ended', Boolean(scores));
    resetConfirmations();
    if (!scores) return;

    const steps = [1, 2, 3].map(place => [place, scores.teams.filter(team => team.place === place)])
        .filter(([, teams]) => teams.length > 0);
    podium.replaceChildren(...steps.map(([place, teams]) => createStep(place, teams, scores.mode)));
    leaderboardRest.replaceChildren(...scores.teams.filter(team => team.place > 3).map(team => {
        const row = document.createElement('li');
        row.append(createText('span', '', team.place), createName(team),
            createText('span', '', formatScore(team, scores.mode)));
        return row;
    }));

    document.getElementById('leaderboard-meaning').textContent = getScoreMeaning(scores.mode);
    const short = scores.enough_rounds ? '' : 'This was a short game: no team was asked every pair of questions often enough for the trophy.';
    leaderboardNote.textContent = scores.teams.length
        ? [getUnrankedNote(scores), short].filter(Boolean).join(' ')
        : 'No team finished a round.';
    window.scrollTo(0, 0);
}

// Buttons that need a second tap, so that a slip during a live game does nothing
const confirmations = [];

function confirmFirst(button, question, action) {
    const label = button.textContent;
    let timer = null;
    const reset = () => {
        clearTimeout(timer);
        timer = null;
        button.textContent = label;
        button.classList.remove('confirming');
    };
    confirmations.push(reset);
    button.addEventListener('click', event => {
        if (timer === null) {
            button.textContent = question;
            button.classList.add('confirming');
            timer = setTimeout(reset, 4000);
        } else if (event.detail < 2) { // The second half of a double click is not an answer
            reset();
            action();
        }
    });
}

function resetConfirmations() {
    confirmations.forEach(reset => reset());
}

confirmFirst(document.getElementById('end-game-btn'), 'Tap again to end', () => socket.emit('end_game'));
confirmFirst(document.getElementById('new-game-btn'), 'Tap again to clear scores', () => socket.emit('restart_game'));
document.getElementById('continue-game-btn').addEventListener('click', () => socket.emit('continue_game'));

socket.on('connection_established', data => showLeaderboard(data.final_scores));
socket.on('final_scores_changed', data => showLeaderboard(data.final_scores));
