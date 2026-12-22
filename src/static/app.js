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

// DOM elements
const statusMessage = document.getElementById('statusMessage');
const teamSection = document.getElementById('teamSection');
const questionSection = document.getElementById('questionSection');
const teamNameInput = document.getElementById('teamNameInput');
const createTeamBtn = document.getElementById('createTeamBtn');
const availableTeams = document.getElementById('availableTeams');
const inactiveTeams = document.getElementById('inactiveTeams');
const gameHeader = document.getElementById('gameHeader');
const questionItem = document.getElementById('questionItem');
const questionContainer = document.getElementById('questionContainer');
const trueBtn = document.getElementById('trueBtn');
const falseBtn = document.getElementById('falseBtn');
const sessionInfo = document.getElementById('sessionInfo');
const connectionStatus = document.getElementById('connectionStatus');
const steps = document.getElementById('steps');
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
    trueBtn.textContent = trueLabel;
    falseBtn.textContent = falseLabel;
    updateAnswerAccessibilityLabels();
}

function updateQuestionAccessibilityLabel(questionText) {
    if (!questionContainer) {
        return;
    }
    const text = (questionText || '').trim();
    questionContainer.setAttribute('aria-label', text ? `Question: ${text}` : 'Question');
}

function updateAnswerAccessibilityLabels() {
    const trueText = (trueBtn.textContent || 'True').trim();
    const falseText = (falseBtn.textContent || 'False').trim();
    trueBtn.setAttribute('aria-label', `Answer option: ${trueText}`);
    falseBtn.setAttribute('aria-label', `Answer option: ${falseText}`);
}

// Update game mode (only log to console, don't show in UI)
function updateGameMode(mode) {
    currentGameMode = mode;
    console.log('Game mode:', mode);
    
    // Update theme manager mode
    if (window.themeManager) {
        window.themeManager.setMode(mode);
    }
    
    updateGuide();
}

// Update game theme
function updateGameTheme(theme) {
    currentGameTheme = theme;
    console.log('Game theme:', theme);
    
    // Update theme manager theme
    if (window.themeManager) {
        window.themeManager.setTheme(theme);
    }
    
    updateGuide();
    updateButtonText();
}

// Update the game header to show team name and player number
function updateGameHeader() {
    if (currentTeam && playerPosition) {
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

// What the player should do right now, as { step, title, text, waiting }
function getNextStep() {
    if (!currentTeam) {
        return {
            step: 'team',
            title: 'Find a partner',
            text: 'You play in pairs, each on your own phone. One of you creates a team, then the other joins it.'
        };
    }
    if (!isTeamReady()) {
        return {
            step: 'team',
            title: 'Get your partner to join',
            text: `On their phone, they open ${window.location.host} and tap Join next to “${currentTeam}”.`,
            waiting: true
        };
    }
    if (!gameStarted) {
        return {
            step: 'plan',
            title: 'Plan with your partner now',
            text: 'Agree what you will each answer to every question. No talking once the host starts the game.'
        };
    }
    if (gamePaused) {
        return { step: 'play', title: 'Paused', text: 'Wait for the host to resume the game.', waiting: true };
    }
    if (!currentRound) {
        return { step: 'play', title: 'Get ready', text: 'No talking from now on.', waiting: true };
    }
    if (hasAnswered()) {
        return { step: 'play', title: 'Answer locked', text: 'Waiting for your partner.', waiting: true };
    }
    return {
        step: 'play',
        title: 'Tap an answer. No talking!',
        text: window.themeManager.getGuide(playerPosition).answerTip
    };
}

// Update the next-step line, last round result and scoring guide
function updateGuide() {
    const next = getNextStep();
    steps.querySelectorAll('li').forEach(item => {
        if (item.dataset.step === next.step) {
            item.setAttribute('aria-current', 'step');
        } else {
            item.removeAttribute('aria-current');
        }
    });
    // Screen readers repeat a live region on every write, so only write changes
    if (nextStepTitle.textContent !== next.title) nextStepTitle.textContent = next.title;
    if (nextStepText.textContent !== next.text) nextStepText.textContent = next.text;
    nextStep.classList.toggle('waiting', Boolean(next.waiting));
    document.body.classList.toggle('playing', next.step === 'play');

    const verdict = getLastRoundVerdict();
    updateLastRound(verdict);

    guide.hidden = !currentTeam;
    const guideContent = window.themeManager.getGuide(playerPosition);
    guideGoal.textContent = guideContent.goal;
    guideRole.textContent = guideContent.role;
    window.themeManager.renderGuideRules(guideRules, guideContent, verdict && !verdict.success ? verdict.key : null);
}

function updateLastRound(verdict) {
    lastRound.className = 'last-round';
    if (!verdict) {
        lastRound.textContent = 'Each result appears here.';
        return;
    }
    lastRound.classList.add(verdict.success ? 'hit' : 'miss');
    const title = document.createElement('strong');
    title.textContent = verdict.success ? '✅ Last round scored' : '❌ Last round missed';
    const answers = document.createElement('span');
    answers.textContent = `You: ${verdict.mine} · Partner: ${verdict.partners}`;
    lastRound.replaceChildren(title, answers);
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

    // Forms are only useful before joining a team
    document.getElementById('createTeamSection').hidden = Boolean(currentTeam);
    document.getElementById('joinTeamSection').hidden = Boolean(currentTeam);

    const showQuestions = Boolean(currentTeam && gameStarted && isTeamReady());
    teamSection.style.display = showQuestions ? 'none' : 'block';
    questionSection.style.display = showQuestions ? 'block' : 'none';

    if (showQuestions) {
        renderQuestion();
    }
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

    questionContainer.style.backgroundColor = window.themeManager.getQuestionBoxColor(playerPosition);
    questionContainer.style.color = window.themeManager.getQuestionTextColor();
    questionSection.classList.toggle('food-question', currentGameTheme === 'aqmjoe' && (item === 'X' || item === 'Y'));
    updateButtonText();
}

// Buttons work only while there is a question this player has not answered
function updateAnswerButtons() {
    const canAnswer = Boolean(currentRound) && isTeamReady() && !gamePaused && !hasAnswered();
    [[trueBtn, true], [falseBtn, false]].forEach(([button, answer]) => {
        button.disabled = !canAnswer;
        button.classList.toggle('paused', gamePaused);
        button.classList.toggle('chosen', currentRound?.submittedAnswer === answer);
    });
}

// Reset all game controls to their initial state
function resetGameControls() {
    currentRound = null;
    questionItem.textContent = '';
    updateGameState();
}

// Update available teams list
function updateTeamsList(teams) {
    teams = teams || [];

    // Split teams into active and inactive
    const activeTeamsList = teams.filter(team => team.is_active);
    const inactiveTeamsList = teams.filter(team => !team.is_active);
    
    // Update active teams
    if (activeTeamsList.length === 0) {
        availableTeams.innerHTML = '<div class="team-item">No teams are waiting for a player yet.</div>';
    } else {
        availableTeams.innerHTML = '';
        activeTeamsList.forEach(team => {
            const teamElement = document.createElement('div');
            teamElement.className = 'team-item';
            
            const nameSpan = document.createElement('span');
            nameSpan.textContent = team.team_name;
            
            const joinButton = document.createElement('button');
            joinButton.className = 'join-btn';
            joinButton.setAttribute('data-team-name', team.team_name);
            joinButton.setAttribute('aria-label', 'Join team: ' + team.team_name);
            joinButton.textContent = 'Join';
            joinButton.onclick = (e) => {
                e.stopPropagation();
                joinTeam(team.team_name);
            };
            
            teamElement.appendChild(nameSpan);
            teamElement.appendChild(joinButton);
            availableTeams.appendChild(teamElement);
        });
    }
    
    // Update inactive teams
    document.getElementById('inactiveTeamsSection').hidden = inactiveTeamsList.length === 0;
    if (inactiveTeamsList.length === 0) {
        inactiveTeams.innerHTML = '';
    } else {
        inactiveTeams.innerHTML = '';
        inactiveTeamsList.forEach(team => {
            const teamElement = document.createElement('div');
            teamElement.className = 'team-item inactive';
            
            const nameSpan = document.createElement('span');
            nameSpan.textContent = team.team_name;
            
            const reactivateButton = document.createElement('button');
            reactivateButton.className = 'reactivate-btn';
            reactivateButton.setAttribute('data-team-name', team.team_name);
            reactivateButton.setAttribute('aria-label', 'Reactivate and join: ' + team.team_name);
            reactivateButton.textContent = 'Rejoin';
            reactivateButton.onclick = (e) => {
                e.stopPropagation();
                reactivateTeam(team.team_name);
            };
            
            teamElement.appendChild(nameSpan);
            teamElement.appendChild(reactivateButton);
            inactiveTeams.appendChild(teamElement);
        });
    }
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
        updateGameState(data.game_started);
        updateTeamsList(data.available_teams);
    },

    onTeamCreated: (data) => {
        currentTeam = data.team_name;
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
        showStatus('The host changed the game. Check the scoring rules below.', 'info');
    },

    onGameThemeChanged: (data) => {
        updateGameTheme(data.theme);
        showStatus('The host changed the game. Check the scoring rules below.', 'info');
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
initializeSocketHandlers(socket, callbacks);

// Event listeners
createTeamBtn.addEventListener('click', createTeam);
trueBtn.addEventListener('click', () => submitAnswer(true));
falseBtn.addEventListener('click', () => submitAnswer(false));

// Initial accessibility labels for participant controls.
updateQuestionAccessibilityLabel(questionItem.textContent || '');
updateAnswerAccessibilityLabels();

// Initialize all collapsible sections
document.addEventListener('DOMContentLoaded', function() {
    const collapsibleSections = document.querySelectorAll('.collapsible-section');
    
    collapsibleSections.forEach(function(section) {
        const header = section.querySelector('.collapsible-header');
        const indicator = section.querySelector('.toggle-indicator');
        const content = section.querySelector('#inactiveTeams, .hint-content');
        
        if (header && indicator && content) {
            header.addEventListener('click', function() {
                indicator.classList.toggle('collapsed');
                if (content.style.display === 'none') {
                    content.style.display = 'block';
                } else {
                    content.style.display = 'none';
                }
            });
            
            // Initialize as collapsed
            indicator.classList.add('collapsed');
        }
    });
});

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
        if (currentGameTheme === 'aqmjoe') return label;
        // The food emoji is enough, and keeps the line short on a phone
        return `${window.themeManager.getItemDisplay(item).split(' ')[0]} ${label}`;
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
