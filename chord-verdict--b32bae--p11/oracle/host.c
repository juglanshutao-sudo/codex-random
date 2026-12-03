#include <stdio.h>
#include "host.h"
static uint16_t now, n;
uint16_t host_term;
static uint16_t keys[2][4];
static combo_t combos[2];
uint16_t timer_read(void) { return now+1; } /* displayed t=0 is after boot */
uint16_t timer_elapsed(uint16_t start) { return timer_read()-start; }
uint16_t combo_count(void) { return n; }
combo_t *combo_get(uint16_t i) { return &combos[i]; }
void clear_weak_mods(void) {}
uint16_t keymap_key_to_keycode(uint8_t layer, keypos_t pos) { return pos.col; }
void process_record(keyrecord_t *r) {
    printf("%u %u %u %c\n", now, r->keycode, r->event.pressed, r->event.type==COMBO_EVENT?'C':'K');
}
int main(void) {
    if (scanf("%hu %hu", &host_term, &n)!=2 || n>2) return 2;
    for (unsigned i=0; i<n; i++) {
        unsigned length;
        if (scanf("%u %hu", &length, &combos[i].keycode)!=2 || length<2 || length>3) return 2;
        combos[i].keys=keys[i];
        for (unsigned j=0;j<length;j++) if (scanf("%hu",&keys[i][j])!=1) return 2;
    }
    unsigned t,k,p;
    while (scanf("%u %u %u", &t,&k,&p)==3) {
        if (t<now || t>60000 || k>255 || p>1) return 2;
        while (now<t) { ++now; combo_task(); }
        keyrecord_t rec={.event={.key=MAKE_KEYPOS(0,k),.pressed=p,.type=KEY_EVENT},.keycode=k};
        if (process_combo(k,&rec)) process_record(&rec);
    }
    for (unsigned j=0;j<=host_term;j++) { ++now; combo_task(); }
    return 0;
}
