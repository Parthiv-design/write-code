#include "vault.h"

bool IsHazard(BoxContent c) {
    return (c == TRAP || c == CLUSTER_BOMB);
}

const char* GetRadarHint(int winningNumber, int guess, int glitchChance) {
    int dist = abs(winningNumber - guess);
    if ((rand() % 100) < glitchChance) {
        int fake = rand() % 3;
        if (fake == 0) return CLR_RED "HOT! (1-2 away)" CLR_RESET;
        if (fake == 1) return CLR_YELLOW "WARM! (3-6 away)" CLR_RESET;
        return CLR_CYAN "COLD! (7+ away)" CLR_RESET;
    }

    if (dist <= 2) return CLR_RED "HOT! (1-2 away)" CLR_RESET;
    if (dist <= 6) return CLR_YELLOW "WARM! (3-6 away)" CLR_RESET;
    return CLR_CYAN "COLD! (7+ away)" CLR_RESET;
}

int CountAdjacentTraps(const BoxContent actualBoxes[NUM_BOXES], int guess) {
    int count = 0, row = guess / GRID_COLS;
    if (guess - 1 >= 0 && (guess - 1) / GRID_COLS == row && IsHazard(actualBoxes[guess - 1])) count++;
    if (guess + 1 < NUM_BOXES && (guess + 1) / GRID_COLS == row && IsHazard(actualBoxes[guess + 1])) count++;
    if (guess - GRID_COLS >= 0 && IsHazard(actualBoxes[guess - GRID_COLS])) count++;
    if (guess + GRID_COLS < NUM_BOXES && IsHazard(actualBoxes[guess + GRID_COLS])) count++;
    return count;
}

void PrintBoxes(const char *displayBoxes) {
    printf("  +---------------------------------------------------+\n");
    for (int row = 0; row < 2; row++) {
        int start = row * GRID_COLS, end = start + GRID_COLS;
        printf("  | ");
        for (int i = start; i < end; i++) {
            char c = displayBoxes[i];
            if (c == '!' || c == '*') printf(CLR_RED "[%c]" CLR_RESET "  ", c);
            else if (c == '$') printf(CLR_GREEN "[%c]" CLR_RESET "  ", c);
            else if (c == '&' || c == '#') printf(CLR_MAGENTA "[%c]" CLR_RESET "  ", c);
            else if (c >= '1' && c <= '4') printf(CLR_YELLOW "[%c]" CLR_RESET "  ", c);
            else printf("[%c]  ", c);
        }
        printf("|\n  | ");
        for (int i = start; i < end; i++) printf(" %-2d  ", i);
        printf("|\n");
        if (row == 0) printf("  |                                                   |\n");
    }
    printf("  +---------------------------------------------------+\n\n");
}

void SetupBoard(BoxContent actualBoxes[NUM_BOXES], char displayBoxes[NUM_BOXES], int *treasureIdx, int numTraps, int floor) {
    for (int i = 0; i < NUM_BOXES; i++) {
        actualBoxes[i] = EMPTY;
        displayBoxes[i] = '?';
    }

    *treasureIdx = rand() % NUM_BOXES;
    actualBoxes[*treasureIdx] = TREASURE;

    // Place 1 Cursed Idol per floor
    int idolIdx;
    do { idolIdx = rand() % NUM_BOXES; } while (actualBoxes[idolIdx] != EMPTY);
    actualBoxes[idolIdx] = CURSED_IDOL;

    // Place 1 Cluster Bomb on Floor 2+
    if (floor >= 2) {
        int clusterIdx;
        do { clusterIdx = rand() % NUM_BOXES; } while (actualBoxes[clusterIdx] != EMPTY);
        actualBoxes[clusterIdx] = CLUSTER_BOMB;
    }

    int placed = 0;
    while (placed < numTraps) {
        int idx = rand() % NUM_BOXES;
        if (actualBoxes[idx] == EMPTY) {
            actualBoxes[idx] = TRAP;
            placed++;
        }
    }
}

void SwapTreasureWithTrap(BoxContent actualBoxes[NUM_BOXES], int *treasureIdx, int guessedIdx) {
    int traps[NUM_BOXES], count = 0;
    for (int i = 0; i < NUM_BOXES; i++) {
        if (actualBoxes[i] == TRAP) traps[count++] = i;
    }
    if (count > 0) {
        int chosen = traps[rand() % count];
        actualBoxes[guessedIdx] = TRAP;
        actualBoxes[chosen] = TREASURE;
        *treasureIdx = chosen;
    }
}

void RelocateTreasureOnBlast(BoxContent actualBoxes[NUM_BOXES], const char displayBoxes[NUM_BOXES], int *treasureIdx) {
    int candidates[NUM_BOXES], count = 0;
    for (int i = 0; i < NUM_BOXES; i++) {
        if (displayBoxes[i] == '?' && actualBoxes[i] == EMPTY) candidates[count++] = i;
    }
    if (count > 0) {
        actualBoxes[*treasureIdx] = EMPTY;
        int newIdx = candidates[rand() % count];
        actualBoxes[newIdx] = TREASURE;
        *treasureIdx = newIdx;
    }
}

void UseEMP(const BoxContent actualBoxes[NUM_BOXES], char displayBoxes[NUM_BOXES]) {
    int hidden[NUM_BOXES], count = 0;
    for (int i = 0; i < NUM_BOXES; i++) {
        if (displayBoxes[i] == '?' && actualBoxes[i] == EMPTY) hidden[count++] = i;
    }

    int toReveal = (count < 3) ? count : 3;
    if (toReveal == 0) {
        printf(">> EMP failed: No unopened empty boxes left!\n\n");
        return;
    }

    printf(CLR_CYAN ">> [EMP DETONATED] Scanning safe pockets...\n" CLR_RESET);
    for (int r = 0; r < toReveal; r++) {
        int pick = rand() % count;
        int box = hidden[pick];
        int adj = CountAdjacentTraps(actualBoxes, box);
        displayBoxes[box] = '0' + adj;
        printf("   -> Box %d cleared! (%d adjacent hazards)\n", box, adj);
        hidden[pick] = hidden[--count];
    }
    printf("\n");
}

void TriggerClusterExplosion(BoxContent actualBoxes[NUM_BOXES], char displayBoxes[NUM_BOXES], int *attempts, int *shields) {
    int unopened[NUM_BOXES], count = 0;
    for (int i = 0; i < NUM_BOXES; i++) {
        if (displayBoxes[i] == '?' && actualBoxes[i] != TREASURE) unopened[count++] = i;
    }

    int blasts = (count < 2) ? count : 2;
    printf(CLR_RED ">> [CHAIN REACTION] Shrapnel tears open %d nearby boxes!\n" CLR_RESET, blasts);

    for (int b = 0; b < blasts; b++) {
        int pick = rand() % count;
        int box = unopened[pick];
        unopened[pick] = unopened[--count];

        if (IsHazard(actualBoxes[box])) {
            displayBoxes[box] = '!';
            if (*shields > 0) {
                (*shields)--;
                printf(CLR_CYAN "   -> Box %d had a secondary trap, absorbed by Blast Shield!\n" CLR_RESET, box);
            } else {
                (*attempts)--;
                printf(CLR_RED "   -> Box %d detonated a SECONDARY TRAP! (-1 extra attempt!)\n" CLR_RESET, box);
            }
        } else {
            displayBoxes[box] = '#';
            printf("   -> Box %d obliterated! Clue destroyed [#].\n", box);
        }
    }
    printf("\n");
}

void ScrambleBoardClues(char displayBoxes[NUM_BOXES]) {
    for (int i = 0; i < NUM_BOXES; i++) {
        if (displayBoxes[i] >= '0' && displayBoxes[i] <= '4') {
            displayBoxes[i] = '#';
        }
    }
}
