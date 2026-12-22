// Words and numbers of the final leaderboard, for the player page and the dashboard.
// `scores` is the server's final_scores. Its teams come best first, and those without a place come last.

// A share of rounds such as 87.5%, or the CHSH value in classic mode
function formatScore(team, mode) {
    if (mode === 'classic') return team.chsh.toFixed(2);
    return `${Number((100 * team.scored / team.total).toFixed(1))}%`;
}

function formatPlace(place) {
    const isTeen = place % 100 >= 11 && place % 100 <= 13;
    return place + ((!isTeen && { 1: 'st', 2: 'nd', 3: 'rd' }[place % 10]) || 'th');
}

function getScoreMeaning(mode) {
    return mode === 'classic' ? 'CHSH value' : 'Share of rounds scored';
}

function getUnrankedNote(scores) {
    const names = scores.teams.filter(team => !team.place).map(team => team.team_name);
    if (names.length === 0) return '';
    const shown = names.length > 4 ? [...names.slice(0, 3), `${names.length - 3} more teams`] : names;
    const list = shown.length > 1 ? `${shown.slice(0, -1).join(', ')} and ${shown.at(-1)}` : shown[0];
    return `${list} played too few rounds to be ranked.`;
}
