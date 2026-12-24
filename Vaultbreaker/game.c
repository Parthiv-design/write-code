#include "vault.h"

void OpenBlackMarket(PlayerState *player, int *attempts) {
    int choice = 0;
    while (true) {
        printf("===================================================\n");
        printf("           BLACK MARKET (FLOOR %d CLEARED)          \n", player->floor);
        printf("===================================================\n");
        printf("Score: %d pts | Attempts: %d | Shields: %d | EMPs: %d\n\n",
               player->score, *attempts, player->shields, player->emps);
        printf("  [1] Blast Shield (Blocks 1 trap explosion)   - %d pts\n", COST_SHIELD);
        printf("  [2] EMP Scanner  (Reveals 3 safe boxes)      - %d pts\n", COST_EMP);
        printf("  [3] Extra Flares (+2 Attempts)               - %d pts\n", COST_FLARES);
        printf("  [4] DESCEND TO FLOOR %d (Risk it all!)\n", player->floor + 1);
        printf("  [5] CASH OUT & BANK SCORE (End Run Safely)\n\n");
        printf("Choose an option (1-5): ");

        if (scanf("%d", &choice) != 1) {
            ClearInputBuffer();
            printf("\n>> Invalid input.\n\n");
            continue;
        }
        printf("\n");

        if (choice == 1 && player->score >= COST_SHIELD) {
            player->score -= COST_SHIELD;
            player->shields++;
            printf(CLR_GREEN ">> Purchased Blast Shield!\n\n" CLR_RESET);
        } else if (choice == 2 && player->score >= COST_EMP) {
            player->score -= COST_EMP;
            player->emps++;
            printf(CLR_CYAN ">> Purchased EMP Scanner!\n\n" CLR_RESET);
        } else if (choice == 3 && player->score >= COST_FLARES) {
            player->score -= COST_FLARES;
            *attempts += 2;
            printf(CLR_GREEN ">> +2 Attempts added!\n\n" CLR_RESET);
        } else if (choice == 4) {
            player->floor++;
            return;
        } else if (choice == 5) {
            player->floor = -1;
            return;
        } else {
            printf(">> Invalid option or not enough points!\n\n");
        }
    }
}

int PlaySuddenDeathChest(int floorScore) {
    int choice = 0;
    printf(CLR_MAGENTA "===================================================\n");
    printf("        SUDDEN DEATH: DOUBLE OR NOTHING!           \n");
    printf("===================================================\n" CLR_RESET);
    printf("You earned %d pts this floor! Gamble it on two chests?\n", floorScore);
    printf("  [1] LEFT CHEST  (50%% Double / 50%% Lose Half)\n");
    printf("  [2] RIGHT CHEST (50%% Double / 50%% Lose Half)\n");
    printf("  [0] WALK AWAY   (Keep your %d pts safely)\n\n", floorScore);
    printf("Decide fast: ");

    if (scanf("%d", &choice) != 1) {
        ClearInputBuffer();
        return floorScore;
    }
    printf("\n");

    if (choice != 1 && choice != 2) {
        printf(">> Played it safe! Kept %d pts.\n\n", floorScore);
        return floorScore;
    }

    int winningChest = (rand() % 2) + 1;
    if (choice == winningChest) {
        printf(CLR_GREEN ">> JACKPOT!! DOUBLED YOUR FLOOR PAYOUT TO %d PTS!!\n\n" CLR_RESET, floorScore * 2);
        return floorScore * 2;
    } else {
        printf(CLR_RED ">> MIMIC BITE!! Lost half your floor payout (%d pts left)!\n\n" CLR_RESET, floorScore / 2);
        return floorScore / 2;
    }
}

bool PlayFloor(PlayerState *player, int *attempts) {
    BoxContent actualBoxes[NUM_BOXES];
    char displayBoxes[NUM_BOXES];
    int treasureIdx;

    int numTraps = GetFloorTraps(player->hardMode, player->floor);
    int glitchChance = GetFloorGlitch(player->hardMode, player->floor);
    int floorMultiplier = 1;
    int speedBonusTotal = 0;
    int startAttempts = *attempts;

    SetupBoard(actualBoxes, displayBoxes, &treasureIdx, numTraps, player->floor);

    printf("===================================================\n");
    printf("   FLOOR %d | HAZARDS: %d/20 | FUSE LIMIT: %ds/TURN\n",
           player->floor, numTraps + (player->floor >= 2 ? 1 : 0), TURN_TIME_LIMIT);
    printf("===================================================\n\n");

    int guess;
    while (*attempts > 0) {
        PrintBoxes(displayBoxes);
        printf("Attempts: %d | Shields: %d | EMPs: %d | Pick box (0-19 or -1 EMP): ",
               *attempts, player->shields, player->emps);

        time_t turnStart = time(NULL);
        if (scanf("%d", &guess) != 1) {
            ClearInputBuffer();
            printf("\n>> Invalid input! Enter a number.\n\n");
            continue;
        }
        int elapsed = (int)(time(NULL) - turnStart);
        printf("\n");

        // Real-time Oxygen / Fuse Timer check
        if (elapsed > TURN_TIME_LIMIT) {
            (*attempts)--;
            printf(CLR_RED ">> [OXYGEN LOW] You hesitated for %ds (Limit: %ds)! -1 Attempt!\n" CLR_RESET,
                   elapsed, TURN_TIME_LIMIT);
            if (*attempts <= 0) break;
        } else if (elapsed <= 3 && guess >= 0) {
            speedBonusTotal += 100;
            printf(CLR_CYAN ">> [QUICK DRAW] %ds reaction! (+100 Speed Bonus)\n" CLR_RESET, elapsed);
        }

        if (guess == -1) {
            if (player->emps > 0) { player->emps--; UseEMP(actualBoxes, displayBoxes); }
            else printf(">> No EMPs available!\n\n");
            continue;
        }
        if (guess < 0 || guess >= NUM_BOXES || displayBoxes[guess] != '?') {
            printf(">> Invalid or already opened box!\n\n");
            continue;
        }

        if (*attempts == startAttempts && actualBoxes[guess] == TREASURE) {
            SwapTreasureWithTrap(actualBoxes, &treasureIdx, guess);
        }

        if (actualBoxes[guess] == TREASURE) {
            displayBoxes[guess] = '$';
            PrintBoxes(displayBoxes);

            int base = (*attempts) * (player->hardMode ? 250 : 150) * player->floor * floorMultiplier;
            int rawEarned = base + speedBonusTotal;
            printf(CLR_GREEN "FLOOR %d CLEARED! Treasure in box %d! (+%d pts)\n\n" CLR_RESET,
                   player->floor, guess, rawEarned);

            int finalEarned = PlaySuddenDeathChest(rawEarned);
            player->score += finalEarned;
            return true;
        } 
        else if (actualBoxes[guess] == CURSED_IDOL) {
            displayBoxes[guess] = '&';
            floorMultiplier = 2;
            *attempts += 2;
            glitchChance = 100;
            ScrambleBoardClues(displayBoxes);
            printf(CLR_MAGENTA "CURSED IDOL [&] AWAKENED! 2x Floor Score & +2 Attempts!\n" CLR_RESET);
            printf(CLR_RED ">> [CURSE] Your radar is fried (100%% glitch) & board numbers scrambled!\n\n" CLR_RESET);
        }
        else if (actualBoxes[guess] == CLUSTER_BOMB) {
            displayBoxes[guess] = '*';
            if (player->shields > 0) {
                player->shields--;
                printf(CLR_CYAN "CLANG!! Blast Shield tanked a CLUSTER BOMB in box %d!\n\n" CLR_RESET, guess);
            } else {
                *attempts -= 2;
                printf(CLR_RED "MEGA-BLAST!! CLUSTER BOMB [*] in box %d! (-2 attempts)\n" CLR_RESET, guess);
                if (*attempts > 0) {
                    TriggerClusterExplosion(actualBoxes, displayBoxes, attempts, &player->shields);
                    RelocateTreasureOnBlast(actualBoxes, displayBoxes, &treasureIdx);
                    printf(CLR_YELLOW ">> [SHOCKWAVE] Treasure shifted to a new box!\n\n" CLR_RESET);
                }
            }
        }
        else if (actualBoxes[guess] == TRAP) {
            displayBoxes[guess] = '!';
            if (player->shields > 0) {
                player->shields--;
                printf(CLR_CYAN "CLANG!! Blast Shield absorbed trap in box %d!\n\n" CLR_RESET, guess);
            } else {
                *attempts -= 2;
                printf(CLR_RED "BOOM!! Trap in box %d! (-2 attempts)\n" CLR_RESET, guess);
                if (*attempts > 0) {
                    RelocateTreasureOnBlast(actualBoxes, displayBoxes, &treasureIdx);
                    printf(CLR_YELLOW ">> [SHOCKWAVE] Treasure shifted to a new box!\n\n" CLR_RESET);
                }
            }
        } 
        else {
            int adj = CountAdjacentTraps(actualBoxes, guess);
            displayBoxes[guess] = '0' + adj;
            (*attempts)--;
            printf("Safe! Radar says: %s\n", GetRadarHint(treasureIdx, guess, glitchChance));
            printf(adj > 0 ? CLR_YELLOW ">> [ALERT] %d hazard(s) bordering box %d!\n\n" CLR_RESET
                           : ">> [CLEAR] 0 hazards bordering box %d.\n\n", adj, guess);
        }
    }

    for (int i = 0; i < NUM_BOXES; i++) {
        if (actualBoxes[i] == TREASURE) displayBoxes[i] = '$';
        else if (actualBoxes[i] == TRAP) displayBoxes[i] = '!';
        else if (actualBoxes[i] == CLUSTER_BOMB) displayBoxes[i] = '*';
        else if (actualBoxes[i] == CURSED_IDOL) displayBoxes[i] = '&';
    }
    PrintBoxes(displayBoxes);
    printf(CLR_RED "FLATLINED ON FLOOR %d! Treasure was in box %d. Lost %d pts!\n\n" CLR_RESET,
           player->floor, treasureIdx, player->score);
    return false;
}
