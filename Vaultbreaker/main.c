#include <string.h>
#include "vault.h"

int main(int argc, char *argv[]) {
    srand((unsigned int)time(NULL));

    bool hardMode = (argc == 2 && strcmp(argv[1], "hard") == 0);
    HighScoreData allTimeBest = LoadHighScore();
    char playAgain = 'y';

    printf("===================================================\n");
    printf("          VAULT BREAKER: CURSED DEPTHS             \n");
    printf("===================================================\n");
    printf(CLR_YELLOW "  ALL-TIME RECORD: %d PTS (Floor %d - %s)\n" CLR_RESET,
           allTimeBest.score, allTimeBest.floor, allTimeBest.mode);
    printf("===================================================\n");
    printf(" - [0-4] Adjacent hazards | [!] Trap | [*] Cluster Bomb\n");
    printf(" - [&] Cursed Idol (2x pts +2 tries, breaks radar/clues)\n");
    printf(" - Act under %ds per turn or lose oxygen (-1 attempt)!\n\n", TURN_TIME_LIMIT);

    while (playAgain == 'y' || playAgain == 'Y') {
        PlayerState player = {0, 1, 0, 0, hardMode};
        int attempts = hardMode ? 6 : 8;

        while (true) {
            int currentFloor = player.floor;
            if (!PlayFloor(&player, &attempts)) break;

            attempts += 2;
            printf(CLR_GREEN ">> Survival Bonus: +2 Attempts restored!\n\n" CLR_RESET);

            OpenBlackMarket(&player, &attempts);
            if (player.floor == -1) {
                printf(CLR_GREEN "=== CASHED OUT! FINAL SCORE: %d PTS ===\n" CLR_RESET, player.score);
                if (player.score > allTimeBest.score) {
                    allTimeBest.score = player.score;
                    allTimeBest.floor = currentFloor;
                    strcpy(allTimeBest.mode, hardMode ? "HARD" : "NORMAL");
                    SaveHighScore(allTimeBest);
                    printf(CLR_YELLOW ">> NEW ALL-TIME RECORD SAVED TO %s!\n" CLR_RESET, HIGHSCORE_FILE);
                }
                break;
            }
        }

        printf("\nAll-Time High Score: %d | Start a new run? (y/n): ", allTimeBest.score);
        scanf(" %c", &playAgain);
        printf("\n");
    }

    printf("Thanks for playing! All-Time Best: %d PTS\n", allTimeBest.score);
    return 0;
}
