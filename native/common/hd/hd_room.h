/* Whether the process has room for one more HD picture (its address space: 2 GB, or 4 GB for a large-address-aware
   program on 64-bit Windows).  No Windows calls: tests/test_hd_room.py compiles it alone.

   The free space is what Windows says now, so it does not know of the pictures still queued or decoding: they count
   here, every frame until they are done, twice their decoded bytes (the file being read and the driver's copy take
   room beside the decoded picture).  Forgetting them let a scene's hundreds of loads all start against the same free
   space (found by the Virtual Villagers Fun Patcher in New Believers, 2026-12-30). */
#ifndef HD_ROOM_H
#define HD_ROOM_H

#define HD_ADDRESS_RESERVE_MB 512u          /* kept free in a 2 GB process */
#define HD_ADDRESS_RESERVE_LARGE_MB 1024u   /* kept free in a 4 GB one */

/* The MB to keep free, by the size of the address space. */
static unsigned int hd_reserve_mb(unsigned long long total_bytes) {
    return total_bytes > (3072ull << 20) ? HD_ADDRESS_RESERVE_LARGE_MB : HD_ADDRESS_RESERVE_MB;
}

/* 1: a load of `held` decoded bytes may start, with `waiting` bytes of others started and not done. */
static int hd_has_room(unsigned long long free_bytes, unsigned long long total_bytes, unsigned long long waiting,
                       unsigned long long held) {
    return free_bytes >= 2 * (waiting + held) + ((unsigned long long)hd_reserve_mb(total_bytes) << 20);
}

#endif
