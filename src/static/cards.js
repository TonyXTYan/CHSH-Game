// Draws the answer cards, for the player page and the scoring rules
const YES_ART = '<path d="M22 54 42 74 80 28" fill="none" stroke="currentColor" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>';
const NO_ART = '<path d="M28 28 72 72M72 28 28 72" stroke="currentColor" stroke-width="13" stroke-linecap="round"/>';
const CARD_ART = {
    Green: '<rect x="14" y="14" width="72" height="72" rx="20" fill="#1c9a55"/><path d="M34 14h32a20 20 0 0 1 20 20v8Q50 20 14 42v-8a20 20 0 0 1 20-20z" fill="#5fc98d"/>',
    Red: '<circle cx="50" cy="50" r="38" fill="#df3040"/><path d="M14 40a38 38 0 0 1 72 0Q50 20 14 40z" fill="#f47f86"/>',
    Peas: '<path d="M6 34Q50 104 94 34Q50 62 6 34Z" fill="#3f7d12"/><circle cx="30" cy="50" r="12" fill="#a4d63f"/><circle cx="50" cy="56" r="13" fill="#a4d63f"/><circle cx="70" cy="50" r="12" fill="#a4d63f"/><path d="M94 34q2-14-8-18" stroke="#3f7d12" stroke-width="5" fill="none" stroke-linecap="round"/>',
    Carrots: '<path d="M50 96Q26 60 34 36Q50 26 66 36Q74 60 50 96Z" fill="#f07c1e"/><path d="M50 96Q74 60 66 36Q58 31 52 31Q62 60 50 96Z" fill="#c95a08"/><path d="M40 52h12M46 68h10" stroke="#a84a05" stroke-width="3" stroke-linecap="round"/><path d="M50 34Q28 22 30 6Q44 10 50 26Q50 8 58 2Q64 16 52 28Q60 14 74 12Q72 28 50 34Z" fill="#3f7d12"/>',
    True: YES_ART,
    False: NO_ART,
    Choose: YES_ART,
    Skip: NO_ART
};

// Fills an element with a card's picture and name, and an optional short note such as "Your plan"
function fillCard(element, label, note = '') {
    const content = `${label}|${note}`;
    if (element.dataset.content === content) return;
    element.dataset.content = content;

    const art = document.createElement('span');
    art.className = 'card-art';
    art.setAttribute('aria-hidden', 'true');
    art.innerHTML = `<svg viewBox="0 0 100 100">${CARD_ART[label] || ''}</svg>`;
    const name = document.createElement('span');
    name.className = 'card-name';
    name.textContent = label;
    const noteLine = document.createElement('span');
    noteLine.className = 'card-note';
    noteLine.textContent = note;
    element.replaceChildren(art, name, noteLine);
}

// A small card for use inside a line of text
function createChip(label) {
    const chip = document.createElement('span');
    chip.className = 'chip';
    fillCard(chip, label);
    return chip;
}
