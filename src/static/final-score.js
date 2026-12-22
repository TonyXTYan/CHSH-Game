// The final score on a player's phone, and the leaderboard behind it. Uses standings.js, themes.js and the state in app.js.
const finalSection = document.getElementById('finalSection');
const finalPlace = document.getElementById('finalPlace');
const finalKinds = document.getElementById('finalKinds');
const finalBoard = document.getElementById('finalBoard');
const finalNote = document.getElementById('finalNote');
const finalViewBtn = document.getElementById('finalViewBtn');

let finalScores = null; // From the server while the game is ended
let finalView = 'score'; // Or 'board'

// Phones often reconnect at the end of a game and lose their team, so remember which score to show
function rememberTeam(teamName) {
    try {
        sessionStorage.setItem('my_team', teamName);
    } catch (error) {
        console.warn('Could not remember the team:', error);
    }
}

function getMyTeamName() {
    try {
        return currentTeam || sessionStorage.getItem('my_team');
    } catch {
        return currentTeam; // Storage is blocked
    }
}

function getMyResult() {
    return finalScores?.teams.find(team => team.team_name === getMyTeamName());
}

// Someone new can still make a team for the next game
function isFinalShown() {
    return Boolean(finalScores) && Boolean(getMyResult() || isTeamReady());
}

function getFinalStep() {
    const mine = getMyResult();
    if (!mine || finalView === 'board') {
        return { step: 'final', title: 'Leaderboard', text: getScoreMeaning(finalScores.mode) };
    }
    const chsh = finalScores.mode === 'classic' ? 'CHSH value. ' : '';
    return {
        step: 'final',
        title: formatScore(mine, finalScores.mode),
        text: `${chsh}${mine.scored} of ${mine.total} rounds scored`
    };
}

function getKindName(kind) {
    const [, b, , y] = window.themeManager.getShortItems();
    return {
        color_food: 'A color and a food',
        food_food: 'Two foods',
        color_color: 'Two colors',
        different: `${b} and ${y}`,
        same: 'Other pairs'
    }[kind];
}

function renderFinal() {
    finalSection.hidden = !isFinalShown();
    if (finalSection.hidden) return;

    const mine = getMyResult();
    const showScore = Boolean(mine) && finalView === 'score';
    document.body.classList.toggle('final-score', showScore);
    finalPlace.hidden = finalKinds.hidden = !showScore;
    finalBoard.hidden = showScore;
    finalViewBtn.hidden = !mine;
    finalViewBtn.textContent = showScore ? 'See the leaderboard' : 'Back to my score';

    if (showScore) {
        renderMyResult(mine);
        finalNote.textContent = '';
    } else {
        finalBoard.replaceChildren(...finalScores.teams.filter(team => team.place).map(team => createBoardRow(team, mine)));
        finalNote.textContent = getUnrankedNote(finalScores) || (finalScores.teams.length ? '' : 'No team finished a round.');
    }
}

function renderMyResult(mine) {
    const ranked = finalScores.teams.filter(team => team.place);
    const isTied = ranked.filter(team => team.place === mine.place).length > 1;
    finalPlace.textContent = mine.place
        ? `${isTied ? 'Joint ' : ''}${formatPlace(mine.place)} of ${ranked.length} team${ranked.length === 1 ? '' : 's'}`
        : 'Too few rounds to be ranked';

    finalKinds.replaceChildren(...mine.kinds.map(({ kind, scored, total }) => {
        const row = document.createElement('div');
        const name = document.createElement('span');
        name.textContent = getKindName(kind);
        const count = document.createElement('strong');
        count.textContent = `${scored} of ${total}`;
        const bar = document.createElement('div');
        bar.className = 'bar';
        const fill = document.createElement('div');
        fill.style.width = `${100 * scored / total}%`;
        bar.append(fill);
        row.append(name, count, bar);
        return row;
    }));
}

function createBoardRow(team, mine) {
    const row = document.createElement('li');
    row.classList.toggle('mine', team === mine);
    row.append(...[team.place, team.team_name, formatScore(team, finalScores.mode)].map(text => {
        const cell = document.createElement('span');
        cell.textContent = text;
        return cell;
    }));
    return row;
}

// Null means that the host carried on or started a new game
function setFinalScores(scores) {
    if (!scores && !finalScores) return;
    finalScores = scores || null;
    finalView = 'score';
    if (!finalScores && currentTeam) showStatus(''); // Such as "The game has ended"
    updateGameState();
}

finalViewBtn.addEventListener('click', () => {
    finalView = finalView === 'score' ? 'board' : 'score';
    updateGameState();
    window.scrollTo(0, 0);
});
