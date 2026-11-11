/*
 * Replacement for Nocturne's game-timer read routine at VA 0x00558A30.
 *
 * The original routine accumulates
 *     timer += trunc((QPC_now - QPC_prev) / QPF * 65536 * 18)
 * on every call and then discards the fractional remainder. With a 10 MHz
 * QueryPerformanceFrequency (modern Windows and Wine), each QPC tick is worth
 * only ~0.118 timer units, so when the timer is polled in a tight loop most
 * calls add 0 and the timer runs far slower than real time. Menu code that
 * busy-waits on the timer (e.g. the input flush at 0x00403F50) then stalls for
 * seconds instead of ~55 ms.
 *
 * This version computes the timer from a fixed origin instead:
 *     timer = low32(round((QPC_now - QPC_origin) / QPF * 65536 * 18))
 * so no time is ever lost. Units and 32-bit wrap behaviour match the
 * original. The x87 control word is temporarily switched to 64-bit precision
 * because Direct3D may have left the FPU in 24-bit (single) precision mode.
 *
 * Calling convention notes (from the original code): the routine returns the
 * timer in EAX, may clobber ECX/EDX (the original's QPC call already does) and
 * must preserve EBX/ESI/EDI/EBP. The FPU stack is left empty.
 *
 * Globals used (all private to this routine and the init at 0x005587F0):
 *   0x02DE07D0  int64  QPC origin (was: previous QPC sample)
 *   0x02DE07D8  int64  latest QPC sample (seeded by init)
 *   0x02DE07E8  double QueryPerformanceFrequency
 *   0x02DE07F0  int32  timer value (kept up to date for parity)
 *   0x02DE07F4  int32  "no QPC" flag -> timeGetTime fallback
 * Constants in the original image: 0x00597F39 = 65536.0, 0x00597F41 = 18.0.
 * Imports: 0x005753EC = timeGetTime, 0x00575570 = QueryPerformanceCounter.
 */
        .intel_syntax noprefix
        .text
        .globl timer_fix
timer_fix:
        sub     esp, 12                         /* [esp]=int64 scratch, [esp+8]=saved cw, [esp+10]=new cw */
        cmp     dword ptr ds:0x02DE07F4, 0
        jne     .Lfallback

        push    0x02DE07D8
        call    dword ptr ds:0x00575570         /* QueryPerformanceCounter(&latest) */

        mov     edx, 0x02DE07D0                 /* EDX = base of the timer globals (EDX is scratch) */
        mov     eax, dword ptr [edx]            /* first call: origin = latest */
        or      eax, dword ptr [edx+4]
        jnz     .Lhave_origin
        mov     eax, dword ptr [edx+8]
        mov     dword ptr [edx], eax
        mov     eax, dword ptr [edx+12]
        mov     dword ptr [edx+4], eax
.Lhave_origin:
        mov     eax, dword ptr [edx+8]          /* elapsed = latest - origin (64-bit) */
        sub     eax, dword ptr [edx]
        mov     dword ptr [esp], eax
        mov     eax, dword ptr [edx+12]
        sbb     eax, dword ptr [edx+4]
        mov     dword ptr [esp+4], eax

        fnstcw  word ptr [esp+8]
        mov     word ptr [esp+10], 0x037F       /* extended precision, round to nearest, all masked */
        fldcw   word ptr [esp+10]
        fild    qword ptr [esp]
        fdiv    qword ptr [edx+0x18]            /* 0x02DE07E8: QueryPerformanceFrequency */
        fmul    qword ptr ds:0x00597F39
        fmul    qword ptr ds:0x00597F41
        fistp   qword ptr [esp]
        fldcw   word ptr [esp+8]

        mov     eax, dword ptr [esp]            /* low 32 bits: wraps like the original */
        mov     dword ptr [edx+0x20], eax       /* 0x02DE07F0 */
        add     esp, 12
        ret

.Lfallback:                                     /* unchanged behaviour: timeGetTime() * 0x49C */
        call    dword ptr ds:0x005753EC
        imul    eax, eax, 0x49C
        add     esp, 12
        ret
timer_fix_end:
