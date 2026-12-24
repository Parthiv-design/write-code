#include <string.h>
#include "vault.h"

HighScoreData LoadHighScore(void) {
    HighScoreData best = {0, 0, "NORMAL"};
    FILE *file = fopen(HIGHSCORE_FILE, "r");
    if (!file) {
        return best;
    }

    char line[128];
    while (fgets(line, sizeof(line), file)) {
        sscanf(line, " \"high_score\": %d,", &best.score);
        sscanf(line, " \"deepest_floor\": %d,", &best.floor);
        char parsedMode[16];
        if (sscanf(line, " \"mode\": \"%15[^\"]\"", parsedMode) == 1) {
            strncpy(best.mode, parsedMode, sizeof(best.mode) - 1);
            best.mode[sizeof(best.mode) - 1] = '\0';
        }
    }

    fclose(file);
    return best;
}

void SaveHighScore(HighScoreData data) {
    FILE *file = fopen(HIGHSCORE_FILE, "w");
    if (!file) {
        printf(CLR_RED ">> Warning: Could not save to %s\n" CLR_RESET, HIGHSCORE_FILE);
        return;
    }

    fprintf(file, "{\n");
    fprintf(file, "  \"high_score\": %d,\n", data.score);
    fprintf(file, "  \"deepest_floor\": %d,\n", data.floor);
    fprintf(file, "  \"mode\": \"%s\"\n", data.mode);
    fprintf(file, "}\n");

    fclose(file);
}
