// Box.asm  --  Nand to Tetris Capstone
// Roll no. ends in 242  ->  K = 42
//   start row : K = 42       -> first word address = 16384 + 32*42 = 17728
//   height    : 20 rows
//   width     : 16 * ((42 mod 4) + 1) = 48 pixels = 3 words
// While any key is pressed the box is black, when released it is white.

(LOOP)
    @KBD
    D=M
    @BLACK
    D;JNE           // key pressed -> go paint black
    @color
    M=0             // no key -> color = white (0)
    @DRAW
    0;JMP
(BLACK)
    @color
    M=-1            // color = black (all 16 bits set)

(DRAW)
    @17728          // 16384 + 32*42 : top-left word of the box
    D=A
    @addr
    M=D             // addr = start of current row
    @20
    D=A
    @rows
    M=D             // rows = 20

(ROW)
    @3              // width in words (48 pixels / 16)
    D=A
    @cols
    M=D             // cols = 3
    @addr
    D=M
    @p
    M=D             // p = pointer to current word

(COL)
    @color
    D=M
    @p
    A=M
    M=D             // RAM[p] = color
    @p
    M=M+1           // p++
    @cols
    M=M-1
    D=M
    @COL
    D;JGT           // more words in this row?

    @32
    D=A
    @addr
    M=D+M           // addr += 32 -> next screen row
    @rows
    M=M-1
    D=M
    @ROW
    D;JGT           // more rows?

    @LOOP
    0;JMP
