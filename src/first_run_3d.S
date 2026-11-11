/*
 * First-run defaults: turn 3D hardware on instead of off.
 *
 * When nocturne.ini has firstTimeFlag=1 (as the installer writes it), main
 * (0x004C85F0) runs this block before the monitor calibration screens:
 *
 *   4C8D81  mov  eax, [0x005B9354]        ; settings struct
 *   4C8D86  xor  esi, esi
 *   4C8D88  mov  dword [eax], 640         ; gamePIXX
 *   4C8D8E  mov  [0x01CAE37C], esi        ; firstTimeFlag = 0
 *   4C8D94  mov  dword [eax+4], 480       ; gamePIXY      \
 *   4C8D9B  mov  [0x02DC9D60], esi        ; useDirect3D=0  > part 1 replaces
 *   4C8DA1  mov  dword [eax+8], 32        ; gameBPP       /  these 20 bytes
 *   4C8DA8  call 0x004CFFA0               ; monitor calibration
 *
 * useDirect3D=0 selects the software renderer, which the engine caps at
 * 640x480 (Graphic Options clamps any taller mode back to 640x480), so every
 * fresh install is stuck at 640x480 until the player finds "3D Hardware".
 *
 * Part 2 does what the Graphic Options "3D Hardware" toggle does when it is
 * switched on (0x004D0AC1): set useDirect3D=1, unload any API DLL
 * (0x005322B0) and load the configured one (0x00531780(0), which reuses the
 * window handle saved at startup). If the DLL cannot be loaded, 0x00531780
 * sets useDirect3D back to 0 itself, so the game falls back to software
 * exactly as before.
 *
 * Part 2 lives in the free tail of the timer routine slot (see timer_fix.S)
 * at VA 0x00558AB4. pushad/popad keep every register intact: main was built
 * by Watcom and may keep values in ECX/EDX across this block.
 *
 * Relocations: part 1 removes the absolute operand at 0x004C8D9D, so its base
 * relocation entry becomes IMAGE_REL_BASED_ABSOLUTE (no-op); part 2's operand
 * at 0x00558AB9 gets a new entry in the 0x558000 block.
 */
        .intel_syntax noprefix
        .set    PART1_VA, 0x004C8D94
        .set    PART2_VA, 0x00558AB4

        .section .part1, "ax"
part1:
        mov     dword ptr [eax+4], 480          /* gamePIXY = 480 */
        mov     dword ptr [eax+8], 32           /* gameBPP  = 32  */
        .byte   0xE8                            /* call part2 */
        .long   PART2_VA - (PART1_VA + (1f - part1))
1:      nop

        .section .part2, "ax"
part2:
        pushad
        push    1
        pop     dword ptr ds:0x02DC9D60         /* useDirect3D = 1 */
        .byte   0xE8                            /* call 0x005322B0: unload API DLL */
        .long   0x005322B0 - (PART2_VA + (1f - part2))
1:      push    0
        .byte   0xE8                            /* call 0x00531780(0): load API DLL */
        .long   0x00531780 - (PART2_VA + (2f - part2))
2:      pop     ecx
        popad
        ret
