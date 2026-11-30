"""Assemble the in-place rewrites for the player info and the up-/downgrades (docs/befund-spielerinfo.md sections 11
and 12, plans of 30.11.2026) and print old and new bytes. Same table format as tools/asm_presse.py (labels,
'Fxxxxxx_32' = call target, a label ending in '32' = 4-byte relative jump).
Usage: python tools/asm_spielerinfo.py [path of the original anstoss3.exe] [block name]
"""
import sys
import asm_presse

FMT_VA = 0x00561F3E                               # "%d (Liga %d)" behind the code of 'einsaetze-block'
FMT = b'%d (Liga %d)\x00'

BLOCKS = {
    # 3a (ii): 0x00706821 clears the season counters of a player who changes the club (called via 0x00707BBF together
    # with the new station). Old: eleven times "mov reg,[ebp-4] / mov byte [reg+x],0". New: one load, the same eleven
    # bytes and additionally +5Fh (European cup appearances of the season).
    'ep-zaehler-vereinswechsel': (0x00706828, 0x00706875, {'END': 0x00706875}, [
        (None, '8B45FC', None),                   # mov eax,[ebp-4]
        (None, 'C6404500', None),                 # mov byte [eax+45h],0
        (None, 'C6404400', None),                 # mov byte [eax+44h],0
        (None, 'C6404300', None),                 # mov byte [eax+43h],0
        (None, 'C6404200', None),                 # mov byte [eax+42h],0
        (None, 'C6404900', None),                 # mov byte [eax+49h],0
        (None, 'C6404800', None),                 # mov byte [eax+48h],0
        (None, 'C6404600', None),                 # mov byte [eax+46h],0
        (None, 'C6405600', None),                 # mov byte [eax+56h],0
        (None, 'C6405500', None),                 # mov byte [eax+55h],0
        (None, 'C6405400', None),                 # mov byte [eax+54h],0
        (None, 'C6405900', None),                 # mov byte [eax+59h],0
        (None, 'C6405F00', None),                 # mov byte [eax+5Fh],0          new
        (None, 'EB', 'END'),                      # jmp 00706875
    ]),
    # 3a (iii): 0x0070DA5B (transfer routine 0x0070DB4B: no former club or another country) clears cards, cup goals,
    # +54h and +59h. New: additionally +5Fh.
    'ep-zaehler-transfer': (0x0070DA5E, 0x0070DAA4, {'END': 0x0070DAA4}, [
        (None, '8B4508', None),                   # mov eax,[ebp+8]
        (None, 'C6403200', None),                 # mov byte [eax+32h],0
        (None, 'C6403400', None),                 # mov byte [eax+34h],0
        (None, 'C6403300', None),                 # mov byte [eax+33h],0
        (None, 'C6403500', None),                 # mov byte [eax+35h],0
        (None, 'C6403600', None),                 # mov byte [eax+36h],0
        (None, 'C6403700', None),                 # mov byte [eax+37h],0
        (None, 'C6403800', None),                 # mov byte [eax+38h],0
        (None, 'C6403F00', None),                 # mov byte [eax+3Fh],0
        (None, 'C6405400', None),                 # mov byte [eax+54h],0
        (None, 'C6405900', None),                 # mov byte [eax+59h],0
        (None, 'C6405F00', None),                 # mov byte [eax+5Fh],0          new
        (None, 'EB', 'END'),                      # jmp 0070DAA4
    ]),
    # 3b: downgrade "keine Spielpraxis" in 0x0040FA91 (player [ebp-8], masks [ebp-1Eh] / [ebp-36h], points [ebp-0Ah],
    # match days N [ebp-30h]). S = +54h + +59h + +5Fh replaces +54h + +59h (test 1) and +54h (tests 2 and 3).
    # Test 3: S < N / 3 (integer division) is the same as 3 * S + 3 <= N for N >= 0.
    'spielpraxis': (0x0041044B, 0x00410553, {'END_32': 0x00410553}, [
        (None, '8B45F8', None),                   # mov eax,[ebp-8]
        (None, '0FB64854', None),                 # movzx ecx,byte [eax+54h]      league
        (None, '0FB65059', None),                 # movzx edx,byte [eax+59h]      cup
        (None, '03CA', None),                     # add ecx,edx
        (None, '0FB6505F', None),                 # movzx edx,byte [eax+5Fh]      European cup (new)
        (None, '03CA', None),                     # add ecx,edx                   ecx = S
        (None, '8078020B', None),                 # cmp byte [eax+2],0Bh          strength
        (None, '73', 'STRONG'),                   # jae                           strength >= 11
        (None, 'F645E201', None),                 # test byte [ebp-1Eh],1         upgrade "einsatzbedingt" given?
        (None, '75', 'OUT'),                      # jnz
        (None, '85C9', None),                     # test ecx,ecx
        (None, '75', 'SUBS'),                     # jnz
        (None, '80780301', None),                 # cmp byte [eax+3],1            test 1: S = 0; goalkeeper?
        (None, '75', 'MARK'),                     # jne
        (None, '6A02', None),                     # push 2
        (None, 'E8', 'F78A810_32'),               # call 0078A810                 random 0..1
        (None, '83C404', None),                   # add esp,4
        (None, '85C0', None),                     # test eax,eax
        (None, '74', 'OUT'),                      # jz
        (None, 'EB', 'MARK'),                     # jmp
        ('SUBS', '0FB65055', None),               # movzx edx,byte [eax+55h]      test 2: substitutions (league)
        (None, '3BCA', None),                     # cmp ecx,edx
        (None, '75', 'OUT'),                      # jne
        (None, '83F905', None),                   # cmp ecx,5
        (None, '7D', 'OUT'),                      # jge
        (None, 'EB', 'GK5'),                      # jmp
        ('STRONG', '8D4C4903', None),             # lea ecx,[ecx+ecx*2+3]         test 3: 3 * S + 3
        (None, '0FBF55D0', None),                 # movsx edx,word [ebp-30h]      N
        (None, '3BCA', None),                     # cmp ecx,edx
        (None, '7F', 'OUT'),                      # jg                            S >= N / 3
        ('GK5', '80780301', None),                # cmp byte [eax+3],1            goalkeeper?
        (None, '75', 'MARK'),                     # jne
        (None, '6A05', None),                     # push 5
        (None, 'E8', 'F78A810_32'),               # call 0078A810                 random 0..4
        (None, '83C404', None),                   # add esp,4
        (None, '85C0', None),                     # test eax,eax
        (None, '75', 'OUT'),                      # jnz
        ('MARK', '66834DCA20', None),             # or word [ebp-36h],20h         reason 5
        (None, '66FF4DF6', None),                 # dec word [ebp-0Ah]            one point less
        ('OUT', 'E9', 'END_32'),                  # jmp 00410553
    ]),
    # 2b: stations of the player info. 0x00704C20(league, n) / 0x00704B2A(league, n) with league = -1 skip the counter
    # per league and add n to the appearances / goals of the last station.
    'station-pokal-einsatz': (0x00744B2D, 0x00744B54, {'END': 0x00744B54}, [
        (None, '8B4DFC', None),                   # mov ecx,[ebp-4]               player
        (None, 'FE4159', None),                   # inc byte [ecx+59h]            cup appearances of the season
        (None, '0FBF55F6', None),                 # movsx edx,word [ebp-0Ah]      kind of cup
        (None, 'FE44115A', None),                 # inc byte [ecx+edx+5Ah]        cup appearances per kind
        (None, '6A01', None),                     # push 1
        (None, '6AFF', None),                     # push -1
        (None, 'E8', 'F704C20_32'),               # call 00704C20                 station appearances (new)
        (None, 'EB', 'END'),                      # jmp 00744B54
    ]),
    'station-ep-einsatz': (0x00745066, 0x00745082, {'END': 0x00745082}, [
        (None, '8B4D08', None),                   # mov ecx,[ebp+8]               player
        (None, 'FE415F', None),                   # inc byte [ecx+5Fh]
        (None, 'FE4160', None),                   # inc byte [ecx+60h]
        (None, '6A01', None),                     # push 1
        (None, '6AFF', None),                     # push -1
        (None, 'E8', 'F704C20_32'),               # call 00704C20                 station appearances (new)
        (None, 'EB', 'END'),                      # jmp 00745082
    ]),
    'station-pokal-tor': (0x00704D10, 0x00704D7B, {}, [
        (None, 'FE413F', None),                   # inc byte [ecx+3Fh]            cup goals of the season
        (None, 'FE81C1000000', None),             # inc byte [ecx+0C1h]
        (None, 'FE81C4000000', None),             # inc byte [ecx+0C4h]
        (None, '0FBF01', None),                   # movsx eax,word [ecx]
        (None, '69C054030000', None),             # imul eax,eax,354h
        (None, 'FE808F27C000', None),             # inc byte [eax+00C0278Fh]      cup goals of the career
        (None, '6A01', None),                     # push 1
        (None, '6AFF', None),                     # push -1
        (None, 'E8', 'F704B2A_32'),               # call 00704B2A                 station goals (new), ecx = player
        (None, 'C3', None),                       # ret
    ]),
    'station-ep-tor': (0x00704E51, 0x00704EA7, {}, [
        (None, 'FE4140', None),                   # inc byte [ecx+40h]            European cup goals of the season
        (None, 'FE81C5000000', None),             # inc byte [ecx+0C5h]
        (None, '0FBF01', None),                   # movsx eax,word [ecx]
        (None, '69C054030000', None),             # imul eax,eax,354h
        (None, 'FE809027C000', None),             # inc byte [eax+00C02790h]      European cup goals of the career
        (None, '6A01', None),                     # push 1
        (None, '6AFF', None),                     # push -1
        (None, 'E8', 'F704B2A_32'),               # call 00704B2A                 station goals (new), ecx = player
        (None, 'C3', None),                       # ret
    ]),
    # 2a: field "Einsätze" (0x12FE) of the page "Saison": "30 (Liga 23)". The site jumps into the room that the patch
    # 'kartenbalken' leaves unused in the same routine (0x00561EF5-0x00561F4E); frame of 0x00560D30: player
    # [ebp-21Ch], text buffer [ebp-214h], dialog [ebp-450h].
    'einsaetze-sprung': (0x005610FE, 0x0056111A, {'CAVE_32': 0x00561EF5}, [
        (None, 'E9', 'CAVE_32'),                  # jmp 00561EF5
    ]),
    'einsaetze-block': (0x00561EF5, 0x00561F4F, {'BACK_32': 0x0056111A}, [
        (None, '8B85E4FDFFFF', None),             # mov eax,[ebp-21Ch]            player
        (None, '0FB64854', None),                 # movzx ecx,byte [eax+54h]      league
        (None, '51', None),                       # push ecx                      second number
        (None, '0FB65059', None),                 # movzx edx,byte [eax+59h]      cup
        (None, '03CA', None),                     # add ecx,edx
        (None, '0FB6505F', None),                 # movzx edx,byte [eax+5Fh]      European cup
        (None, '03CA', None),                     # add ecx,edx
        (None, '51', None),                       # push ecx                      first number
        (None, '68' + FMT_VA.to_bytes(4, 'little').hex(), None),   # push offset "%d (Liga %d)"
        (None, '8D95ECFDFFFF', None),             # lea edx,[ebp-214h]
        (None, '52', None),                       # push edx
        (None, 'FF15B8D58000', None),             # call [0080D5B8h]              format, as at 0x005610B4
        (None, '83C410', None),                   # add esp,10h
        (None, '8D85ECFDFFFF', None),             # lea eax,[ebp-214h]
        (None, '50', None),                       # push eax
        (None, '68FE120000', None),               # push 12FEh
        (None, '8B8DB0FBFFFF', None),             # mov ecx,[ebp-450h]
        (None, 'E8', 'F7B4DB3_32'),               # call 007B4DB3                 set the text of a field
        (None, 'E9', 'BACK_32'),                  # jmp 0056111A
        ('FMT', FMT.hex(), None),                 # "%d (Liga %d)", 0
    ]),
}

if __name__ == '__main__':
    asm_presse.BLOCKS = BLOCKS
    exe = open(sys.argv[1], 'rb').read() if len(sys.argv) > 1 else None
    for name in BLOCKS:
        if len(sys.argv) > 2 and name != sys.argv[2]:
            continue
        code, used = asm_presse.assemble(name)
        start = BLOCKS[name][0]
        if name == 'einsaetze-block':
            assert start + used - len(FMT) == FMT_VA, hex(start + used - len(FMT))
            code = code[:used]                    # the bytes behind the text stay as they are
        print(f'{name}: VA 0x{start:08X}, Datei-Offset 0x{start - 0x400000:08X}, {used} Byte Code, '
              f'{len(code) - used} Byte aufgefüllt, zusammen {len(code)}')
        if exe:
            print('  alt', exe[start - 0x400000:start - 0x400000 + len(code)].hex().upper())
        print('  neu', code.hex().upper())
