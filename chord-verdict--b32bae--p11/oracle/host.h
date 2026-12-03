/* Host interfaces for process_combo.c; firmware state machine stays upstream. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct { uint8_t row, col; } keypos_t;
typedef struct { keypos_t key; bool pressed; uint8_t type; } keyevent_t;
typedef struct { keyevent_t event; uint16_t keycode; } keyrecord_t;
enum { TICK_EVENT, KEY_EVENT, COMBO_EVENT, QK_COMBO_ON=1000, QK_COMBO_OFF, QK_COMBO_TOGGLE };
#define MAKE_KEYPOS(r,c) ((keypos_t){(r),(c)})
#define MAKE_COMBOEVENT(d) ((keyevent_t){ .pressed=(d), .type=COMBO_EVENT })
#define IS_NOEVENT(e) ((e).type==TICK_EVENT)
#define pgm_read_word(p) (*(p))
#define COMBO_TERM host_term
#define NO_ACTION_TAPPING
#define TAPPING_TERM 200
#define COMBO_ONLY_FROM_LAYER 0
extern uint16_t host_term;
uint16_t timer_read(void);
uint16_t timer_elapsed(uint16_t start);
uint16_t keymap_key_to_keycode(uint8_t layer, keypos_t pos);
void process_record(keyrecord_t *record);
void clear_weak_mods(void);
#include "process_combo.h"
uint16_t combo_count(void);
combo_t *combo_get(uint16_t index);
