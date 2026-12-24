#include <string.h>
#include "vault.h"

#ifdef _WIN32
  #define EXPORT __declspec(dllexport)
#else
  #define EXPORT
#endif

#define CODE_LEN 7
#define MAX_CODE_HISTORY 512

static BoxContent actualBoxes[NUM_BOXES];
static char displayBoxes[NUM_BOXES];
static int treasureIdx = 0;
static int initialized = 0;

static char used_codes[MAX_CODE_HISTORY][CODE_LEN + 1];
static int used_code_count = 0;

EXPORT void init_rng(void) {
    if (!initialized) {
        srand((unsigned int)time(NULL));
        initialized = 1;
    }
}

EXPORT void web_generate_game_code(char out_code[8]) {
    init_rng();
    const char charset[] = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    int charset_size = (int)(sizeof(charset) - 1);
    char candidate[CODE_LEN + 1];

    while (1) {
        for (int i = 0; i < CODE_LEN; i++) {
            candidate[i] = charset[rand() % charset_size];
        }
        candidate[CODE_LEN] = '\0';

        int exists = 0;
        for (int j = 0; j < used_code_count; j++) {
            if (strcmp(used_codes[j], candidate) == 0) {
                exists = 1;
                break;
            }
        }

        if (!exists) {
            if (used_code_count < MAX_CODE_HISTORY) {
                strcpy(used_codes[used_code_count++], candidate);
            } else {
                // Recycle oldest slot if 512 rooms were created
                strcpy(used_codes[rand() % MAX_CODE_HISTORY], candidate);
            }
            strcpy(out_code, candidate);
            return;
        }
    }
}

EXPORT void web_setup_board(int floor) {
    init_rng();
    int numTraps = GetFloorTraps(false, floor);
    SetupBoard(actualBoxes, displayBoxes, &treasureIdx, numTraps, floor);
}

EXPORT int web_get_box_content(int idx) {
    if (idx < 0 || idx >= NUM_BOXES) return -1;
    return (int)actualBoxes[idx];
}

EXPORT int web_count_adj_traps(int idx) {
    return CountAdjacentTraps(actualBoxes, idx);
}

EXPORT int web_get_radar_zone(int idx) {
    int dist = abs(treasureIdx - idx);
    if (dist <= 2) return 0; // HOT
    if (dist <= 6) return 1; // WARM
    return 2;                // COLD
}

EXPORT void web_use_emp(char *py_display) {
    memcpy(displayBoxes, py_display, NUM_BOXES);
    UseEMP(actualBoxes, displayBoxes);
    memcpy(py_display, displayBoxes, NUM_BOXES);
}

EXPORT void web_relocate_on_blast(const char *py_display) {
    memcpy(displayBoxes, py_display, NUM_BOXES);
    RelocateTreasureOnBlast(actualBoxes, displayBoxes, &treasureIdx);
}

EXPORT int web_record_highscore(int score, int floor) {
    HighScoreData best = LoadHighScore();
    if (score > best.score) {
        best.score = score;
        best.floor = floor;
        strcpy(best.mode, "MULTI");
        SaveHighScore(best);
        return 1;
    }
    return 0;
}
