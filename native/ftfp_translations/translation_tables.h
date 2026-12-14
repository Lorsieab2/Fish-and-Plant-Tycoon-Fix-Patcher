/* translation_tables.h -- written by scripts/build_translations_headers.py from
   src/translation_strings.py; do not edit.  The limits the runtime keeps to, the same as the
   patcher's editor and validator. */
#ifndef FTFP_TRANSLATION_TABLES_H
#define FTFP_TRANSLATION_TABLES_H

#define TR_ABSOLUTE_MAX 1000

/* Game ids the game copies into fixed buffers: a translation may be English + max(8, English / 2)
   bytes long (Plant Tycoon's store item titles, eShortDesc..., too). */
static const unsigned short TR_FISH_BUFFER[] = { 0x007, 0x008, 0x045, 0x046, 0x047, 0x048, 0x049, 0x04A, 0x04B, 0x04C, 0x04D, 0x04E, 0x04F, 0x050, 0x051, 0x052, 0x053, 0x054, 0x055, 0x056, 0x057, 0x058, 0x059, 0x05A, 0x05B, 0x05C, 0x05D, 0x05E, 0x05F, 0x060, 0x061, 0x062, 0x063, 0x064, 0x065, 0x066, 0x067, 0x068, 0x069, 0x06A, 0x06B, 0x06C, 0x06D, 0x06E, 0x06F, 0x070, 0x071, 0x072, 0x073, 0x0AD };
#define TR_FISH_BUFFER_N 50
static const unsigned short TR_PLANT_BUFFER[] = { 0x005, 0x00F, 0x041, 0x119, 0x11B, 0x11D, 0x189, 0x18A, 0x18B, 0x18C, 0x18D, 0x18E, 0x18F, 0x190, 0x191, 0x192, 0x193, 0x194, 0x195, 0x196, 0x197, 0x198, 0x199, 0x19A, 0x19B, 0x19C, 0x19D, 0x19E, 0x19F, 0x1A0, 0x1A1, 0x1A2, 0x1A3, 0x1A4, 0x1A5, 0x1A6, 0x1A7, 0x1A8, 0x1A9, 0x1AA, 0x1AB, 0x1AC, 0x1AD, 0x1AE, 0x1AF, 0x1B0 };
#define TR_PLANT_BUFFER_N 46

/* Ids never translated: texts the game writes into saves. */
static const unsigned short TR_FISH_NEVER[] = { 0x00B };
#define TR_FISH_NEVER_N 1
static const unsigned short TR_PLANT_NEVER[] = { 0x006 };
#define TR_PLANT_NEVER_N 1

/* The patcher DLLs' texts: game (1 Fish, 2 Plant), UTF-16 or not, the limit (bytes of UTF-8, or
   UTF-16 units), the hash of the English (the key's), the DLL and the key's id.  A counted text
   (counted 1) is never pointed at: its DLL asks FtfpTranslateCounted with its numbers. */
typedef struct tr_mod_text {
    unsigned char game;
    unsigned char wide;
    short limit;
    unsigned char counted;
    unsigned char format;           /* sprintf'd: a plain '%' of the translation is written %% */
    unsigned int hash;
    const char *dll;
    const char *id;
} tr_mod_text;

static const tr_mod_text TR_MOD_TEXTS[] = {
    { 1, 0, 1000, 0, 0, 0x32d621a4u, "Tank Counts.dll", "tank_counts.fish" },
    { 1, 0, 1000, 0, 0, 0xa4282e4bu, "Tank Counts.dll", "tank_counts.of" },
    { 1, 0, 1000, 0, 0, 0x5a3663fau, "Tank Counts.dll", "tank_counts.dead" },
    { 1, 0, 1000, 0, 0, 0x8e679fb8u, "Tank Counts.dll", "tank_counts.sick" },
    { 1, 0, 1000, 0, 0, 0xf9f9c859u, "Tank Counts.dll", "tank_counts.fungus" },
    { 1, 0, 1000, 0, 0, 0x2508d55fu, "Tank Counts.dll", "tank_counts.ick" },
    { 1, 0, 1000, 0, 0, 0x35fdfa79u, "Tank Counts.dll", "tank_counts.low_health" },
    { 1, 0, 1000, 0, 0, 0x10b29931u, "Tank Counts.dll", "tank_counts.creatures" },
    { 1, 0, 1000, 0, 0, 0xbc027805u, "Tank Counts.dll", "tank_counts.isolation_tank" },
    { 1, 0, 1000, 0, 0, 0x4a10302cu, "Tank Counts.dll", "tank_counts.counts_on" },
    { 1, 0, 1000, 0, 0, 0x0d37e4ebu, "Tank Counts.dll", "tank_counts.counts_off" },
    { 1, 0, 1000, 0, 0, 0xe20a2447u, "Tank Counts.dll", "tank_counts.golden_seahorse" },
    { 1, 0, 1000, 0, 0, 0xcb5ba206u, "Tank Counts.dll", "tank_counts.magic_pufferfish" },
    { 1, 0, 1000, 0, 0, 0x3fd70cbau, "Tank Counts.dll", "tank_counts.blue_spotted_stingray" },
    { 1, 0, 1000, 0, 0, 0x3c058c50u, "Tank Counts.dll", "tank_counts.moray_eel" },
    { 1, 0, 1000, 0, 0, 0x22494be6u, "DS Store Items.dll", "ds_store_items.exotic_fish_eggs" },
    { 1, 0, 1000, 0, 0, 0x7b9e57cfu, "DS Store Items.dll", "ds_store_items.radioactive_growth_hormone" },
    { 1, 0, 1000, 0, 0, 0x05232c13u, "DS Store Items.dll", "ds_store_items.revival_potion" },
    { 1, 0, 1000, 0, 0, 0xd23734e2u, "DS Store Items.dll", "ds_store_items.clonafish" },
    { 1, 0, 1000, 0, 0, 0x79ef44e9u, "DS Store Items.dll", "ds_store_items.muta_fin" },
    { 1, 0, 1000, 0, 0, 0x536ffa6eu, "DS Store Items.dll", "ds_store_items.muta_body" },
    { 1, 0, 1000, 0, 0, 0xcb5ba206u, "DS Store Items.dll", "ds_store_items.magic_pufferfish" },
    { 1, 0, 1000, 0, 0, 0x3fd70cbau, "DS Store Items.dll", "ds_store_items.blue_spotted_stingray" },
    { 1, 0, 1000, 0, 0, 0x3c058c50u, "DS Store Items.dll", "ds_store_items.moray_eel" },
    { 1, 0, 1000, 0, 0, 0x8904b292u, "DS Store Items.dll", "ds_store_items.the_puffer_fish_magically_enhances_your" },
    { 1, 0, 1000, 0, 0, 0xb737c356u, "DS Store Items.dll", "ds_store_items.the_sting_ray_magically_enhances_your_en" },
    { 1, 0, 1000, 0, 0, 0xba69fa14u, "DS Store Items.dll", "ds_store_items.the_moray_eel_magically_enhances_your_en" },
    { 1, 0, 1000, 0, 0, 0x5331f1e8u, "DS Store Items.dll", "ds_store_items.these_special_eggs_were_extremely_hard_t" },
    { 1, 0, 1000, 0, 0, 0x037ac90cu, "DS Store Items.dll", "ds_store_items.time_warp" },
    { 1, 0, 1000, 0, 0, 0x7a8f6e8cu, "DS Store Items.dll", "ds_store_items.skip_ahead_in_time_choose_how_many_hours" },
    { 1, 0, 1000, 0, 0, 0x371d3865u, "DS Store Items.dll", "ds_store_items.add_1_000" },
    { 1, 0, 1000, 0, 0, 0x0cd19391u, "DS Store Items.dll", "ds_store_items.a_pile_of_gold_coins_each_one_you_buy_ad" },
    { 1, 0, 1000, 0, 0, 0x2e15baadu, "DS Store Items.dll", "ds_store_items.this_magical_potion_instantly_revives_de" },
    { 1, 0, 1000, 0, 0, 0x633ef230u, "DS Store Items.dll", "ds_store_items.a_wonder_drug_that_instantly_clones_all" },
    { 1, 0, 1000, 0, 0, 0x97b13f19u, "DS Store Items.dll", "ds_store_items.extra_tank" },
    { 1, 0, 1000, 0, 0, 0xaca9b767u, "DS Store Items.dll", "ds_store_items.another_tank_for_breeding_each_one_you_b" },
    { 1, 0, 1000, 0, 0, 0x31f805a3u, "DS Store Items.dll", "ds_store_items.auto_feeder" },
    { 1, 0, 1000, 0, 0, 0x7247f213u, "DS Store Items.dll", "ds_store_items.automatically_feeds_all_your_fish_in_eve" },
    { 1, 0, 1000, 0, 0, 0x84018cb2u, "DS Store Items.dll", "ds_store_items.auto_healer" },
    { 1, 0, 1000, 0, 0, 0x2ea615e8u, "DS Store Items.dll", "ds_store_items.magically_cures_all_diseases_from_fish_a" },
    { 1, 0, 1000, 0, 0, 0xa771e9c9u, "DS Store Items.dll", "ds_store_items.extra_supply_slots" },
    { 1, 0, 1000, 0, 0, 0xc08f9dfbu, "DS Store Items.dll", "ds_store_items.seven_more_supply_slots_for_medicine_che" },
    { 1, 0, 1000, 0, 0, 0x4119f25au, "DS Store Items.dll", "ds_store_items.mutates_the_fins_of_fish_contains_3_dose" },
    { 1, 0, 1000, 0, 0, 0xf595bf1au, "DS Store Items.dll", "ds_store_items.mutates_the_bodies_of_fish_contains_3_do" },
    { 1, 0, 1000, 0, 0, 0x0e46aa7au, "DS Store Items.dll", "ds_store_items.fish_food" },
    { 1, 0, 1000, 0, 0, 0xe20a2447u, "DS Store Items.dll", "ds_store_items.golden_seahorse" },
    { 1, 0, 1000, 0, 0, 0x24b376d8u, "DS Store Items.dll", "ds_store_items.owned_click_it_again_to_unpurchase" },
    { 1, 0, 36, 0, 0, 0xa5064132u, "DS Store Items.dll", "ds_store_items.treated" },
    { 1, 1, 1000, 0, 0, 0x037ac90cu, "DS Store Items.dll", "ds_store_items.w.time_warp" },
    { 1, 1, 1000, 0, 0, 0x8ebaf352u, "DS Store Items.dll", "ds_store_items.w.please_type_a_whole_number_of_hours_from" },
    { 1, 1, 1000, 0, 0, 0x25012881u, "DS Store Items.dll", "ds_store_items.w.how_many_hours_should_pass_1_72" },
    { 1, 1, 1000, 0, 0, 0x565339bcu, "DS Store Items.dll", "ds_store_items.w.ok" },
    { 1, 1, 1000, 0, 0, 0x19766ed6u, "DS Store Items.dll", "ds_store_items.w.cancel" },
    { 1, 1, 1000, 0, 0, 0x3ac8e38du, "DS Store Items.dll", "ds_store_items.w.time_is_stopped_resume_it_in_time_contro" },
    { 1, 1, 1000, 0, 0, 0x6b250e41u, "DS Store Items.dll", "ds_store_items.w.open_a_tank_first_then_come_back_to_the" },
    { 1, 1, 60, 0, 0, 0xc703bacbu, "DS Store Items.dll", "ds_store_items.w.unpurchase" },
    { 1, 1, 170, 0, 0, 0xb247d23bu, "DS Store Items.dll", "ds_store_items.w.it_switches_off_there_is_no_refund_and_b" },
    { 1, 0, 1000, 0, 0, 0x9245ee5eu, "Extra Tanks.dll", "extra_tanks.you_don_t_own_this_tank_yet" },
    { 1, 0, 1000, 0, 0, 0x41f41a57u, "Extra Supply Slots.dll", "extra_supply_slots.you_don_t_own_the_extra_supply_slots_yet" },
    { 1, 0, 1000, 0, 0, 0x91b94eb1u, "Optimize Prices.dll", "optimize_prices.set_every_discovered_species_to_its_best" },
    { 1, 0, 1000, 0, 0, 0x0798d8e1u, "Optimize Prices.dll", "optimize_prices.set_every_discovered_species_to_its_high" },
    { 1, 0, 1000, 0, 0, 0x41b3394eu, "Time Controls.dll", "time_controls.time_controls" },
    { 1, 1, 1000, 0, 0, 0x75d73c4bu, "Time Controls.dll", "time_controls.w.time_controls" },
    { 1, 1, 1000, 0, 0, 0x858e4ba7u, "Time Controls.dll", "time_controls.w.pause" },
    { 1, 1, 1000, 0, 0, 0xd640c742u, "Time Controls.dll", "time_controls.w.resume" },
    { 1, 1, 1000, 0, 0, 0x6b23717au, "Time Controls.dll", "time_controls.w.speed" },
    { 1, 1, 1000, 0, 0, 0x7d9eb7acu, "Time Controls.dll", "time_controls.w.close" },
    { 1, 1, 1000, 0, 0, 0xa7248eebu, "Time Controls.dll", "time_controls.w.normal" },
    { 1, 1, 1000, 0, 0, 0x17744a8cu, "Time Controls.dll", "time_controls.w.normal_speed" },
    { 1, 1, 1000, 0, 0, 0x0825dd01u, "Time Controls.dll", "time_controls.w.a_speed_of_its_own" },
    { 1, 1, 1000, 0, 0, 0xe555e88du, "Time Controls.dll", "time_controls.w.1_2_speed" },
    { 1, 1, 1000, 0, 0, 0x59242999u, "Time Controls.dll", "time_controls.w.2x_speed" },
    { 1, 1, 1000, 0, 0, 0xd8143167u, "Time Controls.dll", "time_controls.w.5x_speed_new" },
    { 1, 1, 1000, 0, 0, 0xf86be9bdu, "Time Controls.dll", "time_controls.w.10x_speed_new" },
    { 1, 1, 1000, 0, 0, 0x09e92316u, "Time Controls.dll", "time_controls.w.5x_speed" },
    { 1, 1, 1000, 0, 0, 0x0e6351f0u, "Time Controls.dll", "time_controls.w.10x_speed" },
    { 1, 1, 100, 0, 1, 0xbc836881u, "Time Controls.dll", "time_controls.w.time_runs_at_s" },
    { 1, 1, 100, 0, 1, 0xaef4a939u, "Time Controls.dll", "time_controls.w.time_is_paused_resume_goes_on_at_s" },
    { 1, 0, 15, 0, 0, 0xf1ab8f00u, "DS Exclusive Fish.dll", "ds_exclusive_fish.silky" },
    { 1, 0, 15, 0, 0, 0x8e91eeebu, "DS Exclusive Fish.dll", "ds_exclusive_fish.tiger" },
    { 1, 0, 15, 0, 0, 0x6fe4b718u, "DS Exclusive Fish.dll", "ds_exclusive_fish.hornet" },
    { 1, 0, 15, 0, 0, 0xe4aba657u, "DS Exclusive Fish.dll", "ds_exclusive_fish.fanned" },
    { 1, 0, 15, 0, 0, 0x4fb2f8dbu, "DS Exclusive Fish.dll", "ds_exclusive_fish.pink" },
    { 1, 0, 15, 0, 0, 0xc47dc6e3u, "DS Exclusive Fish.dll", "ds_exclusive_fish.snubbed" },
    { 1, 0, 15, 0, 0, 0x328af572u, "DS Exclusive Fish.dll", "ds_exclusive_fish.wasp" },
    { 1, 0, 15, 0, 0, 0x4bb51a7bu, "DS Exclusive Fish.dll", "ds_exclusive_fish.canary" },
    { 1, 0, 15, 0, 0, 0x0e49d54bu, "DS Exclusive Fish.dll", "ds_exclusive_fish.orange" },
    { 1, 0, 15, 0, 0, 0xced9766eu, "DS Exclusive Fish.dll", "ds_exclusive_fish.oriental" },
    { 1, 0, 15, 0, 0, 0xd1780403u, "DS Exclusive Fish.dll", "ds_exclusive_fish.golden" },
    { 1, 0, 15, 0, 0, 0x9a0023a0u, "DS Exclusive Fish.dll", "ds_exclusive_fish.crimson" },
    { 1, 0, 15, 0, 0, 0x640ea7cfu, "DS Exclusive Fish.dll", "ds_exclusive_fish.spined" },
    { 1, 0, 15, 0, 0, 0x945cb83eu, "DS Exclusive Fish.dll", "ds_exclusive_fish.stubby" },
    { 1, 0, 15, 0, 0, 0xc13c985fu, "DS Exclusive Fish.dll", "ds_exclusive_fish.speckled" },
    { 1, 0, 15, 0, 0, 0x8aaca705u, "DS Exclusive Fish.dll", "ds_exclusive_fish.razorback" },
    { 1, 0, 15, 0, 0, 0x90245973u, "DS Exclusive Fish.dll", "ds_exclusive_fish.greenfin" },
    { 1, 0, 15, 0, 0, 0xd2e8b6a8u, "DS Exclusive Fish.dll", "ds_exclusive_fish.great_sail" },
    { 1, 0, 15, 0, 0, 0x952472f6u, "DS Exclusive Fish.dll", "ds_exclusive_fish.flagged" },
    { 1, 0, 15, 0, 0, 0x477f1b97u, "DS Exclusive Fish.dll", "ds_exclusive_fish.finless" },
    { 1, 0, 15, 0, 0, 0x1ba57acau, "DS Exclusive Fish.dll", "ds_exclusive_fish.twin_fin" },
    { 1, 0, 15, 0, 0, 0xdedeb3b5u, "DS Exclusive Fish.dll", "ds_exclusive_fish.small_fin" },
    { 1, 0, 15, 0, 0, 0x90482519u, "DS Exclusive Fish.dll", "ds_exclusive_fish.roundy" },
    { 1, 0, 15, 0, 0, 0x62b62277u, "DS Exclusive Fish.dll", "ds_exclusive_fish.angel" },
    { 1, 0, 15, 0, 0, 0x45d425d4u, "DS Exclusive Fish.dll", "ds_exclusive_fish.clown" },
    { 1, 0, 15, 0, 0, 0x61928fbfu, "DS Exclusive Fish.dll", "ds_exclusive_fish.yellow" },
    { 1, 0, 15, 0, 0, 0xefe4edb6u, "DS Exclusive Fish.dll", "ds_exclusive_fish.blue" },
    { 1, 0, 15, 0, 0, 0x7c5a438fu, "DS Exclusive Fish.dll", "ds_exclusive_fish.moorish" },
    { 1, 0, 16, 0, 0, 0x3565f8adu, "DS Exclusive Fish.dll", "ds_exclusive_fish.shark" },
    { 1, 0, 16, 0, 0, 0x5deb3a52u, "DS Exclusive Fish.dll", "ds_exclusive_fish.catfish" },
    { 1, 0, 16, 0, 0, 0x4577f16au, "DS Exclusive Fish.dll", "ds_exclusive_fish.arrowfish" },
    { 1, 0, 16, 0, 0, 0x2b04c5f2u, "DS Exclusive Fish.dll", "ds_exclusive_fish.snout" },
    { 1, 0, 16, 0, 0, 0xe7e5261bu, "DS Exclusive Fish.dll", "ds_exclusive_fish.fatfish" },
    { 1, 0, 16, 0, 0, 0x2a0cc9a9u, "DS Exclusive Fish.dll", "ds_exclusive_fish.snooper" },
    { 1, 0, 16, 0, 0, 0xff5ce57bu, "DS Exclusive Fish.dll", "ds_exclusive_fish.goldshark" },
    { 1, 0, 16, 0, 0, 0x66dd2933u, "DS Exclusive Fish.dll", "ds_exclusive_fish.fire_arrow" },
    { 1, 0, 16, 0, 0, 0x4a9d79beu, "DS Exclusive Fish.dll", "ds_exclusive_fish.fruitfish" },
    { 1, 0, 16, 0, 0, 0xa67ce6fbu, "DS Exclusive Fish.dll", "ds_exclusive_fish.flashfish" },
    { 1, 0, 16, 0, 0, 0x0163bafdu, "DS Exclusive Fish.dll", "ds_exclusive_fish.goldbulb" },
    { 1, 0, 16, 0, 0, 0xb8cdd253u, "DS Exclusive Fish.dll", "ds_exclusive_fish.comet" },
    { 1, 0, 16, 0, 0, 0x5e9b3a9du, "DS Exclusive Fish.dll", "ds_exclusive_fish.stickfish" },
    { 1, 0, 16, 0, 0, 0x560b1e43u, "DS Exclusive Fish.dll", "ds_exclusive_fish.grouper" },
    { 1, 0, 16, 0, 0, 0xab1fc11au, "DS Exclusive Fish.dll", "ds_exclusive_fish.leaffish" },
    { 1, 0, 16, 0, 0, 0xfa417f55u, "DS Exclusive Fish.dll", "ds_exclusive_fish.carp" },
    { 1, 0, 16, 0, 0, 0x70339031u, "DS Exclusive Fish.dll", "ds_exclusive_fish.beta" },
    { 1, 0, 16, 0, 0, 0xd838a1d1u, "DS Exclusive Fish.dll", "ds_exclusive_fish.pigmy" },
    { 1, 0, 16, 0, 0, 0xc418ad20u, "DS Exclusive Fish.dll", "ds_exclusive_fish.bananafish" },
    { 1, 0, 16, 0, 0, 0xe474235bu, "DS Exclusive Fish.dll", "ds_exclusive_fish.quicksilver" },
    { 1, 0, 16, 0, 0, 0xcf2c35e1u, "DS Exclusive Fish.dll", "ds_exclusive_fish.spotanus" },
    { 1, 0, 16, 0, 0, 0x36540b1cu, "DS Exclusive Fish.dll", "ds_exclusive_fish.clownfish" },
    { 1, 0, 16, 0, 0, 0x81dfb187u, "DS Exclusive Fish.dll", "ds_exclusive_fish.discus" },
    { 1, 0, 16, 0, 0, 0xb69bb8a4u, "DS Exclusive Fish.dll", "ds_exclusive_fish.bicolor" },
    { 1, 0, 16, 0, 0, 0x8b9c6437u, "DS Exclusive Fish.dll", "ds_exclusive_fish.trigger" },
    { 1, 0, 16, 0, 0, 0x496402bbu, "DS Exclusive Fish.dll", "ds_exclusive_fish.surgeonfish" },
    { 1, 0, 16, 0, 0, 0x6cc87e80u, "DS Exclusive Fish.dll", "ds_exclusive_fish.tang" },
    { 1, 0, 16, 0, 0, 0xab0171cau, "DS Exclusive Fish.dll", "ds_exclusive_fish.idle" },
    { 1, 0, 1000, 0, 0, 0xa057572bu, "DS Store Items.dll", "ds_store_items.every_fish_in_your_tank_gets_full_health" },
    { 1, 0, 40, 1, 1, 0xf892ea16u, "Tank Counts.dll", "tank_counts.n_adults" },
    { 1, 0, 40, 1, 1, 0xc3dda291u, "Tank Counts.dll", "tank_counts.n_teens" },
    { 1, 0, 40, 1, 1, 0x844d78bau, "Tank Counts.dll", "tank_counts.n_babies" },
    { 1, 0, 48, 1, 1, 0xdf24668eu, "DS Store Items.dll", "ds_store_items.n_batches_left" },
    { 1, 0, 48, 1, 1, 0x6077235fu, "DS Store Items.dll", "ds_store_items.n_uses_left" },
    { 1, 0, 48, 1, 1, 0x432e2433u, "DS Store Items.dll", "ds_store_items.n_doses_left" },
    { 1, 1, 220, 1, 1, 0x3f568879u, "DS Store Items.dll", "ds_store_items.w.costs_n_your_fish_age_eat_and_breed_and" },
    { 1, 1, 220, 1, 1, 0x8dbe146fu, "DS Store Items.dll", "ds_store_items.w.warp_n_hours_for_n_your_fish_will_age_n" },
    { 1, 1, 125, 1, 1, 0x89b3506cu, "DS Store Items.dll", "ds_store_items.w.time_warp_done_n_hours_played_n_age_step" },
    { 1, 0, 36, 1, 1, 0x863fec6bu, "Optimize Prices.dll", "optimize_prices.n_prices_set" },
    { 2, 0, 1000, 0, 0, 0xa4282e4bu, "Greenhouse Counts.dll", "greenhouse_counts.of" },
    { 2, 0, 1000, 0, 0, 0x9f7aa7abu, "Greenhouse Counts.dll", "greenhouse_counts.plants" },
    { 2, 0, 1000, 0, 0, 0x5a3663fau, "Greenhouse Counts.dll", "greenhouse_counts.dead" },
    { 2, 0, 1000, 0, 0, 0x37eb3f17u, "Greenhouse Counts.dll", "greenhouse_counts.infested" },
    { 2, 0, 1000, 0, 0, 0x44f92c27u, "Greenhouse Counts.dll", "greenhouse_counts.unhealthy" },
    { 2, 0, 1000, 0, 0, 0x4a10302cu, "Greenhouse Counts.dll", "greenhouse_counts.counts_on" },
    { 2, 0, 1000, 0, 0, 0x0d37e4ebu, "Greenhouse Counts.dll", "greenhouse_counts.counts_off" },
    { 2, 0, 40, 0, 0, 0x669a2e7du, "Extra Greenhouses.dll", "extra_greenhouses.greenhouse" },
    { 2, 0, 110, 0, 0, 0x4539c77du, "Extra Greenhouses.dll", "extra_greenhouses.is_full_there_is_no_empty_pot_to_move_th" },
    { 2, 0, 24, 0, 0, 0xd5150bb6u, "Extra Greenhouses.dll", "extra_greenhouses.greenhouse_2" },
    { 2, 0, 24, 0, 0, 0x8efe9605u, "Extra Greenhouses.dll", "extra_greenhouses.nursery" },
    { 2, 0, 1000, 0, 0, 0x91b94eb1u, "Optimize Prices.dll", "optimize_prices.set_every_discovered_species_to_its_best" },
    { 2, 0, 1000, 0, 0, 0xf08fba2cu, "Optimize Prices.dll", "optimize_prices.set_every_discovered_species_to_its_high" },
    { 2, 0, 1000, 0, 0, 0x3249a3e6u, "Sort Seeds.dll", "sort_seeds.sort_seeds_in_seed_boxes_this_will_rearr" },
    { 2, 0, 1000, 0, 0, 0x73107105u, "Extra Seed Boxes.dll", "extra_seed_boxes.boxes_1_3" },
    { 2, 0, 1000, 0, 0, 0x1ec83cd9u, "Extra Seed Boxes.dll", "extra_seed_boxes.boxes_4_6" },
    { 2, 0, 1000, 0, 0, 0x445449c2u, "Extra Seed Boxes.dll", "extra_seed_boxes.boxes_7_9" },
    { 2, 0, 1000, 0, 0, 0xa8283adeu, "Prune Zoom.dll", "prune_zoom.undo" },
    { 2, 0, 1000, 0, 0, 0x74273989u, "Prune Zoom.dll", "prune_zoom.redo" },
    { 2, 0, 1000, 0, 0, 0x7d9eb7acu, "Prune Zoom.dll", "prune_zoom.close" },
    { 2, 0, 1000, 0, 0, 0x41b3394eu, "Time Controls.dll", "time_controls.time_controls" },
    { 2, 1, 1000, 0, 0, 0x75d73c4bu, "Time Controls.dll", "time_controls.w.time_controls" },
    { 2, 1, 1000, 0, 0, 0x858e4ba7u, "Time Controls.dll", "time_controls.w.pause" },
    { 2, 1, 1000, 0, 0, 0xd640c742u, "Time Controls.dll", "time_controls.w.resume" },
    { 2, 1, 1000, 0, 0, 0x6b23717au, "Time Controls.dll", "time_controls.w.speed" },
    { 2, 1, 1000, 0, 0, 0x7d9eb7acu, "Time Controls.dll", "time_controls.w.close" },
    { 2, 1, 1000, 0, 0, 0xa7248eebu, "Time Controls.dll", "time_controls.w.normal" },
    { 2, 1, 1000, 0, 0, 0x17744a8cu, "Time Controls.dll", "time_controls.w.normal_speed" },
    { 2, 1, 1000, 0, 0, 0x0825dd01u, "Time Controls.dll", "time_controls.w.a_speed_of_its_own" },
    { 2, 1, 1000, 0, 0, 0x4b2bebbfu, "Time Controls.dll", "time_controls.w.slow" },
    { 2, 1, 1000, 0, 0, 0x8f57ad54u, "Time Controls.dll", "time_controls.w.fast_5x" },
    { 2, 1, 1000, 0, 0, 0x7e97483eu, "Time Controls.dll", "time_controls.w.10x_new" },
    { 2, 1, 1000, 0, 0, 0x0463adbdu, "Time Controls.dll", "time_controls.w.slow_speed" },
    { 2, 1, 1000, 0, 0, 0x0fabda59u, "Time Controls.dll", "time_controls.w.fast_speed_5x" },
    { 2, 1, 1000, 0, 0, 0x0e6351f0u, "Time Controls.dll", "time_controls.w.10x_speed" },
    { 2, 1, 100, 0, 1, 0xbc836881u, "Time Controls.dll", "time_controls.w.time_runs_at_s" },
    { 2, 1, 100, 0, 1, 0xaef4a939u, "Time Controls.dll", "time_controls.w.time_is_paused_resume_goes_on_at_s" },
    { 2, 0, 40, 0, 0, 0x1947d9aeu, "Store Upgrades and Items.dll", "store_upgrades_and_items.legendary_seeds" },
    { 2, 0, 40, 0, 0, 0xfd6533bau, "Store Upgrades and Items.dll", "store_upgrades_and_items.radioactive_plant_formula" },
    { 2, 0, 40, 0, 0, 0x7d851ec7u, "Store Upgrades and Items.dll", "store_upgrades_and_items.revival_potion" },
    { 2, 0, 40, 0, 0, 0x3429f51du, "Store Upgrades and Items.dll", "store_upgrades_and_items.revita_seed" },
    { 2, 0, 40, 0, 0, 0xd68104c1u, "Store Upgrades and Items.dll", "store_upgrades_and_items.radioactive_plant_formula_bomb" },
    { 2, 0, 40, 0, 0, 0x20e208edu, "Store Upgrades and Items.dll", "store_upgrades_and_items.muta_flower" },
    { 2, 0, 40, 0, 0, 0xcb72c9ddu, "Store Upgrades and Items.dll", "store_upgrades_and_items.muta_foliage" },
    { 2, 0, 37, 0, 0, 0x44172aefu, "Store Upgrades and Items.dll", "store_upgrades_and_items.radioactive_plant_formula_2" },
    { 2, 0, 22, 0, 0, 0x05232c13u, "Store Upgrades and Items.dll", "store_upgrades_and_items.revival_potion_2" },
    { 2, 0, 19, 0, 0, 0xd1fbbd93u, "Store Upgrades and Items.dll", "store_upgrades_and_items.revita_seed_2" },
    { 2, 0, 45, 0, 0, 0xa9347d94u, "Store Upgrades and Items.dll", "store_upgrades_and_items.radioactive_plant_formula_bomb_2" },
    { 2, 0, 19, 0, 0, 0xba9970e4u, "Store Upgrades and Items.dll", "store_upgrades_and_items.muta_flower_2" },
    { 2, 0, 20, 0, 0, 0x47f8f7d6u, "Store Upgrades and Items.dll", "store_upgrades_and_items.muta_foliage_2" },
    { 2, 0, 1000, 0, 0, 0xa675e8beu, "Store Upgrades and Items.dll", "store_upgrades_and_items.these_ultra_rare_seeds_were_only_recentl" },
    { 2, 0, 1000, 0, 0, 0xf6bd1097u, "Store Upgrades and Items.dll", "store_upgrades_and_items.this_magical_potion_instantly_revives_de" },
    { 2, 0, 1000, 0, 0, 0xa25fb07du, "Store Upgrades and Items.dll", "store_upgrades_and_items.revitalizes_depleted_plants_so_they_can" },
    { 2, 0, 1000, 0, 0, 0xe79bed3fu, "Store Upgrades and Items.dll", "store_upgrades_and_items.mutates_the_flowering_parts_of_plants_co" },
    { 2, 0, 1000, 0, 0, 0x2f93e143u, "Store Upgrades and Items.dll", "store_upgrades_and_items.mutates_the_leafy_parts_of_plants_contai" },
    { 2, 0, 16, 0, 1, 0x72170fc4u, "Store Upgrades and Items.dll", "store_upgrades_and_items.sprice_i" },
    { 2, 0, 14, 0, 0, 0x96255a70u, "Store Upgrades and Items.dll", "store_upgrades_and_items.extra_seed_box" },
    { 2, 0, 16, 0, 0, 0x78734b6du, "Store Upgrades and Items.dll", "store_upgrades_and_items.extra_greenhouse" },
    { 2, 0, 13, 0, 0, 0xef19b1aau, "Store Upgrades and Items.dll", "store_upgrades_and_items.extra_nursery" },
    { 2, 0, 11, 0, 1, 0x70e90f6du, "Store Upgrades and Items.dll", "store_upgrades_and_items.s_sold_out" },
    { 2, 0, 24, 0, 1, 0x2c92189cu, "Store Upgrades and Items.dll", "store_upgrades_and_items.s_i_of_i_price_i" },
    { 2, 0, 40, 0, 0, 0x5b1bf0c9u, "Store Upgrades and Items.dll", "store_upgrades_and_items.automatic_sprinklers" },
    { 2, 0, 40, 0, 0, 0x84018cb2u, "Store Upgrades and Items.dll", "store_upgrades_and_items.auto_healer" },
    { 2, 0, 40, 0, 1, 0x2528d5ccu, "Store Upgrades and Items.dll", "store_upgrades_and_items.s_owned_click_to_unpurchase" },
    { 2, 0, 40, 0, 1, 0xf7b8ce27u, "Store Upgrades and Items.dll", "store_upgrades_and_items.s_price_i" },
    { 2, 0, 50, 0, 0, 0xa35251f8u, "Store Upgrades and Items.dll", "store_upgrades_and_items.extra_chemical_slots_sold_out" },
    { 2, 0, 50, 0, 1, 0x83a9a240u, "Store Upgrades and Items.dll", "store_upgrades_and_items.extra_chemical_slots_price_i" },
    { 2, 0, 50, 0, 1, 0x533034c8u, "Store Upgrades and Items.dll", "store_upgrades_and_items.time_warp_price_i" },
    { 2, 0, 50, 0, 1, 0xb01fe418u, "Store Upgrades and Items.dll", "store_upgrades_and_items.add_1_000_price_i" },
    { 2, 0, 20, 0, 1, 0xf3dfc033u, "Store Upgrades and Items.dll", "store_upgrades_and_items.treated_d" },
    { 2, 1, 1000, 0, 0, 0x037ac90cu, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.time_warp" },
    { 2, 1, 1000, 0, 0, 0x8ebaf352u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.please_type_a_whole_number_of_hours_from" },
    { 2, 1, 1000, 0, 0, 0x25012881u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.how_many_hours_should_pass_1_72" },
    { 2, 1, 1000, 0, 0, 0x565339bcu, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.ok" },
    { 2, 1, 1000, 0, 0, 0x19766ed6u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.cancel" },
    { 2, 1, 1000, 0, 0, 0x3ac8e38du, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.time_is_stopped_resume_it_in_time_contro" },
    { 2, 1, 1000, 0, 0, 0x2d2b7374u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_a_time" },
    { 2, 1, 1000, 0, 0, 0xb36abebdu, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_already_have_all_five_extra_greenhou" },
    { 2, 1, 1000, 0, 0, 0x17adea5bu, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_an_extr" },
    { 2, 1, 1000, 0, 0, 0x1f6fff05u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_already_have_all_five_extra_nurserie" },
    { 2, 1, 1000, 0, 0, 0x7cc5cf0fu, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_an_extr_2" },
    { 2, 1, 1000, 0, 0, 0x071afe73u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_1_000_c" },
    { 2, 1, 1000, 0, 0, 0xc3338383u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_already_have_the_extra_chemical_slot" },
    { 2, 1, 1000, 0, 0, 0x41ac7ea2u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_the_ext" },
    { 2, 1, 1000, 0, 0, 0x7775b803u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_already_have_all_six_extra_seed_boxe" },
    { 2, 1, 1000, 0, 0, 0xd9513515u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_already_have_all_three_extra_seed_bo" },
    { 2, 1, 1000, 0, 0, 0xc3c9cda6u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_an_extr_3" },
    { 2, 1, 60, 0, 0, 0x78734b6du, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.extra_greenhouse" },
    { 2, 1, 60, 0, 0, 0xef19b1aau, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.extra_nursery" },
    { 2, 1, 60, 0, 0, 0x5b1bf0c9u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.automatic_sprinklers" },
    { 2, 1, 60, 0, 0, 0x84018cb2u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.auto_healer" },
    { 2, 1, 60, 0, 0, 0x05232c13u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.revival_potion" },
    { 2, 1, 60, 0, 0, 0x371d3865u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.add_1_000" },
    { 2, 1, 60, 0, 0, 0x9a202f97u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.extra_chemical_slots" },
    { 2, 1, 60, 0, 0, 0x96255a70u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.extra_seed_box" },
    { 2, 1, 20, 0, 0, 0xc737c0b3u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.fourth" },
    { 2, 1, 20, 0, 0, 0xb612a401u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.fifth" },
    { 2, 1, 20, 0, 0, 0xac4def91u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.sixth" },
    { 2, 1, 20, 0, 0, 0x7fc5a1c3u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.seventh" },
    { 2, 1, 20, 0, 0, 0x163c861eu, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.eighth" },
    { 2, 1, 20, 0, 0, 0xca2981d0u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.ninth" },
    { 2, 1, 200, 0, 0, 0x5cc209f9u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.automatically_waters_all_pots_in_the_gre" },
    { 2, 1, 200, 0, 0, 0xee4a5d68u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.magically_cures_all_diseases_from_plants" },
    { 2, 1, 200, 0, 1, 0xbca736e8u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.buy_greenhouse_d_for_d_it_has_15_empty_p" },
    { 2, 1, 200, 0, 1, 0xaf751eb4u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.buy_nursery_d_for_d_it_holds_15_more_pla" },
    { 2, 1, 100, 0, 1, 0xb5d9f5a8u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.buy_1_000_for_d" },
    { 2, 1, 300, 0, 1, 0x273bdfc1u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.unpurchase_s_it_switches_off_there_is_no" },
    { 2, 1, 300, 0, 1, 0xee99b603u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.you_can_t_afford_to_buy_this_yet_s_costs" },
    { 2, 1, 100, 0, 1, 0xc4d7bbd6u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.buy_s_for_d_s" },
    { 2, 1, 200, 0, 1, 0xf7d4e5b4u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.buy_the_extra_chemical_slots_for_d_a_gol" },
    { 2, 1, 180, 0, 1, 0xc07be40du, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.buy_the_s_seed_box_for_d_even_more_space" },
    { 2, 0, 1000, 0, 0, 0x2355bf29u, "Store Upgrades and Items.dll", "store_upgrades_and_items.causes_maximum_flower_and_plant_growth_a" },
    { 2, 0, 1000, 0, 0, 0x08f30e9du, "Store Upgrades and Items.dll", "store_upgrades_and_items.the_radioactive_plant_formula_for_every" },
    { 2, 0, 24, 0, 0, 0xdbcf1a61u, "Unused Flowers.dll", "unused_flowers.nightingale" },
    { 2, 0, 24, 0, 0, 0x2b296928u, "Unused Flowers.dll", "unused_flowers.rosetta" },
    { 2, 0, 24, 0, 0, 0xe3233c69u, "Unused Flowers.dll", "unused_flowers.lilac" },
    { 2, 0, 24, 0, 0, 0x38a94814u, "Unused Flowers.dll", "unused_flowers.veronica" },
    { 2, 0, 24, 0, 0, 0x73cb08a4u, "Unused Flowers.dll", "unused_flowers.violetta" },
    { 2, 0, 24, 0, 0, 0xe1df3d77u, "Unused Flowers.dll", "unused_flowers.stella" },
    { 2, 0, 24, 0, 0, 0x734cc21fu, "Unused Flowers.dll", "unused_flowers.silvermist" },
    { 2, 0, 24, 0, 0, 0x94820761u, "Unused Flowers.dll", "unused_flowers.anagallis" },
    { 2, 0, 24, 0, 0, 0xfd0e1c17u, "Unused Flowers.dll", "unused_flowers.buttercup" },
    { 2, 0, 24, 0, 0, 0xd52340a4u, "Unused Flowers.dll", "unused_flowers.cerulean" },
    { 2, 0, 24, 0, 0, 0xca0c7c8fu, "Unused Flowers.dll", "unused_flowers.phalaena" },
    { 2, 0, 24, 0, 0, 0x697ca7d2u, "Unused Flowers.dll", "unused_flowers.mirabilis" },
    { 2, 0, 24, 0, 0, 0xb9196058u, "Unused Flowers.dll", "unused_flowers.indigoberry" },
    { 2, 0, 24, 0, 0, 0x76d7148eu, "Unused Flowers.dll", "unused_flowers.prunus" },
    { 2, 0, 24, 0, 0, 0x355c8b0fu, "Unused Flowers.dll", "unused_flowers.reptans" },
    { 2, 0, 24, 0, 0, 0xa6bfca05u, "Unused Flowers.dll", "unused_flowers.scandens" },
    { 2, 0, 24, 0, 0, 0x84573c57u, "Unused Flowers.dll", "unused_flowers.grass" },
    { 2, 0, 24, 0, 0, 0xbaf5d820u, "Unused Flowers.dll", "unused_flowers.orchid" },
    { 2, 0, 24, 0, 0, 0x5fe8788du, "Unused Flowers.dll", "unused_flowers.astera" },
    { 2, 0, 24, 0, 0, 0x935b559du, "Unused Flowers.dll", "unused_flowers.gladiatus" },
    { 2, 0, 24, 0, 0, 0x2a6118aau, "Unused Flowers.dll", "unused_flowers.fern" },
    { 2, 0, 24, 0, 0, 0x5616070bu, "Unused Flowers.dll", "unused_flowers.ananas" },
    { 2, 0, 24, 0, 0, 0x8530b895u, "Unused Flowers.dll", "unused_flowers.maranta" },
    { 2, 0, 24, 0, 0, 0x4a85ceaeu, "Unused Flowers.dll", "unused_flowers.fanleaf" },
    { 2, 0, 24, 0, 0, 0x5728f846u, "Unused Flowers.dll", "unused_flowers.lemonbush" },
    { 2, 0, 24, 0, 0, 0x4d31f753u, "Unused Flowers.dll", "unused_flowers.bamboo" },
    { 2, 0, 24, 0, 0, 0x18a91bdeu, "Unused Flowers.dll", "unused_flowers.maple" },
    { 2, 0, 24, 0, 0, 0x16336aecu, "Unused Flowers.dll", "unused_flowers.rare_oak" },
    { 2, 0, 24, 0, 0, 0x70339509u, "Unused Flowers.dll", "unused_flowers.pipe_cactus" },
    { 2, 0, 24, 0, 0, 0xf552e1e7u, "Unused Flowers.dll", "unused_flowers.pear_cactus" },
    { 2, 0, 24, 0, 0, 0x92ee96e7u, "Unused Flowers.dll", "unused_flowers.ball_cactus" },
    { 2, 0, 24, 0, 0, 0x72b679acu, "Unused Flowers.dll", "unused_flowers.glaber" },
    { 2, 0, 24, 0, 0, 0x45efae35u, "Unused Flowers.dll", "unused_flowers.tigerfern" },
    { 2, 0, 24, 0, 0, 0xa6bcd33au, "Unused Flowers.dll", "unused_flowers.pitcher" },
    { 2, 0, 24, 0, 0, 0x05eb4330u, "Unused Flowers.dll", "unused_flowers.weeper" },
    { 2, 0, 24, 0, 0, 0x0ebd7936u, "Unused Flowers.dll", "unused_flowers.multiflora" },
    { 2, 0, 24, 0, 0, 0xb6d26a1au, "Unused Flowers.dll", "unused_flowers.ridgeball" },
    { 2, 0, 40, 1, 1, 0x3228655bu, "Greenhouse Counts.dll", "greenhouse_counts.n_mature" },
    { 2, 0, 40, 1, 1, 0xce775d05u, "Greenhouse Counts.dll", "greenhouse_counts.n_with_buds" },
    { 2, 0, 40, 1, 1, 0xc3fc4f20u, "Greenhouse Counts.dll", "greenhouse_counts.n_seedlings" },
    { 2, 0, 40, 1, 1, 0x432e2433u, "Extra Chemical Slots.dll", "extra_chemical_slots.n_doses_left" },
    { 2, 0, 36, 1, 1, 0x863fec6bu, "Optimize Prices.dll", "optimize_prices.n_prices_set" },
    { 2, 0, 140, 1, 1, 0x7b2651c5u, "Extra Greenhouses.dll", "extra_greenhouses.your_nursery_is_full_only_n_plants_can_b" },
    { 2, 0, 140, 1, 1, 0xc1c15db0u, "Extra Greenhouses.dll", "extra_greenhouses.your_nurseries_are_full_only_n_plants_ca" },
    { 2, 1, 220, 1, 1, 0xd0be17fau, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.costs_n_your_plants_grow_ripen_seeds_and" },
    { 2, 1, 220, 1, 1, 0x44d17261u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.warp_n_hours_for_n_your_plants_will_age" },
    { 2, 1, 125, 1, 1, 0xe9c48809u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.time_warp_done_n_hours_played_n_age_unit" },
    { 2, 1, 240, 1, 1, 0x548cd71du, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.this_plant_was_for_sale_when_it_died_but" },
    { 2, 1, 240, 1, 1, 0xd2fb3a24u, "Store Upgrades and Items.dll", "store_upgrades_and_items.w.this_plant_was_for_sale_when_it_died_but_2" },
    { 2, 0, 34, 0, 1, 0x45d67bcfu, "Plant Tycoon.exe", "plant_tycoon_exe.collected_i_out_of_48" },
    { 2, 0, 22, 0, 1, 0x99c47b52u, "Plant Tycoon.exe", "plant_tycoon_exe.blue_butterfly" },
    { 2, 0, 33, 0, 1, 0x64ac5636u, "Plant Tycoon.exe", "plant_tycoon_exe.mission_blue_butterfly" },
    { 2, 0, 22, 0, 1, 0x463d22edu, "Plant Tycoon.exe", "plant_tycoon_exe.fern_butterfly" },
    { 2, 0, 18, 0, 1, 0x4572aa22u, "Plant Tycoon.exe", "plant_tycoon_exe.black_moth" },
    { 2, 0, 17, 0, 1, 0x3cd46a01u, "Plant Tycoon.exe", "plant_tycoon_exe.pale_moth" },
    { 2, 0, 23, 0, 1, 0x5104529eu, "Plant Tycoon.exe", "plant_tycoon_exe.lapis_butterfly" },
    { 2, 0, 18, 0, 1, 0x45d091a4u, "Plant Tycoon.exe", "plant_tycoon_exe.lemon_moth" },
    { 2, 0, 23, 0, 1, 0x3c58f118u, "Plant Tycoon.exe", "plant_tycoon_exe.amber_butterfly" },
    { 2, 0, 22, 0, 1, 0xf882e05eu, "Plant Tycoon.exe", "plant_tycoon_exe.plum_butterfly" },
    { 2, 0, 24, 0, 1, 0xa1a91f84u, "Plant Tycoon.exe", "plant_tycoon_exe.cherry_butterfly" },
    { 2, 0, 16, 0, 1, 0xe351fa81u, "Plant Tycoon.exe", "plant_tycoon_exe.jet_moth" },
    { 2, 0, 24, 0, 1, 0xb0f26491u, "Plant Tycoon.exe", "plant_tycoon_exe.golden_butterfly" },
    { 2, 0, 20, 0, 1, 0x75a29246u, "Plant Tycoon.exe", "plant_tycoon_exe.green_beetle" },
    { 2, 0, 17, 0, 1, 0xba41eecau, "Plant Tycoon.exe", "plant_tycoon_exe.brown_bug" },
    { 2, 0, 15, 0, 1, 0x3e48ea39u, "Plant Tycoon.exe", "plant_tycoon_exe.ladybug" },
    { 2, 0, 25, 0, 1, 0xc44063ddu, "Plant Tycoon.exe", "plant_tycoon_exe.shiny_blue_beetle" },
    { 2, 0, 21, 0, 1, 0x3260f349u, "Plant Tycoon.exe", "plant_tycoon_exe.hiding_beetle" },
    { 2, 0, 20, 0, 1, 0xe0862440u, "Plant Tycoon.exe", "plant_tycoon_exe.zebra_beetle" },
    { 2, 0, 17, 0, 1, 0xd7653c8cu, "Plant Tycoon.exe", "plant_tycoon_exe.cockroach" },
    { 2, 0, 21, 0, 1, 0xf0398328u, "Plant Tycoon.exe", "plant_tycoon_exe.mystic_scarab" },
    { 2, 0, 20, 0, 1, 0x12612f63u, "Plant Tycoon.exe", "plant_tycoon_exe.ebony_scarab" },
    { 2, 0, 19, 0, 1, 0x309e8de1u, "Plant Tycoon.exe", "plant_tycoon_exe.fire_scarab" },
    { 2, 0, 28, 0, 1, 0x5016bfbdu, "Plant Tycoon.exe", "plant_tycoon_exe.shiny_flower_beetle" },
    { 2, 0, 21, 0, 1, 0x16710a5fu, "Plant Tycoon.exe", "plant_tycoon_exe.golden_beetle" },
    { 2, 0, 22, 0, 1, 0x5a5d1a6bu, "Plant Tycoon.exe", "plant_tycoon_exe.blue_dragonfly" },
    { 2, 0, 22, 0, 1, 0x7b96980cu, "Plant Tycoon.exe", "plant_tycoon_exe.pink_dragonfly" },
    { 2, 0, 23, 0, 1, 0xe388643du, "Plant Tycoon.exe", "plant_tycoon_exe.tiger_dragonfly" },
    { 2, 0, 25, 0, 1, 0xd2584a55u, "Plant Tycoon.exe", "plant_tycoon_exe.emerald_dragonfly" },
    { 2, 0, 22, 0, 1, 0x50a328f6u, "Plant Tycoon.exe", "plant_tycoon_exe.dart_dragonfly" },
    { 2, 0, 25, 0, 1, 0x66265b78u, "Plant Tycoon.exe", "plant_tycoon_exe.fragile_dragonfly" },
    { 2, 0, 23, 0, 1, 0xa0cba61bu, "Plant Tycoon.exe", "plant_tycoon_exe.ghost_dragonfly" },
    { 2, 0, 24, 0, 1, 0x998a0c00u, "Plant Tycoon.exe", "plant_tycoon_exe.glassy_dragonfly" },
    { 2, 0, 22, 0, 1, 0x384ec6f1u, "Plant Tycoon.exe", "plant_tycoon_exe.fire_dragonfly" },
    { 2, 0, 23, 0, 1, 0x8db27691u, "Plant Tycoon.exe", "plant_tycoon_exe.black_dragonfly" },
    { 2, 0, 23, 0, 1, 0xb7d33a6eu, "Plant Tycoon.exe", "plant_tycoon_exe.earth_dragonfly" },
    { 2, 0, 24, 0, 1, 0xf5bfd4b1u, "Plant Tycoon.exe", "plant_tycoon_exe.golden_dragonfly" },
    { 2, 0, 21, 0, 1, 0xbd830d78u, "Plant Tycoon.exe", "plant_tycoon_exe.cactus_spider" },
    { 2, 0, 21, 0, 1, 0x4b5c77d3u, "Plant Tycoon.exe", "plant_tycoon_exe.yellow_spider" },
    { 2, 0, 20, 0, 1, 0xe1b48019u, "Plant Tycoon.exe", "plant_tycoon_exe.brown_spider" },
    { 2, 0, 22, 0, 1, 0x6272a2a2u, "Plant Tycoon.exe", "plant_tycoon_exe.spotted_spider" },
    { 2, 0, 21, 0, 1, 0x5156f160u, "Plant Tycoon.exe", "plant_tycoon_exe.pearly_spider" },
    { 2, 0, 23, 0, 1, 0xd100ddd6u, "Plant Tycoon.exe", "plant_tycoon_exe.limelike_spider" },
    { 2, 0, 21, 0, 1, 0x1869c08du, "Plant Tycoon.exe", "plant_tycoon_exe.bamboo_spider" },
    { 2, 0, 22, 0, 1, 0xc5be768cu, "Plant Tycoon.exe", "plant_tycoon_exe.cricket_spider" },
    { 2, 0, 20, 0, 1, 0x1bd5b6f9u, "Plant Tycoon.exe", "plant_tycoon_exe.bumpy_spider" },
    { 2, 0, 19, 0, 1, 0x5815feecu, "Plant Tycoon.exe", "plant_tycoon_exe.jade_spider" },
    { 2, 0, 23, 0, 1, 0xd2f2eb4du, "Plant Tycoon.exe", "plant_tycoon_exe.tahitian_spider" },
    { 2, 0, 21, 0, 1, 0xd2c37b5eu, "Plant Tycoon.exe", "plant_tycoon_exe.golden_spider" },
    { 2, 0, 21, 0, 1, 0x0bc999a9u, "Plant Tycoon.exe", "plant_tycoon_exe.s_in_i_min" },
    { 2, 0, 73, 0, 0, 0x571c880eu, "Plant Tycoon.exe", "plant_tycoon_exe.click_this_to_arrange_plants_and_make_a" },
    { 2, 0, 52, 0, 0, 0x4bce61f2u, "Plant Tycoon.exe", "plant_tycoon_exe.seedbox_is_upgradable_from_the_shop" },
    { 2, 0, 51, 0, 0, 0xda7b6938u, "Plant Tycoon.exe", "plant_tycoon_exe.send_a_screenshot_to_your_desktop" },
    { 2, 0, 20, 0, 0, 0x21f3c22cu, "Plant Tycoon.exe", "plant_tycoon_exe.change_scene" },
    { 2, 0, 54, 0, 0, 0xb003998au, "Plant Tycoon.exe", "plant_tycoon_exe.click_here_to_change_the_background" },
};
#define TR_MOD_TEXT_COUNT 362

/* Texts the game pushes as plain literals (src/translation_strings.py EXE_LITERALS_PLANT): the `push imm32`
   at va (stock: the literal's address, holding `english`) is pointed at the translation of the mod text
   `id`.  Each va is a declared site of the DLL (SITE_EXE_n_VA, 5 bytes). */
typedef struct tr_exe_site {
    unsigned char game;
    unsigned int va;
    unsigned int stock;
    const char *id;
    const char *english;
} tr_exe_site;

static const tr_exe_site TR_EXE_SITES[] = {
    { 2, 0x004185A6u, 0x00467818u, "plant_tycoon_exe.collected_i_out_of_48", "Collected: %i out of 48" },
    { 2, 0x0041895Au, 0x00467B20u, "plant_tycoon_exe.blue_butterfly", "Blue Butterfly" },
    { 2, 0x00418971u, 0x00467B08u, "plant_tycoon_exe.mission_blue_butterfly", "Mission Blue Butterfly" },
    { 2, 0x00418988u, 0x00467AF8u, "plant_tycoon_exe.fern_butterfly", "Fern Butterfly" },
    { 2, 0x0041899Fu, 0x00467AECu, "plant_tycoon_exe.black_moth", "Black Moth" },
    { 2, 0x004189B6u, 0x00467AE0u, "plant_tycoon_exe.pale_moth", "Pale Moth" },
    { 2, 0x004189CDu, 0x00467AD0u, "plant_tycoon_exe.lapis_butterfly", "Lapis Butterfly" },
    { 2, 0x004189E4u, 0x00467AC4u, "plant_tycoon_exe.lemon_moth", "Lemon Moth" },
    { 2, 0x004189FBu, 0x00467AB4u, "plant_tycoon_exe.amber_butterfly", "Amber Butterfly" },
    { 2, 0x00418A12u, 0x00467AA4u, "plant_tycoon_exe.plum_butterfly", "Plum Butterfly" },
    { 2, 0x00418A29u, 0x00467A90u, "plant_tycoon_exe.cherry_butterfly", "Cherry Butterfly" },
    { 2, 0x00418A40u, 0x00467A84u, "plant_tycoon_exe.jet_moth", "Jet Moth" },
    { 2, 0x00418A57u, 0x00467A70u, "plant_tycoon_exe.golden_butterfly", "Golden Butterfly" },
    { 2, 0x00418A6Eu, 0x00467A60u, "plant_tycoon_exe.green_beetle", "Green Beetle" },
    { 2, 0x00418A85u, 0x00467A54u, "plant_tycoon_exe.brown_bug", "Brown Bug" },
    { 2, 0x00418A9Cu, 0x00467A4Cu, "plant_tycoon_exe.ladybug", "Ladybug" },
    { 2, 0x00418AB3u, 0x00467A38u, "plant_tycoon_exe.shiny_blue_beetle", "Shiny Blue Beetle" },
    { 2, 0x00418ACAu, 0x00467A28u, "plant_tycoon_exe.hiding_beetle", "Hiding Beetle" },
    { 2, 0x00418AE1u, 0x00467A18u, "plant_tycoon_exe.zebra_beetle", "Zebra Beetle" },
    { 2, 0x00418AF8u, 0x00467A0Cu, "plant_tycoon_exe.cockroach", "Cockroach" },
    { 2, 0x00418B0Fu, 0x004679FCu, "plant_tycoon_exe.mystic_scarab", "Mystic Scarab" },
    { 2, 0x00418B26u, 0x004679ECu, "plant_tycoon_exe.ebony_scarab", "Ebony Scarab" },
    { 2, 0x00418B3Du, 0x004679E0u, "plant_tycoon_exe.fire_scarab", "Fire Scarab" },
    { 2, 0x00418B54u, 0x004679CCu, "plant_tycoon_exe.shiny_flower_beetle", "Shiny Flower Beetle" },
    { 2, 0x00418B6Bu, 0x004679BCu, "plant_tycoon_exe.golden_beetle", "Golden Beetle" },
    { 2, 0x00418B82u, 0x004679ACu, "plant_tycoon_exe.blue_dragonfly", "Blue Dragonfly" },
    { 2, 0x00418B99u, 0x0046799Cu, "plant_tycoon_exe.pink_dragonfly", "Pink Dragonfly" },
    { 2, 0x00418BB0u, 0x0046798Cu, "plant_tycoon_exe.tiger_dragonfly", "Tiger Dragonfly" },
    { 2, 0x00418BC7u, 0x00467978u, "plant_tycoon_exe.emerald_dragonfly", "Emerald Dragonfly" },
    { 2, 0x00418BDEu, 0x00467968u, "plant_tycoon_exe.dart_dragonfly", "Dart Dragonfly" },
    { 2, 0x00418BF5u, 0x00467954u, "plant_tycoon_exe.fragile_dragonfly", "Fragile Dragonfly" },
    { 2, 0x00418C0Cu, 0x00467944u, "plant_tycoon_exe.ghost_dragonfly", "Ghost Dragonfly" },
    { 2, 0x00418C23u, 0x00467930u, "plant_tycoon_exe.glassy_dragonfly", "Glassy Dragonfly" },
    { 2, 0x00418C3Au, 0x00467920u, "plant_tycoon_exe.fire_dragonfly", "Fire Dragonfly" },
    { 2, 0x00418C51u, 0x00467910u, "plant_tycoon_exe.black_dragonfly", "Black Dragonfly" },
    { 2, 0x00418C68u, 0x00467900u, "plant_tycoon_exe.earth_dragonfly", "Earth Dragonfly" },
    { 2, 0x00418C7Fu, 0x004678ECu, "plant_tycoon_exe.golden_dragonfly", "Golden Dragonfly" },
    { 2, 0x00418C96u, 0x004678DCu, "plant_tycoon_exe.cactus_spider", "Cactus Spider" },
    { 2, 0x00418CADu, 0x004678CCu, "plant_tycoon_exe.yellow_spider", "Yellow Spider" },
    { 2, 0x00418CC4u, 0x004678BCu, "plant_tycoon_exe.brown_spider", "Brown Spider" },
    { 2, 0x00418CDBu, 0x004678ACu, "plant_tycoon_exe.spotted_spider", "Spotted Spider" },
    { 2, 0x00418CF2u, 0x0046789Cu, "plant_tycoon_exe.pearly_spider", "Pearly Spider" },
    { 2, 0x00418D09u, 0x0046788Cu, "plant_tycoon_exe.limelike_spider", "Limelike Spider" },
    { 2, 0x00418D20u, 0x0046787Cu, "plant_tycoon_exe.bamboo_spider", "Bamboo Spider" },
    { 2, 0x00418D37u, 0x0046786Cu, "plant_tycoon_exe.cricket_spider", "Cricket Spider" },
    { 2, 0x00418D4Eu, 0x0046785Cu, "plant_tycoon_exe.bumpy_spider", "Bumpy Spider" },
    { 2, 0x00418D65u, 0x00467850u, "plant_tycoon_exe.jade_spider", "Jade Spider" },
    { 2, 0x00418D7Cu, 0x00467840u, "plant_tycoon_exe.tahitian_spider", "Tahitian Spider" },
    { 2, 0x00418D93u, 0x00467830u, "plant_tycoon_exe.golden_spider", "Golden Spider" },
    { 2, 0x0042383Eu, 0x004691BCu, "plant_tycoon_exe.s_in_i_min", "%s in %i Min." },
    { 2, 0x004238C0u, 0x004691BCu, "plant_tycoon_exe.s_in_i_min", "%s in %i Min." },
    { 2, 0x00425359u, 0x004691E0u, "plant_tycoon_exe.click_this_to_arrange_plants_and_make_a", "Click this to arrange plants and make a snapshot!" },
    { 2, 0x004337BEu, 0x004696D0u, "plant_tycoon_exe.seedbox_is_upgradable_from_the_shop", "Seedbox is upgradable from the shop" },
    { 2, 0x00433829u, 0x004696D0u, "plant_tycoon_exe.seedbox_is_upgradable_from_the_shop", "Seedbox is upgradable from the shop" },
    { 2, 0x0044881Cu, 0x00469860u, "plant_tycoon_exe.send_a_screenshot_to_your_desktop", "Send a screenshot to your desktop!" },
    { 2, 0x004488AAu, 0x00469850u, "plant_tycoon_exe.change_scene", "Change Scene" },
    { 2, 0x004488CAu, 0x00469828u, "plant_tycoon_exe.click_here_to_change_the_background", "Click here to change the background." },
};
#define TR_EXE_SITE_N 57
#define SITE_EXE_001_VA 0x004185A6u
#define SITE_EXE_001_LEN 5
#define SITE_EXE_002_VA 0x0041895Au
#define SITE_EXE_002_LEN 5
#define SITE_EXE_003_VA 0x00418971u
#define SITE_EXE_003_LEN 5
#define SITE_EXE_004_VA 0x00418988u
#define SITE_EXE_004_LEN 5
#define SITE_EXE_005_VA 0x0041899Fu
#define SITE_EXE_005_LEN 5
#define SITE_EXE_006_VA 0x004189B6u
#define SITE_EXE_006_LEN 5
#define SITE_EXE_007_VA 0x004189CDu
#define SITE_EXE_007_LEN 5
#define SITE_EXE_008_VA 0x004189E4u
#define SITE_EXE_008_LEN 5
#define SITE_EXE_009_VA 0x004189FBu
#define SITE_EXE_009_LEN 5
#define SITE_EXE_010_VA 0x00418A12u
#define SITE_EXE_010_LEN 5
#define SITE_EXE_011_VA 0x00418A29u
#define SITE_EXE_011_LEN 5
#define SITE_EXE_012_VA 0x00418A40u
#define SITE_EXE_012_LEN 5
#define SITE_EXE_013_VA 0x00418A57u
#define SITE_EXE_013_LEN 5
#define SITE_EXE_014_VA 0x00418A6Eu
#define SITE_EXE_014_LEN 5
#define SITE_EXE_015_VA 0x00418A85u
#define SITE_EXE_015_LEN 5
#define SITE_EXE_016_VA 0x00418A9Cu
#define SITE_EXE_016_LEN 5
#define SITE_EXE_017_VA 0x00418AB3u
#define SITE_EXE_017_LEN 5
#define SITE_EXE_018_VA 0x00418ACAu
#define SITE_EXE_018_LEN 5
#define SITE_EXE_019_VA 0x00418AE1u
#define SITE_EXE_019_LEN 5
#define SITE_EXE_020_VA 0x00418AF8u
#define SITE_EXE_020_LEN 5
#define SITE_EXE_021_VA 0x00418B0Fu
#define SITE_EXE_021_LEN 5
#define SITE_EXE_022_VA 0x00418B26u
#define SITE_EXE_022_LEN 5
#define SITE_EXE_023_VA 0x00418B3Du
#define SITE_EXE_023_LEN 5
#define SITE_EXE_024_VA 0x00418B54u
#define SITE_EXE_024_LEN 5
#define SITE_EXE_025_VA 0x00418B6Bu
#define SITE_EXE_025_LEN 5
#define SITE_EXE_026_VA 0x00418B82u
#define SITE_EXE_026_LEN 5
#define SITE_EXE_027_VA 0x00418B99u
#define SITE_EXE_027_LEN 5
#define SITE_EXE_028_VA 0x00418BB0u
#define SITE_EXE_028_LEN 5
#define SITE_EXE_029_VA 0x00418BC7u
#define SITE_EXE_029_LEN 5
#define SITE_EXE_030_VA 0x00418BDEu
#define SITE_EXE_030_LEN 5
#define SITE_EXE_031_VA 0x00418BF5u
#define SITE_EXE_031_LEN 5
#define SITE_EXE_032_VA 0x00418C0Cu
#define SITE_EXE_032_LEN 5
#define SITE_EXE_033_VA 0x00418C23u
#define SITE_EXE_033_LEN 5
#define SITE_EXE_034_VA 0x00418C3Au
#define SITE_EXE_034_LEN 5
#define SITE_EXE_035_VA 0x00418C51u
#define SITE_EXE_035_LEN 5
#define SITE_EXE_036_VA 0x00418C68u
#define SITE_EXE_036_LEN 5
#define SITE_EXE_037_VA 0x00418C7Fu
#define SITE_EXE_037_LEN 5
#define SITE_EXE_038_VA 0x00418C96u
#define SITE_EXE_038_LEN 5
#define SITE_EXE_039_VA 0x00418CADu
#define SITE_EXE_039_LEN 5
#define SITE_EXE_040_VA 0x00418CC4u
#define SITE_EXE_040_LEN 5
#define SITE_EXE_041_VA 0x00418CDBu
#define SITE_EXE_041_LEN 5
#define SITE_EXE_042_VA 0x00418CF2u
#define SITE_EXE_042_LEN 5
#define SITE_EXE_043_VA 0x00418D09u
#define SITE_EXE_043_LEN 5
#define SITE_EXE_044_VA 0x00418D20u
#define SITE_EXE_044_LEN 5
#define SITE_EXE_045_VA 0x00418D37u
#define SITE_EXE_045_LEN 5
#define SITE_EXE_046_VA 0x00418D4Eu
#define SITE_EXE_046_LEN 5
#define SITE_EXE_047_VA 0x00418D65u
#define SITE_EXE_047_LEN 5
#define SITE_EXE_048_VA 0x00418D7Cu
#define SITE_EXE_048_LEN 5
#define SITE_EXE_049_VA 0x00418D93u
#define SITE_EXE_049_LEN 5
#define SITE_EXE_050_VA 0x0042383Eu
#define SITE_EXE_050_LEN 5
#define SITE_EXE_051_VA 0x004238C0u
#define SITE_EXE_051_LEN 5
#define SITE_EXE_052_VA 0x00425359u
#define SITE_EXE_052_LEN 5
#define SITE_EXE_053_VA 0x004337BEu
#define SITE_EXE_053_LEN 5
#define SITE_EXE_054_VA 0x00433829u
#define SITE_EXE_054_LEN 5
#define SITE_EXE_055_VA 0x0044881Cu
#define SITE_EXE_055_LEN 5
#define SITE_EXE_056_VA 0x004488AAu
#define SITE_EXE_056_LEN 5
#define SITE_EXE_057_VA 0x004488CAu
#define SITE_EXE_057_LEN 5

#endif /* FTFP_TRANSLATION_TABLES_H */
