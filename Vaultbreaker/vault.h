#ifndef VAULT_H
#define VAULT_H

#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <time.h>

#define NUM_BOXES 20
#define GRID_COLS 10
#define MAX_TRAPS 13
#define MAX_GLITCH_PCT 45
#define TURN_TIME_LIMIT 8
#define HIGHSCORE_FILE "highscore.json"

#define COST_SHIELD 400
#define COST_EMP    300
#define COST_FLARES 350

#define CLR_RESET   "\x1b[0m"
#define CLR_RED     "\x1b[31m"
#define CLR_GREEN   "\x1b[32m"
#define CLR_YELLOW  "\x1b[33m"
#define CLR_MAGENTA "\x1b[35m"
#define CLR_CYAN    "\x1b[36m"

typedef enum {
    EMPTY,
    TREASURE,
    TRAP,
    CLUSTER_BOMB,
    CURSED_IDOL
} BoxContent;

typedef struct {
    int score;
    int floor;
    int shields;
    int emps;
    bool hardMode;
} PlayerState;

typedef struct {
    int score;
    int floor;
    char mode[16];
} HighScoreData;

static inline int GetFloorTraps(bool hardMode, int floor) {
    int traps = (hardMode ? 7 : 4) + (floor - 1);
    return (traps > MAX_TRAPS) ? MAX_TRAPS : traps;
}

static inline int GetFloorGlitch(bool hardMode, int floor) {
    int glitch = (hardMode ? 25 : 15) + (floor - 1) * 5;
    return (glitch > MAX_GLITCH_PCT) ? MAX_GLITCH_PCT : glitch;
}

static inline void ClearInputBuffer(void) {
    while (getchar() != '\n');
}

// board.c
bool IsHazard(BoxContent c);
const char* GetRadarHint(int winningNumber, int guess, int glitchChance);
int CountAdjacentTraps(const BoxContent actualBoxes[NUM_BOXES], int guess);
void PrintBoxes(const char *displayBoxes);
void SetupBoard(BoxContent actualBoxes[NUM_BOXES], char displayBoxes[NUM_BOXES], int *treasureIdx, int numTraps, int floor);
void SwapTreasureWithTrap(BoxContent actualBoxes[NUM_BOXES], int *treasureIdx, int guessedIdx);
void RelocateTreasureOnBlast(BoxContent actualBoxes[NUM_BOXES], const char displayBoxes[NUM_BOXES], int *treasureIdx);
void UseEMP(const BoxContent actualBoxes[NUM_BOXES], char displayBoxes[NUM_BOXES]);
void TriggerClusterExplosion(BoxContent actualBoxes[NUM_BOXES], char displayBoxes[NUM_BOXES], int *attempts, int *shields);
void ScrambleBoardClues(char displayBoxes[NUM_BOXES]);

// score.c
HighScoreData LoadHighScore(void);
void SaveHighScore(HighScoreData data);

// game.c
void OpenBlackMarket(PlayerState *player, int *attempts);
int PlaySuddenDeathChest(int floorScore);
bool PlayFloor(PlayerState *player, int *attempts);

#endif
