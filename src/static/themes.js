// Theme System for CHSH Game
// This file contains all theme definitions and utilities

const THEMES = {
    classic: {
        name: 'Classic',
        description: 'Traditional ABXY notation',
        items: {
            A: 'A',
            B: 'B', 
            X: 'X',
            Y: 'Y'
        },
        questionBoxColors: {
            1: '#e3f2fd', // Light blue (original)
            2: '#e3f2fd', // Light blue (original)
            default: '#f5f5f5' // Gray when not in team
        },
        questionTextColor: '#1565c0',
        gameRules: {
            classic: {
                title: 'Game Rules',
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Discuss and agree on a shared strategy before the game starts.</li>
                        <li><strong>Do not</strong> communicate during the game.</li>
                        <li>Watch the dashboard to see your teams' progress.</li>
                        <li>Focus on <strong>consistency</strong> rather than <strong>randomness</strong>.</li>
                        <li>Keep this tab open to stay connected.</li>
                    </ul>
                `
            },
            simplified: {
                title: 'Game Rules', 
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Discuss and agree on a shared strategy before the game starts.</li>
                        <li><strong>Do not</strong> communicate during the game.</li>
                        <li>Watch the dashboard to see your teams' progress.</li>
                        <li>Player 1 will only receive A or B questions.</li>
                        <li>Player 2 will only receive X or Y questions.</li>
                        <li>Focus on <strong>consistency</strong> and <strong>coordination</strong>.</li>
                        <li>Keep this tab open to stay connected.</li>
                    </ul>
                `
            }
        },
        winningConditions: {
            classic: {
                title: 'Winning Conditions',
                content: `
                    <div style="margin-bottom: 15px;">
                        <strong>🎯 Best Balanced ⏐⟨Tr⟩⏐ (Consistency):</strong>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>If you and your partner are asked the <strong>same question</strong> (A/A, B/B, X/X, or Y/Y), aim to give the <strong>same answer</strong> (True/True or False/False).</li>
                            <li>To achieve balance, your answers should be  <strong>50% True</strong> and <strong>50% False</strong>.</li>
                            <li>The score is computed as:
                                <ul style="margin: 5px 0; padding-left: 20px;">
                                    <li><strong>⟨Tr⟩ = Trace / 4</strong>: ±1 if teammates always agree, 0 if always disagree.</li>
                                    <li><strong>Balance</strong> = 1 if your answers are evenly split between True and False, 0 if always the same.</li>
                                    <li><strong>Final score</strong>:  
                                        <code>Balanced |⟨Tr⟩| = 0.5 × (Balance + |⟨Tr⟩|)</code>
                                    </li>
                                </ul>
                            </li>
                        </ul>
                    </div>
                    <div>
                        <strong>🏆 Best CHSH (Correlation):</strong>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>If one of you receives <strong>B</strong> and the other <strong>Y</strong>, you should try to give <strong>different answers</strong> (one True, one False).</li>
                            <li>For all other question combinations, you should give the <strong>same answer</strong> as much as possible.</li>
                            <li>The maximum possible value for CHSH is 4</li>
                        </ul>
                    </div>
                `
            },
            simplified: {
                title: 'Winning Conditions',
                content: `
                    <div>
                        <strong>🏆 Best Success Rate:</strong>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>When Player 1 gets <strong>B</strong> and Player 2 gets <strong>Y</strong>, you should give <strong>different answers</strong> (one True, one False).</li>
                            <li>For all other combinations (A-X, A-Y, B-X), you should give the <strong>same answer</strong> as much as possible.</li>
                            <li>Success rate is calculated as the percentage of rounds where you follow the optimal strategy.</li>
                            <li>Aim for the highest success rate possible!</li>
                        </ul>
                    </div>
                `
            }
        }
    },
    
    food: {
        name: 'Food Ingredients',
        description: 'Cooking-themed ingredients',
        items: {
            A: '🍞 Bread',
            B: '🥟 Dumplings',
            X: '🥬 Lettuce', 
            Y: '🍫 Chocolate'
        },
        questionBoxColors: {
            1: '#f3e5f5', // Light purple for player 1
            2: '#fff9c4', // Light yellow for player 2
            default: '#f5f5f5' // Gray when not in team
        },
        questionTextColor: '#4a148c', // Purple text
        gameRules: {
            classic: {
                title: 'Cooking Rules',
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Plan your cooking strategy with your partner before starting!</li>
                        <li><strong>No</strong> talking during cooking time.</li>
                        <li>Watch the dashboard to see how all chefs are doing.</li>
                        <li>Focus on <strong>consistent recipes</strong> rather than <strong>random cooking</strong>.</li>
                        <li>Keep your kitchen (browser) open to stay connected!</li>
                    </ul>
                `
            },
            simplified: {
                title: 'Cooking Rules',
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Plan your cooking strategy with your partner before starting!</li>
                        <li><strong>No</strong> talking during cooking time.</li>
                        <li>Watch the dashboard to see how all chefs are doing.</li>
                        <li>Chef 1 specializes in: 🍞 Bread and 🥟 Dumplings</li>
                        <li>Chef 2 specializes in: 🥬 Lettuce and 🍫 Chocolate</li>
                        <li>Focus on <strong>consistent recipes</strong> and <strong>teamwork</strong>.</li>
                        <li>Keep your kitchen (browser) open to stay connected!</li>
                    </ul>
                `
            }
        },
        winningConditions: {
            classic: {
                title: 'Recipe Success',
                content: `
                    <div style="margin-bottom: 15px;">
                        <strong>🎯 Best Balanced Recipe (Consistency):</strong>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>When you both get the <strong>same ingredient</strong> (🍞🍞, 🥟🥟, 🥬🥬, or 🍫🍫), try to make the <strong>same choice</strong> (both Choose/both Skip).</li>
                            <li>For balance, your choices should be <strong>50% Choose</strong> and <strong>50% Skip</strong>.</li>
                            <li>Recipe scoring:
                                <ul style="margin: 5px 0; padding-left: 20px;">
                                    <li><strong>Agreement Score</strong>: +1 when both chefs agree, -1 when you disagree</li>
                                    <li><strong>Balance Score</strong>: 1 if choices are evenly split, 0 if always the same</li>
                                    <li><strong>Final Recipe Score</strong>: Average of Agreement and Balance</li>
                                </ul>
                            </li>
                        </ul>
                    </div>
                    <div>
                        <strong>🏆 Best Flavor Harmony (Coordination):</strong>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>When one chef gets <strong>🥟 Dumplings</strong> and the other gets <strong>🍫 Chocolate</strong>, try to give <strong>different opinions</strong> (one Choose, one Skip).</li>
                            <li>For all other ingredient pairs, try to give the <strong>same opinion</strong>.</li>
                            <li>Perfect harmony creates the best dishes!</li>
                        </ul>
                    </div>
                `
            },
            simplified: {
                title: 'Recipe Success',
                content: `
                    <div>
                        <strong>🏆 Best Recipe Success Rate:</strong>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>When Chef 1 gets <strong>🥟 Dumplings</strong> and Chef 2 gets <strong>🍫 Chocolate</strong>, give <strong>different opinions</strong> (one Choose, one Skip).</li>
                            <li>For other combinations (🍞-🥬, 🍞-🍫, 🥟-🥬), give the <strong>same opinion</strong>.</li>
                            <li>Success rate shows how often you follow the perfect recipe!</li>
                            <li>Aim to be the top chef team!</li>
                        </ul>
                    </div>
                `
            }
        }
    },
    aqmjoe: {
        name: 'AQM Joe',
        description: 'Color and Food semantics with AQM Joe policy',
        items: {
            A: 'Favourite Color?',
            B: 'Favourite Color?',
            X: 'Favourite Food?',
            Y: 'Favourite Food?'
        },
        questionBoxColors: {
            1: '#e8f5e9', // Light green
            2: '#fffde7', // Light yellow
            default: '#f5f5f5'
        },
        questionTextColor: '#1b5e20',
        gameRules: {
            classic: {
                title: 'Game Rules',
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Both players may be asked about Color (A/B) or Food (X/Y).</li>
                        <li>Follow classic correlation rules; AQM Joe changes labels only.</li>
                    </ul>
                `
            },
            simplified: {
                title: 'Game Rules',
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Player 1 receives Color (A/B); Player 2 receives Food (X/Y).</li>
                        <li>Success-rate scoring with existing simplified rules.</li>
                    </ul>
                `
            },
            aqmjoe: {
                title: 'Game Rules',
                content: `
                    <ul style="margin: 0; padding-left: 20px;">
                        <li>Agree with your partner what you will each answer before the game starts.</li>
                        <li><strong>Do not</strong> communicate during the game.</li>
                        <li>Each round, you are each asked for a color or a food. You may get different questions.</li>
                        <li>Give the answer you planned, not your real favourite.</li>
                        <li>Keep this tab open to stay connected.</li>
                    </ul>
                `
            }
        },
        winningConditions: {
            classic: {
                title: 'Winning Conditions',
                content: `
                    <div>
                        Use classic correlation metrics; labels reflect Color/Food semantics.
                    </div>
                `
            },
            simplified: {
                title: 'Winning Conditions',
                content: `
                    <div>
                        Use success rate: B+Y should differ; others match.
                    </div>
                `
            },
            aqmjoe: {
                title: 'Winning Conditions',
                content: `
                    <div>
                        <ul style="margin: 5px 0; padding-left: 20px;">
                            <li>The team with the highest success rate wins.</li>
                            <li>One color, one food: Green goes with Peas, and Red goes with Carrots.</li>
                            <li>Both food: you must not both say Peas.</li>
                            <li>Both color: any answers count as a success.</li>
                        </ul>
                    </div>
                `
            }
        }
    }
};

// Theme utility functions
class ThemeManager {
    constructor() {
        this.currentTheme = 'aqmjoe';
        this.currentMode = 'aqmjoe';
    }
    
    setTheme(themeName) {
        if (THEMES[themeName]) {
            this.currentTheme = themeName;
            this.applyTheme();
        }
    }
    
    setMode(mode) {
        this.currentMode = mode;
        this.applyTheme();
    }
    
    getTheme() {
        return THEMES[this.currentTheme];
    }
    
    getItemDisplay(item) {
        const theme = this.getTheme();
        return theme.items[item] || item;
    }
    
    // Short scoring guide for the current theme and mode, shown to players and on the dashboard.
    // `role` says which questions to expect, and `goal` how to win. Without a player number it describes both players.
    getGuide(playerNumber) {
        if (this.currentTheme === 'aqmjoe') {
            return {
                role: 'Each round, you are each asked for a color or a food. You may get different questions.',
                goal: 'The team that scores in the highest share of rounds wins.',
                answerTip: 'Follow your plan, not your real taste.',
                rules: [
                    { key: 'mixed', pair: 'Color + Food', score: 'Green with Peas, or Red with Carrots' },
                    { key: 'food', pair: 'Food + Food', score: 'Not both Peas' },
                    { key: 'color', pair: 'Color + Color', score: 'Any answers' }
                ]
            };
        }

        const isFood = this.currentTheme === 'food';
        const [a, b, x, y] = isFood ? ['🍞', '🥟', '🥬', '🍫'] : ['A', 'B', 'X', 'Y'];
        const { trueLabel, falseLabel } = this.getAnswerLabels();
        const rules = [
            { key: 'differ', pair: `${b} + ${y}`, score: `Different answers: one ${trueLabel}, one ${falseLabel}` },
            { key: 'same', pair: 'Any other pair', score: 'Same answer' }
        ];

        let role;
        let goal = 'The team that scores in the highest share of rounds wins.';
        if (this.currentMode === 'classic') {
            role = `Each round, you each get ${a}, ${b}, ${x} or ${y}. You may get different ones.`;
            goal = 'Two prizes: 🏆 for the best scoring, and 🎯 for matching and balancing your answers when you both get the same question.';
            rules.push({ key: 'balance', pair: 'Over the game', score: `Say ${trueLabel} about half the time` });
        } else if (playerNumber) {
            const [mine, partners] = playerNumber === 1 ? [[a, b], [x, y]] : [[x, y], [a, b]];
            role = `You get ${mine.join(' or ')}. Your partner gets ${partners.join(' or ')}.`;
        } else {
            role = `Player 1 gets ${a} or ${b}. Player 2 gets ${x} or ${y}.`;
        }
        return { role, goal, answerTip: 'Give the answer you planned.', rules };
    }

    // Which rule of getGuide() decides a round, and whether the answers met it
    judgeRound(p1Item, p2Item, p1Answer, p2Answer) {
        if (this.currentTheme === 'aqmjoe') {
            const foodCount = [p1Item, p2Item].filter(item => item === 'X' || item === 'Y').length;
            if (foodCount === 2) {
                return { key: 'food', success: !(p1Answer && p2Answer) };
            }
            return foodCount === 1
                ? { key: 'mixed', success: p1Answer === p2Answer }
                : { key: 'color', success: true };
        }
        const shouldDiffer = [p1Item, p2Item].sort().join('') === 'BY';
        return {
            key: shouldDiffer ? 'differ' : 'same',
            success: (p1Answer !== p2Answer) === shouldDiffer
        };
    }

    // Fills a table body with the scoring rules, for the player page and the dashboard
    renderGuideRules(tableBody, guide, missedKey = null) {
        tableBody.replaceChildren(...guide.rules.map(rule => {
            const row = document.createElement('tr');
            row.classList.toggle('missed', rule.key === missedKey);
            const pair = document.createElement('th');
            pair.scope = 'row';
            pair.textContent = rule.pair;
            const score = document.createElement('td');
            score.textContent = rule.score;
            row.append(pair, score);
            return row;
        }));
    }

    getQuestionBoxColor(playerNumber) {
        const theme = this.getTheme();
        if (playerNumber) {
            return theme.questionBoxColors[playerNumber] || theme.questionBoxColors.default;
        }
        return theme.questionBoxColors.default;
    }
    
    getQuestionTextColor() {
        const theme = this.getTheme();
        return theme.questionTextColor || '#1565c0';
    }
    
    getAnswerLabels(item) {
        // Returns { trueLabel, falseLabel } according to current theme and item
        if (this.currentTheme === 'aqmjoe') {
            if (item === 'A' || item === 'B') {
                return { trueLabel: 'Green', falseLabel: 'Red' };
            } else if (item === 'X' || item === 'Y') {
                return { trueLabel: 'Peas', falseLabel: 'Carrots' };
            }
        }
        if (this.currentTheme === 'food') {
            return { trueLabel: 'Choose', falseLabel: 'Skip' };
        }
        return { trueLabel: 'True', falseLabel: 'False' };
    }
    
    applyTheme() {
        // Update game rules and winning conditions (doesn't need player data)
        this.updateGameRulesAndConditions();
        
        // Note: Question box styling and player responsibility messages are handled
        // by the app.js functions that have access to the proper player data
    }
    
    updateGameRulesAndConditions() {
        const theme = this.getTheme();
        
        // Update game rules
        const gameRulesTitle = document.getElementById('game-rules-title');
        const gameRulesContent = document.getElementById('game-rules-content');
        
        if (gameRulesTitle && gameRulesContent && theme.gameRules[this.currentMode]) {
            gameRulesTitle.textContent = theme.gameRules[this.currentMode].title;
            gameRulesContent.innerHTML = theme.gameRules[this.currentMode].content;
        }
        
        // Update winning conditions
        const winningTitle = document.getElementById('winning-conditions-title');
        const winningContent = document.getElementById('winning-conditions-content');
        
        if (winningTitle && winningContent && theme.winningConditions[this.currentMode]) {
            winningTitle.textContent = theme.winningConditions[this.currentMode].title;
            winningContent.innerHTML = theme.winningConditions[this.currentMode].content;
        }
    }
    
    // Get all available themes for selector
    getAvailableThemes() {
        return Object.keys(THEMES).map(key => ({
            key,
            name: THEMES[key].name,
            description: THEMES[key].description
        }));
    }
}

// Global theme manager instance
window.themeManager = new ThemeManager();
