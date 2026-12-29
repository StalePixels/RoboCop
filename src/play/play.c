/* A scene from its start to its end: the passes, the marks of the map, the
 * clock, and what the picture shows between two passes. */
#include "play.h"
#include "mem/mem.h"
#include "front/text.h"

#define SCENERY(fn) sp_far16(fn, SP_BANK16(BANK_SCENERY))
#define FRONT(fn)   sp_far16(fn, SP_BANK16(BANK_FRONT))

#define PASS_STEPS 3

#define TILE_LIFT 0x4A
#define CAGE_RECORD 0x5C        /* people's record of the lift's cage */

#define CLOCKS  0x84AA          /* minutes and tens of seconds, for each scene */
#define TYPES_BURST_PLAY 0x71DA
#define TYPES_BURST_HOSTAGE 0x71D4
#define TYPES_BURST_B 0x8421

uint8_t pass_no;
uint8_t play_end;
uint16_t arrest_text;
static uint16_t text_now;       /* the one that is on the screen */
uint8_t near_end;
int8_t near_sum;
uint8_t home_right;
uint8_t map_fill;
uint8_t lift_cage;
int16_t lift_x;
uint16_t map_start;
uint16_t people_next;

/* The descriptor of each scene in the original's memory. Scene 3 has none. */
static const uint16_t descriptors[9] = {
    0x750D, 0x7483, 0x7AA6, 0, 0x7287, 0x7122, 0x7ADC, 0x74EC, 0x7462
};

/* Scenes that begin with 50 rounds and full energy. */
static const uint8_t starts_new[9] = { 1, 0, 1, 1, 1, 0, 0, 1, 0 };

int16_t goal_x, goal_y;         /* where the view is at the end of the pass */

static uint8_t lost_before;     /* the last scene was lost: begin it new */

uint8_t orig_byte(uint16_t address)
{
    return *orig_at(address);
}

uint16_t cell_under(void)
{
    uint8_t row = (uint8_t)(view_y >> 4) + ((((robo.y >> 1) + 1) >> 3) & 0x0F) - 1;

    return (uint16_t)row * map_w + (uint8_t)(view_x >> 4) + 6;
}

/* --- the marks of the map --------------------------------------------------*/

static void cage_look(uint8_t right)
{
    uint16_t at = cell_under(), step = right ? 1 : 0xFFFF;
    uint8_t n = 12;

    lift_cage = 0;
    do {
        if (map_cells[at] == TILE_LIFT) {
            lift_cage = 1;
            lift_x = (int16_t)(at % map_w) << 4;
            return;
        }
        at += step;
    } while (--n);
}

/* A cell that came into view. col and row are of the map. */
static void mark(int16_t col, int16_t row)
{
    uint8_t *cell, m;

    if (col < 0 || col >= map_w || row < 0 || row >= map_h)
        return;
    cell = &map_cells[(uint16_t)row * map_w + (uint16_t)col];
    m = *cell;
    /* An item to the right of the cell starts the count of passes again, and with
     * it everything that goes by even passes. */
    if (col + 1 < map_w && cell[1] >= 0x5D)
        pass_no = 7;
    if (m >= 0x10)
        return;
    if (m == 1 && robo.y >= 0x40)
        return;
    if (m > 1 && m < 7 && (uint8_t)(robo.y - 0x40) >= 0x40)
        return;
    if (m < 7) {
        *cell = map_blank;
        people_group();
    } else if (m < 9)
        cage_look(m == 8);
    else if (m < 11)
        robo.no_left = m == 9;
    else if (m < 13)
        robo.no_right = m == 11;
    else if (m < 15)
        robo.rise = m == 13;
    else if (scene != 6 || robo.y < 0x40) {
        near_end = 1;
        near_sum = 0;
    }
}

/* The original draws a new column or row in eight parts, one for each pass,
 * and a mark acts when its part is drawn. */
static void marks_side(int16_t y)
{
    int16_t col = view_x >> 4, row = y >> 4;
    uint8_t part = ((uint8_t)view_x & 15) >> 1, n, down = (uint8_t)y & 15;

    if (robo.dx > 0) {
        if (!part && map_h != 8) {      /* a new column: the ends of the rows */
            mark(col + 13 - down, row - 1);
            if (down)
                mark(col + 13, row + 9);
        }
        if (part && part < 6)
            mark(col + 14, row + part - 1);
        else if (part) {
            n = part == 6 ? 5 : 7;
            mark(col + 14, row + n);
            mark(col + 14, row + n + 1);
        }
    } else if (robo.dx < 0) {
        if (part == 7 && map_h != 8) {
            if (down != 14)
                mark(col, row - 1);
            if (down)
                mark(col + 14 - down, row + 9);
        }
        if (part < 5)
            mark(col - 1, row + part);
        else if (part < 7) {
            n = part == 5 ? 5 : 7;
            mark(col - 1, row + n);
            mark(col - 1, row + n + 1);
        }
    }
}

static void marks_rise(int16_t x)
{
    int16_t col = x >> 4, row = view_y >> 4;
    uint8_t part = ((uint8_t)x & 15) >> 1, n = (uint8_t)view_y & 15;

    if (!robo.dy)
        return;
    if (robo.dy > 0 && n) {
        mark(col + 14 - n, row + 9);
        mark(col + 15 - n, row + 9);
    } else if (robo.dy < 0 && n != 14) {
        mark(col + 12 - n, row - 1);
        mark(col + 13 - n, row - 1);
    } else {
        /* The view is one tile further: the corners, by the part of the column
         * that is drawn. */
        if (part >= 6)
            ++part;
        if (part != 8)
            mark(col - 1, robo.dy > 0 ? row + 8 : row + part);
        else
            part = 9;
        if (part)
            mark(col + 14, robo.dy > 0 ? row + part - 1 : row);
    }
}

/* On the stairs up to the left the step up or down comes before the one to the
 * side. Everywhere else it comes after. */
static void marks_follow(void)
{
    if ((robo.dx < 0 && robo.dy < 0) || (robo.dx > 0 && robo.dy > 0)) {
        marks_rise(view_x - robo.dx);
        marks_side(view_y);
    } else {
        marks_side(view_y - robo.dy);
        marks_rise(view_x);
    }
}

/* --- the clock -------------------------------------------------------------*/

static void clock_run(void)
{
    if (clock_part >= PASS_STEPS) {
        clock_part -= PASS_STEPS;
        return;
    }
    clock_part += 50 - PASS_STEPS;
    if (clock_sec)
        --clock_sec;
    else if (clock_min) {
        --clock_min;
        clock_sec = 59;
    } else {
        clock_part = 127;
        panel_dirty |= PANEL_TIMEUP;
        robo_hit(131);
        return;
    }
    panel_dirty |= PANEL_CLOCK;
}

/* --- the picture -----------------------------------------------------------*/

static uint8_t robo_was_y;
static bullet_t shots_was[SHOTS], theirs_was[THEIRS];

static thing_t *next;

static void thing(uint8_t pic, uint8_t flip, int16_t x, int16_t y)
{
    if (thing_count == THINGS)
        return;
    next->pic = pic;
    next->flags = flip ? THING_FLIP : 0;
    next->x = x;
    next->y = y;
    ++next;
    ++thing_count;
}

/* A third or two of the way, or all of it. */
static int16_t between(int16_t was, int16_t now, uint8_t part)
{
    int16_t d = now - was;

    if (part == PASS_STEPS || d > 40 || d < -40)
        return now;
    return was + d * part / PASS_STEPS;
}

static int16_t units_of(uint8_t x)
{
    return x >= 0xC0 ? (int16_t)x - 256 : (int16_t)x;
}

static void bullet_thing(const bullet_t *b, const bullet_t *was, uint8_t part)
{
    uint8_t d = b->dir, pic;
    int16_t x, y;

    if (d == SHOT_NONE || d == SHOT_PUNCH)
        return;
    x = (int16_t)b->x - 8;
    y = b->y;
    if (d == SHOT_BURST || (d & SHOT_NEW)) {
        thing(PIC_SHOT + 4, 0, x, y - 2);
        return;
    }
    if (was->dir != SHOT_NONE) {
        x = between((int16_t)was->x - 8, x, part);
        y = between(was->y, y, part);
    }
    if (d == SHOT_BEAM) {
        thing(PIC_SHOT + 5, 0, x, y - 6);
        return;
    }
    pic = (d & 6) >> 1;
    thing(PIC_SHOT + pic, 0, x, y);
}

static void person_thing(const person_t *p, uint8_t record, int16_t x, int16_t y)
{
    uint8_t flip = record & LEFT, units = (uint8_t)(p->x & 3);

    record &= 0x7F;
    if (record < 0x44) {
        thing(PIC_PEOPLE + (record & 0x7C), flip, x, y);
        return;
    }
    /* Four pictures: the units choose one, and it stands on whole bytes. */
    record = ((record & 0x7F) + units) & 0x7F;
    if (flip)
        record ^= 3;
    if (record < 104)
        thing(PIC_PEOPLE + record, flip, (x & ~7) + (flip ? 6 : 0), y);
}

static void picture(uint8_t part)
{
    const person_t *p;
    int16_t x, y;
    uint8_t n, flip, body;

    thing_count = 0;
    next = things;
    for (n = THEIRS; n--;)
        bullet_thing(&theirs[n], &theirs_was[n], part);
    for (n = SHOTS; n--;)
        bullet_thing(&shots[n], &shots_was[n], part);
    if (beam_col < 0x1E)
        thing(PIC_SHOT + 5, 0, (int16_t)((uint16_t)beam_col << 3) - 8, (int16_t)beam_y - 0x24);
    if (lift_cage) {
        x = lift_x - view_x;
        if (x > -40 && x < PLAY_W + 24) {
            thing((uint8_t)(PIC_PEOPLE + CAGE_RECORD), 0, x + 16, robo.y);
            thing((uint8_t)(PIC_PEOPLE + CAGE_RECORD), 1, x + 14, robo.y);
        }
    }
    for (n = PEOPLE; n--;) {
        p = &people[n];
        if (p->body == 0xFF || (p->act == P_VANISH && (pass_no & 1))
            || (p->act == P_DROP && !(pass_no & 8)))
            continue;
        x = (units_of(p->x) << 1) - 16;
        y = p->y;
        if (!p->fresh) {
            x = between((units_of(p->was_x) << 1) - 16, x, part);
            y = between(p->was_y, y, part);
        }
        person_thing(p, p->legs, x, y);
        person_thing(p, p->body, x, y);
    }
    if (robo.weapon != 5) {
        y = between(robo_was_y, robo.y, part);
        flip = robo.legs & LEFT;
        n = robo.legs & 0x7F;
        body = robo.body;
        if (!robo.weapon && (body & 0x7F) < 5)
            body = (robo.legs & LEFT) | 6;
        if (n == 0x18)
            y += 2;
        thing(PIC_LEGS + n, flip, flip ? 118 : 104, y - (n == 0x18 ? 2 : 0));
        y -= orig_byte(0x9CF2 + ((uint16_t)n << 2));
        if (robo.weapon == 4)
            thing(PIC_PEOPLE + 0x60 + (robo.body & 0x7F), robo.body & LEFT, (robo.body & LEFT) ? 118 : 104, y);
        thing(PIC_BODY + (body & 0x7F), body & LEFT, flip ? 118 : 104, y);
    }
}

/* The text of scene 5: 8 passes on, 8 passes off. */
static void text_blink(void)
{
    uint16_t want = (pass_no & 8) ? arrest_text : 0;

    if (want == text_now)
        return;
    if (text_now)
        text_clear(text_now, 2, 4);
    if (want)
        text_show(want, 2, 4);
    text_now = want;
}

/* --- a pass ----------------------------------------------------------------*/

static void hand_find(void)
{
    uint8_t n = robo.legs & 0x7F;

    robo.hand = robo.y + (n == 0x18 ? 2 : 0) - orig_byte(0x9CF2 + ((uint16_t)n << 2));
}

static void end_look(void)
{
    uint8_t n;

    if (!near_end)
        return;
    for (n = 0; n != PEOPLE; ++n)
        if (people[n].body != 0xFF)
            break;
    if (n == PEOPLE) {
        if (!near_sum) {
            near_end = 0;
            robo.weapon = 0;
            robo.wait = 0x37;
            robo.state = ST_LEAVE;
            robo.body = 8;
            robo.legs = 0x19;
            return;
        }
        if (robo.state == ST_FREE)
            robo.state = ST_HOME;
        home_right = near_sum < 0;
    }
    near_sum += robo.dx;
}

static void pass_run(void)
{
    uint8_t keys = keys_read(), n;

    if (keys & KEY_HOLD) {
        rnd_wait_key();
        keys = keys_read();
    }
    for (n = 0; n != SHOTS; ++n) {
        if (shots[n].dir == SHOT_BURST)
            shots[n].dir = SHOT_NONE;   /* it was in one picture */
        else if (shots[n].dir < SHOT_BEAM)
            shots[n].dir &= 0x7F;       /* no longer at the gun */
        shots_was[n] = shots[n];
    }
    for (n = 0; n != THEIRS; ++n) {
        if (theirs[n].dir == SHOT_BURST)
            theirs[n].dir = SHOT_NONE;
        theirs_was[n] = theirs[n];
    }
    for (n = 0; n != PEOPLE; ++n)
        people[n].fresh = 0;
    robo_was_y = robo.y;

    clock_run();
    if (robo.weapon == 5) {
        robo.dx = robo.dy = 0;
        if (robo.state == ST_HIT)       /* the time is over */
            play_end = END_LOST;
        hostage_sight(keys);
    } else
        robo_keys(keys);
    goal_x += robo.dx;
    goal_y += robo.dy;
    view_x = goal_x;
    view_y = goal_y;
    marks_follow();                     /* new people move in this pass already */
    robo_fire(keys);
    shots_move();
    hand_find();
    people_move();
    end_look();
    theirs_move();
    ++pass_no;
}

/* --- the scene -------------------------------------------------------------*/

static void scene_begin(void)
{
    const uint8_t *d = orig_at(descriptors[scene]);
    uint16_t view, n, cells;
    uint8_t row, col, t;

    map_fill = d[0];
    map_blank = d[1];
    view = d[2] | ((uint16_t)d[3] << 8);
    map_w = d[4];
    map_h = d[5];
    map_start = descriptors[scene] + 6;
    cells = (uint16_t)map_w * map_h;
    people_next = map_start + cells;
    for (n = 0; n != cells; ++n)
        map_cells[n] = d[6 + n];
    for (row = 0; row != 4; ++row)
        map_changed[row] = 0xFFFF;

    /* The original's view starts one row above and one tile before ours. */
    n = view + map_w - map_start + 1;
    view_y = (int16_t)(n / map_w) << 4;
    view_x = (int16_t)(n % map_w) << 4;

    robo.state = ST_FREE;
    robo.moving = ST_FREE;
    robo.body = robo.legs = 0;
    robo.y = 0x7E;
    robo.wait = 1;
    robo.held = robo.burst = robo.count = 0;
    robo.dx = robo.dy = 0;
    robo.no_left = robo.no_right = 0;
    robo.rise = 0;
    robo.lift = 0;
    arrest_text = scene == 5 ? TEXT_ARREST : 0;
    text_now = 0;
    lift_cage = 0;
    beam_col = 0xFF;
    near_end = 0;
    pass_no = 0;
    play_end = 0;
    sight_on = 0;
    if (starts_new[scene] || lost_before) {
        ammo[0] = 50;
        ammo[1] = ammo[2] = ammo[3] = 0;
        energy = 36;
    }
    lost_before = 0;
    weapon_pick();
    burst_table = scene >= 3 && scene < 6 ? TYPES_BURST_B : TYPES_BURST_PLAY;
    if (scene == 1 || scene == 8) {
        robo.y = 0xB0;
        robo.weapon = 5;
        robo.state = ST_NONE;
        burst_table = TYPES_BURST_HOSTAGE;
        hostage_sight(0);
    }
    if (scene == 6) {
        robo.y = 0x2E;
        robo.body = robo.legs = LEFT;
    }
    hand_find();
    for (n = 0; n != PEOPLE; ++n)
        people[n].body = 0xFF;
    bullets_clear();
    for (n = 0; n != SHOTS; ++n)
        shots_was[n].dir = SHOT_NONE;
    for (n = 0; n != THEIRS; ++n)
        theirs_was[n].dir = SHOT_NONE;

    t = orig_byte(CLOCKS + scene);
    clock_min = t >> 4;
    clock_sec = (t & 15) * 10;
    clock_part = 0;

    for (row = 0; row != 10; ++row) {
        if (map_h == 8 && (row == 0 || row == 9))
            continue;
        for (col = 0; col != 15; ++col)
            mark((view_x >> 4) + col - 1, (view_y >> 4) + row - 1);
    }
    /* A tall map begins with one step down, and the people move once before
     * the first pass. */
    if (map_h != 8) {
        view_y += 2;
        robo.dy = 2;
        marks_follow();
    }
    people_move();
    robo.dy = 0;
    robo_was_y = robo.y;
    goal_x = view_x;
    goal_y = view_y;
}

void *play_scene(void)
{
    uint8_t start, part, now, first = 1;

    scene_begin();
    FRONT(panel_new);
    art_load(scene / 3);
    SCENERY(scenery_set);
    picture(PASS_STEPS);
    SCENERY(scenery_open);
    snd_tune(TUNE_PLAY);

    start = steps;
    while (!play_end) {
        pass_run();
        if (first) {
            first = 0;
            clock_part = 44;            /* the first second is this short */
        }
        text_blink();
        if (panel_dirty)
            FRONT(panel_update);
        while ((now = steps - start) < PASS_STEPS) {
            part = now + 1;
            view_x = between(goal_x - robo.dx, goal_x, part);
            view_y = between(goal_y - robo.dy, goal_y, part);
            picture(part);
            SCENERY(scenery_frame);
        }
        view_x = goal_x;
        view_y = goal_y;
        start += PASS_STEPS;
        if (now > 2 * PASS_STEPS)
            start = steps;              /* much too late: do not run after it */
    }
    arrest_text = 0;
    text_blink();
    if (play_end == END_LOST) {
        lost_before = 1;
        snd_say(SAY_DEATH);
        SCENERY(scenery_red);
    } else
        snd_say(SAY_ROBOCOP);
    snd_stop();                         /* the wipe is silent */
    sight_on = 0;
    SCENERY(scenery_close);
    return (void *)(uint16_t)play_end;
}
