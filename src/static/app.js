// Application state
let currentTeam = null;
let isCreator = false;
let currentRound = null;
let gameStarted = false;
let gamePaused = false;
let sessionId = null;
let teamId = null;
let currentTeamStatus = null; // Track current team status
let currentGameMode = 'aqmjoe'; // Track current game mode
let currentGameTheme = 'aqmjoe'; // Track current game theme
let playerPosition = null; // Track player position (1 or 2)
let lastRoundResults = null; // Track last round results for display
let joinView = 'start'; // Before joining a team: 'start', 'create' or 'list'
let latestTeams = []; // Every team that can be joined, from the last update
let shownTeams = []; // Names in the list, newest first. Fixed while the list is open, so no row moves under a finger.
let plans = loadPlans(); // {theme: {item: planned answer}}. Only this phone knows them.

// DOM elements
const statusMessage = document.getElementById('statusMessage');
const teamSection = document.getElementById('teamSection');
const questionSection = document.getElementById('questionSection');
const teamNameInput = document.getElementById('teamNameInput');
const availableTeams = document.getElementById('availableTeams');
const inactiveTeams = document.getElementById('inactiveTeams');
const gameHeader = document.getElementById('gameHeader');
const questionItem = document.getElementById('questionItem');
const questionContainer = document.getElementById('questionContainer');
const trueBtn = document.getElementById('trueBtn');
const falseBtn = document.getElementById('falseBtn');
const sessionInfo = document.getElementById('sessionInfo');
const connectionStatus = document.getElementById('connectionStatus');
const joinStart = document.getElementById('joinStart');
const createTeamSection = document.getElementById('createTeamSection');
const joinTeamSection = document.getElementById('joinTeamSection');
const teamSearch = document.getElementById('teamSearch');
const newTeamsBtn = document.getElementById('newTeamsBtn');
const partnerSlots = document.getElementById('partnerSlots');
const planCards = document.getElementById('planCards');
const hand = document.getElementById('hand');
const nextStep = document.getElementById('nextStep');
const nextStepTitle = document.getElementById('nextStepTitle');
const nextStepText = document.getElementById('nextStepText');
const lastRound = document.getElementById('lastRound');
const questionRound = document.getElementById('questionRound');
const guide = document.getElementById('guide');
const guideGoal = document.getElementById('guideGoal');
const guideRole = document.getElementById('guideRole');
const guideRules = document.getElementById('guideRules');

// Connection status handling
function updateConnectionStatus(status) {
    connectionStatus.textContent = status;
    connectionStatus.className = 'connection-status';
    
    switch(status) {
        case 'Connected to server!':
            connectionStatus.classList.add('connected');
            break;
        case 'Disconnected from server':
            connectionStatus.classList.add('disconnected');
            break;
        case 'Reconnecting...':
            connectionStatus.classList.add('reconnecting');
            break;
    }
}

// Show a passing message. Success only clears the last one, because the next-step line says what happened.
function showStatus(message, type = 'info') {
    statusMessage.textContent = message;
    statusMessage.className = 'status-message ' + type;
    statusMessage.hidden = type === 'success' || !message;
}

// Update player position display in game header and responsibility message
function updatePlayerPosition(position) {
    playerPosition = position;
    updateGameHeader();
    updateGuide();
}

// Update button text based on current theme
function updateButtonText() {
    const { trueLabel, falseLabel } = window.themeManager.getAnswerLabels(currentRound?.item);
    const planned = getPlannedAnswer(currentRound?.item);
    [[trueBtn, trueLabel, true], [falseBtn, falseLabel, false]].forEach(([button, label, answer]) => {
        const isPlanned = planned === answer;
        fillCard(button, label, isPlanned ? 'Your plan' : '');
        button.classList.toggle('picked', isPlanned);
        button.setAttribute('aria-label', `Answer option: ${label}${isPlanned ? ', your plan' : ''}`);
    });
}

function loadPlans() {
    try {
        return JSON.parse(sessionStorage.getItem('plans')) || {};
    } catch {
        return {};
    }
}

function getPlannedAnswer(item) {
    return plans[currentGameTheme]?.[item];
}

function planAnswer(items, answer) {
    plans[currentGameTheme] = { ...plans[currentGameTheme], ...Object.fromEntries(items.map(item => [item, answer])) };
    try {
        sessionStorage.setItem('plans', JSON.stringify(plans)); // Survives a page refresh
    } catch (error) {
        console.warn('Could not remember the plan:', error);
    }
    renderPlanCards();
}

// One pair of cards for each question this player may get. A tap raises the card to play.
function renderPlanCards() {
    const focused = document.activeElement?.dataset.card;
    planCards.replaceChildren(...window.themeManager.getPlanQuestions(playerPosition).map(({ label, items }) => {
        const group = document.createElement('fieldset');
        const legend = document.createElement('legend');
        legend.textContent = label;
        const pair = document.createElement('div');
        pair.className = 'hand';
        const { trueLabel, falseLabel } = window.themeManager.getAnswerLabels(items[0]);
        [[trueLabel, true], [falseLabel, false]].forEach(([answerLabel, answer]) => {
            const card = document.createElement('button');
            const isPlanned = getPlannedAnswer(items[0]) === answer;
            card.className = 'card plan-card';
            card.dataset.card = items[0] + answer;
            card.classList.toggle('picked', isPlanned);
            card.setAttribute('aria-pressed', isPlanned);
            fillCard(card, answerLabel);
            card.addEventListener('click', () => planAnswer(items, answer));
            pair.append(card);
        });
        group.append(legend, pair);
        return group;
    }));
    if (focused) planCards.querySelector(`[data-card="${focused}"]`)?.focus();
}

function updateQuestionAccessibilityLabel(questionText) {
    if (!questionContainer) {
        return;
    }
    const text = (questionText || '').trim();
    questionContainer.setAttribute('aria-label', text ? `Question: ${text}` : 'Question');
}

// Update game mode (only log to console, don't show in UI)
function updateGameMode(mode) {
    currentGameMode = mode;
    console.log('Game mode:', mode);
    
    // Update theme manager mode
    if (window.themeManager) {
        window.themeManager.setMode(mode);
    }
    
    updateGameState();
}

// Update game theme
function updateGameTheme(theme) {
    currentGameTheme = theme;
    console.log('Game theme:', theme);
    
    // Update theme manager theme
    if (window.themeManager) {
        window.themeManager.setTheme(theme);
    }
    
    updateGameState();
}

// Update the game header to show team name and player number
function updateGameHeader() {
    if (isFinalShown() && getMyResult()) {
        gameHeader.textContent = `Final score for ${getMyTeamName()}`;
    } else if (currentTeam && playerPosition) {
        gameHeader.textContent = `${currentTeam} · Player ${playerPosition}`;
    } else if (currentTeam) {
        gameHeader.textContent = currentTeam;
    } else {
        gameHeader.textContent = 'CHSH Game';
    }
}

// Both players are connected, so the team can plan or play
function isTeamReady() {
    return currentTeamStatus === 'full' || currentTeamStatus === 'active';
}

function hasAnswered() {
    return Boolean(currentRound && (currentRound.alreadyAnswered || currentRound.submittedAnswer !== undefined));
}

// What the player should do right now, as { step, title, text }
function getNextStep() {
    if (isFinalShown()) return getFinalStep();
    if (!currentTeam) {
        return {
            start: { step: 'join', title: 'Two players, one plan', text: 'Find a partner. You need a phone each.' },
            create: { step: 'join', title: 'Name your team', text: 'Your partner will look for this name on their phone.' },
            list: { step: 'join', title: 'Find your partner’s team', text: 'It shows up here once they start it.' }
        }[joinView];
    }
    if (!isTeamReady()) {
        return {
            step: 'wait',
            title: 'Get your partner to join',
            text: `They open ${window.location.host}, tap Join a team and pick “${currentTeam}”.`
        };
    }
    if (!gameStarted) {
        const isAqmJoe = currentGameTheme === 'aqmjoe';
        return {
            step: 'plan',
            title: 'Agree your plan',
            text: `${isAqmJoe ? 'Raise one color and one food' : 'Raise a card for each question'}. Talk it over with your partner.`
        };
    }
    if (gamePaused) {
        return { step: 'play', title: 'Paused', text: 'The host will carry on in a moment.' };
    }
    if (!currentRound) {
        return { step: 'play', title: 'Get ready', text: 'No talking from now on.' };
    }
    if (hasAnswered()) {
        return { step: 'play', title: 'Locked in', text: 'Waiting for your partner.' };
    }
    return { step: 'play', title: 'Tap a card. No talking!', text: window.themeManager.getGuide(playerPosition).answerTip };
}

// Update the next-step line, last round result and scoring guide
function updateGuide() {
    const next = getNextStep();
    // Screen readers repeat a live region on every write, so only write changes
    if (nextStepTitle.textContent !== next.title) nextStepTitle.textContent = next.title;
    if (nextStepText.textContent !== next.text) nextStepText.textContent = next.text;

    if (document.body.dataset.step !== next.step) {
        document.body.dataset.step = next.step;
        guide.open = next.step !== 'play'; // The player can still open it during the game
        window.scrollTo(0, 0);
    }

    updateLastRound(getLastRoundVerdict());

    guide.hidden = !currentTeam || isFinalShown();
    const guideContent = window.themeManager.getGuide(playerPosition);
    guideGoal.textContent = guideContent.goal;
    guideRole.textContent = guideContent.role;
    window.themeManager.renderGuideRules(guideRules, guideContent);
}

function updateLastRound(verdict) {
    lastRound.className = 'last-round';
    if (!verdict) {
        lastRound.textContent = 'Each result appears here.';
        return;
    }
    lastRound.classList.add(verdict.success ? 'hit' : 'miss');
    const answers = document.createElement('div');
    const title = document.createElement('strong');
    title.textContent = verdict.success ? 'Scored!' : 'Missed';
    answers.append(title, 'You', verdict.mine, 'Partner', verdict.partners);
    const why = document.createElement('div');
    why.textContent = verdict.why;
    lastRound.replaceChildren(answers, why);
}

// Function to reset UI to initial state
function resetToInitialView() {
    currentTeam = null;
    isCreator = false;
    currentRound = null;
    teamId = null;
    currentTeamStatus = null; // Reset team status
    playerPosition = null; // Reset player position
    lastRoundResults = null;
    joinView = 'list';
    currentGameMode = 'aqmjoe'; // Reset to default mode
    currentGameTheme = 'aqmjoe'; // Reset to default theme
    localStorage.removeItem('quizSessionData');
    updatePlayerPosition(null);
    updateGameMode('aqmjoe');
    updateGameTheme('aqmjoe');
    updateGameState(); // This will show team creation/joining
    showStatus('You lost connection. Join your team again below, or refresh the page if nothing happens.', 'error');
}

// Update UI based on game state
function updateGameState(newGameStarted = null, isReset = false) {
    if (newGameStarted !== null) {
        gameStarted = Boolean(newGameStarted);
        if (!gameStarted) {
            gamePaused = false; // Reset pause state when game stops
        }
    }

    if (isReset) {
        currentRound = null;
        lastRoundResults = null;
    }

    const isReady = isTeamReady();
    const isFinal = isFinalShown();
    joinStart.hidden = Boolean(currentTeam) || joinView !== 'start';
    createTeamSection.hidden = Boolean(currentTeam) || joinView !== 'create';
    joinTeamSection.hidden = Boolean(currentTeam) || joinView !== 'list';
    partnerSlots.hidden = !currentTeam || isReady;
    planCards.hidden = !currentTeam || !isReady;
    if (!planCards.hidden) renderPlanCards();

    const showQuestions = Boolean(currentTeam && gameStarted && isReady && !isFinal);
    teamSection.hidden = showQuestions || isFinal;
    questionSection.hidden = !showQuestions;

    if (showQuestions) {
        renderQuestion();
    }
    renderFinal();
    updateGameHeader();
    updateAnswerButtons();
    updateGuide();
}

// Show the current question, or a placeholder until the first one arrives
function renderQuestion() {
    const item = currentRound?.item;
    const text = item ? window.themeManager.getItemDisplay(item) : '...';
    if (questionItem.textContent !== text) questionItem.textContent = text;
    const round = currentRound ? `Round ${currentRound.round_number}` : '';
    if (questionRound.textContent !== round) questionRound.textContent = round;
    updateQuestionAccessibilityLabel(text);

    questionItem.classList.toggle('long', text.length > 7);
    hand.querySelectorAll('.other-card').forEach(card => {
        card.hidden = currentGameTheme !== 'aqmjoe' || !item || card.dataset.items.includes(item);
    });
    updateButtonText();
}

// Buttons work only while there is a question this player has not answered
function updateAnswerButtons() {
    const canAnswer = Boolean(currentRound) && isTeamReady() && !gamePaused && !hasAnswered();
    [[trueBtn, true], [falseBtn, false]].forEach(([button, answer]) => {
        button.disabled = !canAnswer;
        button.classList.toggle('chosen', currentRound?.submittedAnswer === answer);
    });
    // The card that was not played becomes the partner's empty place
    hand.classList.toggle('answered', currentRound?.submittedAnswer !== undefined);
}

// Reset all game controls to their initial state
function resetGameControls() {
    currentRound = null;
    questionItem.textContent = '';
    updateGameState();
}

// Update the teams that can be joined
function updateTeamsList(teams) {
    latestTeams = (teams || []).slice().reverse(); // The server lists the oldest first
    renderTeamsList();
}

function setJoinView(view) {
    joinView = view;
    if (view === 'list') {
        teamSearch.value = '';
        shownTeams = [];
        renderTeamsList();
    }
    showStatus('');
    updateGameState();
    window.scrollTo(0, 0);
    if (view === 'create') teamNameInput.focus();
}

function renderTeamsList() {
    const waiting = latestTeams.filter(team => team.is_active).map(team => team.team_name);
    const isOpen = joinView === 'list' && !currentTeam;
    // With no team left to tap, nothing can move under a finger
    if (!isOpen || !shownTeams.some(name => waiting.includes(name))) shownTeams = waiting;

    const search = teamSearch.value.trim().toLowerCase();
    const matches = name => name.toLowerCase().includes(search);
    const newCount = waiting.filter(name => !shownTeams.includes(name)).length;
    newTeamsBtn.hidden = Boolean(search) || newCount === 0;
    newTeamsBtn.textContent = `Show ${newCount} new team${newCount === 1 ? '' : 's'}`;

    const names = search ? waiting.filter(matches) : shownTeams;
    availableTeams.replaceChildren(...names.map(name => waiting.includes(name)
        ? createTeamRow(name, 'join-btn', 'Join', 'Join team', joinTeam)
        : createTeamRow(name, 'join-btn', 'Just filled up', 'Full')));
    if (names.length === 0) {
        const empty = document.createElement('p');
        empty.textContent = search
            ? `No waiting team matches “${teamSearch.value.trim()}”. Check the name on your partner’s phone.`
            : 'No team is waiting yet. Is your partner starting one? It will show up here by itself.';
        availableTeams.append(empty);
    }

    const earlier = latestTeams.filter(team => !team.is_active && matches(team.team_name));
    document.getElementById('inactiveTeamsSection').hidden = earlier.length === 0;
    inactiveTeams.replaceChildren(...earlier.map(team =>
        createTeamRow(team.team_name, 'reactivate-btn', 'Rejoin', 'Rejoin team', reactivateTeam)));
}

// A team in a list. Without onPick it cannot be tapped.
function createTeamRow(teamName, className, note, spokenAction, onPick) {
    const row = document.createElement('button');
    row.className = `team-item ${className}`;
    row.setAttribute('aria-label', `${spokenAction}: ${teamName}`);
    const name = document.createElement('span');
    name.textContent = teamName;
    const noteText = document.createElement('span');
    noteText.textContent = note;
    row.append(name, noteText);
    if (onPick) {
        row.addEventListener('click', () => onPick(teamName));
    } else {
        row.disabled = true;
    }
    return row;
}

function reactivateTeam(teamName) {
    socket.emit('reactivate_team', { team_name: teamName });
    showStatus('Rejoining team...', 'info');
}

// Create a new team
function createTeam() {
    const teamName = teamNameInput.value.trim();
    if (!teamName) {
        showStatus('Please enter a team name', 'error');
        return;
    }
    if (!/^[a-zA-Z0-9 _\-()]+$/.test(teamName)) {
        showStatus('Team name may only contain letters, numbers, spaces, and - _ ( )', 'error');
        return;
    }
    if (teamName.length > 50) {
        showStatus('Team name must be 50 characters or fewer', 'error');
        return;
    }

    socket.emit('create_team', { team_name: teamName });
    showStatus('Creating team...', 'info');
}

// Join an existing team
function joinTeam(teamName) {
    socket.emit('join_team', { team_name: teamName });
    showStatus('Joining team...', 'info');
}

// Submit an answer
function submitAnswer(answer) {
    if (!currentRound || hasAnswered()) return;
    
    socket.emit('submit_answer', {
        round_id: currentRound.round_id,
        item: currentRound.item,
        answer: answer
    });
    
    currentRound.submittedAnswer = answer;
    updateGameState();
}

// Enable or disable answer buttons
function setAnswerButtonsEnabled(enabled) {
    gamePaused = !enabled;
    if (enabled && currentRound && !currentRound.alreadyAnswered) {
        delete currentRound.submittedAnswer; // An answer sent during the pause was refused
    }
    updateGameState();
}

// Socket.io event handlers callbacks
const callbacks = {
    updateConnectionStatus,
    showStatus,
    updateGameState,
    updateTeamsList,
    resetGameControls,
    updateSessionInfo: (id) => sessionInfo.innerHTML = `Session ID: <span class="session-id">${id}</span>`,
    setAnswerButtonsEnabled,
    setFinalScores,
    getCurrentRoundInfo: () => currentRound,
    resetToInitialView,
    setLastRoundResults: (results) => {
        lastRoundResults = results;
        updateGameState();
    },
    
    onConnectionEstablished: (data) => {
        // Handle initial connection with game state
        if (data.game_mode) {
            updateGameMode(data.game_mode);
        }
        if (data.game_theme) {
            updateGameTheme(data.game_theme);
        }
        setFinalScores(data.final_scores);
        updateGameState(data.game_started);
        updateTeamsList(data.available_teams);
    },

    onTeamCreated: (data) => {
        currentTeam = data.team_name;
        rememberTeam(currentTeam);
        teamId = data.team_id;
        isCreator = true;
        gameStarted = data.game_started;
        currentTeamStatus = 'created'; // Set initial team status
        
        // Use actual player slot from backend instead of assuming
        if (data.player_slot) {
            updatePlayerPosition(data.player_slot);
        } else {
            // Fallback for backwards compatibility
            updatePlayerPosition(1);
        }
        
        // Update game mode if provided
        if (data.game_mode) {
            updateGameMode(data.game_mode);
        }
        
        // Update theme if provided
        if (data.game_theme) {
            updateGameTheme(data.game_theme);
        }
        
        showStatus(data.message, 'success');
        updateGameState();
    },

    onTeamJoined: (data) => { // For the player who just joined
        currentTeam = data.team_name;
        rememberTeam(currentTeam);
        isCreator = false; // Player joining is never the creator of an existing team
        gameStarted = data.game_started;
        teamId = data.team_id; // Assuming team_id is sent, if not, it might be part of team_status_update

        // Use actual player slot from backend instead of assuming
        // This fixes the bug where player position was incorrectly determined by join order
        // instead of actual database slot assignment (important for new game mode)
        if (data.player_slot) {
            updatePlayerPosition(data.player_slot);
        } else {
            // Fallback for backwards compatibility - but this could be wrong
            updatePlayerPosition(2);
        }
        
        // Update game mode if provided
        if (data.game_mode) {
            updateGameMode(data.game_mode);
        }
        
        // Update theme if provided  
        if (data.game_theme) {
            updateGameTheme(data.game_theme);
        }

        showStatus(data.message, 'success');
        
        currentTeamStatus = data.team_status || currentTeamStatus;
        updateGameState(); // Call to ensure UI reflects currentTeam being set
    },

    onPlayerJoined: (data) => { // Generic notification, less critical now with team_status_update
        showStatus(data.message, 'success');
        // gameStarted = data.game_started; // This should come from team_status_update
        // updateGameState(); // team_status_update will handle this
    },

    onTeamStatusUpdate: (data) => { // For all members of a team when its status changes
        console.log('Team status update:', data);
        // After creating a team, the server sends only the status here
        if (data.game_started !== undefined) {
            gameStarted = data.game_started;
        }
        if (data.game_paused !== undefined) {
            gamePaused = data.game_paused;
        }

        if (currentTeam === data.team_name) { // Ensure this update is for the current player's team
            currentTeamStatus = data.status; // Update tracked team status
            if (isTeamReady()) {
                showStatus('Your team is paired up!', 'success');
            } else {
                // The server starts a new round when the partner is back
                currentRound = null;
            }
        }
        updateGameState(); // Refresh main game UI (team vs question section)
    },

    onGameStart: () => { // Global game start event from dashboard
        gameStarted = true;
        showStatus('Game has started! Get ready for questions.', 'success');
        updateGameState();
    },

    onError: () => {
        // The server refused the answer, so let the player send it again
        if (currentRound && !currentRound.alreadyAnswered) {
            delete currentRound.submittedAnswer;
            updateGameState();
        }
    },

    onNewQuestion: (data) => {
        console.log('New question received:', data);
        currentRound = data;
        currentRound.alreadyAnswered = false;
        // Keep lastRoundResults: it is shown during the new round
        showStatus(`Round ${data.round_number}`, 'success');
        updateGameState();

        // Questions often repeat, so flash to show that this is a new one
        questionContainer.classList.remove('new-question');
        void questionContainer.offsetWidth; // Restarts the animation
        questionContainer.classList.add('new-question');
    },

    onAnswerConfirmed: (data) => {
        if (currentRound) currentRound.alreadyAnswered = true;
        showStatus(data.message, 'success');
        updateGameState();
    },

    onTeamDisbanded: (data) => {
        currentTeam = null;
        joinView = 'start';
        isCreator = false;
        currentRound = null;
        currentTeamStatus = null; // Reset team status
        lastRoundResults = null;
        playerPosition = null; // Reset player position
        localStorage.removeItem('quizSessionData');
        updatePlayerPosition(null);
        showStatus(data.message, 'error');
        updateGameState();
    },

    onLeftTeam: (data) => {
        currentTeam = null;
        joinView = 'start';
        isCreator = false;
        currentRound = null;
        currentTeamStatus = null; // Reset team status
        lastRoundResults = null;
        playerPosition = null; // Reset player position
        localStorage.removeItem('quizSessionData');
        updatePlayerPosition(null);
        showStatus(data.message, 'success');
        updateGameState();
    },

    onGameModeChanged: (data) => {
        updateGameMode(data.mode);
        showStatus('The host changed the game. Check how to score, below.', 'info');
    },

    onGameThemeChanged: (data) => {
        updateGameTheme(data.theme);
        showStatus('The host changed the game. Check how to score, below.', 'info');
    },
    
    onGameStateSync: (data) => {
        if (data.mode && data.mode !== currentGameMode) {
            updateGameMode(data.mode);
        }
        if (data.theme && data.theme !== currentGameTheme) {
            updateGameTheme(data.theme);
        }
    }
};

// Initialize Socket.io
const socket = io();
followLook(socket);
initializeSocketHandlers(socket, callbacks);

// Event listeners
createTeamSection.addEventListener('submit', event => {
    event.preventDefault();
    createTeam();
});
document.getElementById('startTeamBtn').addEventListener('click', () => setJoinView('create'));
document.getElementById('findTeamBtn').addEventListener('click', () => setJoinView('list'));
document.querySelectorAll('.back-btn').forEach(button => button.addEventListener('click', () => setJoinView('start')));
teamSearch.addEventListener('input', renderTeamsList);
newTeamsBtn.addEventListener('click', () => {
    shownTeams = [];
    renderTeamsList();
});
trueBtn.addEventListener('click', () => submitAnswer(true));
falseBtn.addEventListener('click', () => submitAnswer(false));

// Cards that never change
['Red', 'Peas', 'Green', 'Carrots'].forEach(label => {
    const card = document.createElement('div');
    card.className = 'card';
    fillCard(card, label);
    document.getElementById('cardFan').append(card);
});
hand.querySelectorAll('.other-card').forEach(card => fillCard(card, card.dataset.label));

// Initialize UI
updateGameState();
updateButtonText();

// Log initial mode on page load
console.log('Page loaded - current mode:', currentGameMode);

// The last round from this player's side, or null if the server sent incomplete details
function getLastRoundVerdict() {
    const last = lastRoundResults;
    if (!last || !last.p1_item || !last.p2_item ||
        typeof last.p1_answer !== 'boolean' || typeof last.p2_answer !== 'boolean') {
        return null;
    }
    const describe = (item, answer) => {
        const { trueLabel, falseLabel } = window.themeManager.getAnswerLabels(item);
        const label = answer ? trueLabel : falseLabel;
        // Green, Red, Peas and Carrots already say which question it was
        if (currentGameTheme === 'aqmjoe') return createChip(label);
        const answerText = document.createElement('strong');
        // The food emoji is enough, and keeps the line short on a phone
        answerText.textContent = `${window.themeManager.getItemDisplay(item).split(' ')[0]} ${label}`;
        return answerText;
    };
    const p1 = describe(last.p1_item, last.p1_answer);
    const p2 = describe(last.p2_item, last.p2_answer);
    const [mine, partners] = playerPosition === 2 ? [p2, p1] : [p1, p2];
    return {
        ...window.themeManager.judgeRound(last.p1_item, last.p2_item, last.p1_answer, last.p2_answer),
        mine,
        partners
    };
}
