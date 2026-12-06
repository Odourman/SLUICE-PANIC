    processor 6502
; SLUICE PANIC! development build. DASM -f3 -DTV=0/1
    IF TV = 1
WATER = $B2
COLOR_CARGO = $2E
COLOR_DEBRIS = $66
VBT = 73
OST = 64
MOVE_REPEAT = 8
POSE_T = 7
ERROR_T = 17
BONUS_T = 25
INPUT_T = 3
    ELSE
WATER = $82
COLOR_CARGO = $1E
COLOR_DEBRIS = $48
VBT = 43
OST = 35
MOVE_REPEAT = 10
POSE_T = 8
ERROR_T = 20
BONUS_T = 30
INPUT_T = 4
    ENDIF
VSYNC = $00
VBLANK = $01
WSYNC = $02
NUSIZ0 = $04
NUSIZ1 = $05
COLUP0 = $06
COLUP1 = $07
COLUPF = $08
COLUBK = $09
CTRLPF = $0A
PF0 = $0D
PF1 = $0E
PF2 = $0F
RESP0 = $10
RESP1 = $11
AUDC0 = $15
AUDC1 = $16
AUDF0 = $17
AUDF1 = $18
AUDV0 = $19
AUDV1 = $1A
GRP0 = $1B
GRP1 = $1C
ENABL = $1F
HMP0 = $20
HMOVE = $2A
HMCLR = $2B
INPT4 = $0C
SWCHA = $0280
SWCHB = $0282
INTIM = $0284
TIM64T = $0296
    SEG.U RAM
    ORG $80
mode    ds 1
lives   ds 1
active  ds 1
keeper  ds 1
gates   ds 1
level   ds 1
roundN  ds 1
dirty   ds 1
score   ds 3
kind    ds 4
pos     ds 4
delay   ds 4
rng     ds 1
phase   ds 1
fireHeld ds 1
oldDir  ds 1
moveDelay ds 1
resetHeld ds 1
pose    ds 1
poseTimer ds 1
flashLane ds 1
flashTimer ds 1
flashColor ds 1
bonusTimer ds 1
snd0    ds 1
snd1    ds 1
priority ds 1
addLo   ds 1
addMid  ds 1
lane    ds 1
p0ptr   ds 2
p1ptr   ds 2
gateMid ds 1
laneWater ds 1
digit = lane
h1      ds 5
h2      ds 5
h3      ds 5
h4      ds 5
lifeL   ds 1
lifeR   ds 1
speed   ds 1
motionPhase ds 1
stepSpeed ds 1
errorKind ds 1
spawnGap ds 1
objectPtr ds 4
themeWater ds 1
hudValid ds 1
hudMode ds 1
hudLives ds 1
hudScore ds 3
audioTmp ds 1
variant ds 1
selectHeld ds 1
sessionBest ds 3
ramEnd ds 0
    SEG CODE
    ORG $F000
    IF ramEnd > $E8
    ERR
    ENDIF
Reset:
    sei
    cld
    ldx #$FF
    txs
    lda #0
Clear:
    sta $00,x
    dex
    bne Clear
    sta $00
    lda #$A7
    sta rng
    jsr NewGame
    lda #0
    sta mode
    lda #2
    sta VBLANK
    sta WSYNC
    jmp F6Start
NewGame:
    lda #0
    sta keeper
    sta gates
    sta dirty
    sta spawnGap
    sta hudValid
    sta score
    sta score+1
    sta score+2
    sta pose
    sta poseTimer
    sta flashTimer
    sta bonusTimer
    sta snd0
    sta snd1
    sta priority
    sta AUDV0
    sta AUDV1
    sta phase
    sta motionPhase
    sta oldDir
    sta moveDelay
    lda #3
    sta lives
    lda #2
    sta active
    lda #1
    sta mode
    sta level
    sta speed
    lda variant
    beq StandardStart
    lda #4
    sta active
    lda #7
    sta level
    lda #2
    sta speed
StandardStart:
    lda #8
    sta roundN
    jsr ClearObjects
    rts
ClearObjects:
    ldx #3
ClearObjLoop:
    lda #0
    sta kind,x
    lda #8
    sta pos,x
    lda InitialDelay,x
    sta delay,x
    dex
    bpl ClearObjLoop
    rts
    IF * > $F100
    ERR
    ENDIF
    ORG $F100
Update:
    ; timers are real video frames; logic advances 50 times/sec.
    lda snd0
    beq Audio1
    dec snd0
    bne Audio1
    lda #0
    sta AUDV0
Audio1:
    lda snd1
    beq PoseTick
    dec snd1
    beq AudioStop
    lda priority
    cmp #9
    bne C1RegularAudio
    lda snd1
    and #15
    tay
    lda CollapseNoiseFreq,y
    sta AUDF1
    lda CollapseNoiseVol,y
    sta AUDV1
    jmp PoseTick
C1RegularAudio:
    lda snd1
    and #3
    sta audioTmp
    ldy priority
    lda EventFreq,y
    sec
    sbc audioTmp
    sta AUDF1
    lda snd1
    cmp #5
    bcs PoseTick
    lda #4
    sta AUDV1
    jmp PoseTick
AudioStop:
    lda #0
    sta AUDV1
    sta priority
PoseTick:
    lda poseTimer
    beq FlashTick
    dec poseTimer
    bne FlashTick
    lda #0
    sta pose
FlashTick:
    lda flashTimer
    beq BonusTick
    dec flashTimer
BonusTick:
    lda bonusTimer
    beq SelectInput
    dec bonusTimer
SelectInput:
    lda SWCHB
    and #2
    bne SelectReleased
    lda selectHeld
    bne ResetInput
    inc selectHeld
    lda mode
    cmp #1
    beq ResetInput
    lda SWCHB
    and #1
    beq ResetInput
    lda variant
    eor #1
    sta variant
    jsr NewGame
    lda #0
    sta mode
    jmp ResetInput
SelectReleased:
    lda #0
    sta selectHeld
ResetInput:
    lda SWCHB
    and #1
    bne ResetReleased
    lda resetHeld
    beq LongBranch1
    jmp ReadFire
LongBranch1:
    inc resetHeld
    jsr NewGame
    ldy #3
    jsr EventSound
    lda INPT4
    bmi ResetNoFire
    lda #1
    sta fireHeld
    rts
ResetNoFire:
    lda #0
    sta fireHeld
    rts
ResetReleased:
    lda #0
    sta resetHeld
ReadFire:
    lda INPT4
    bmi FireReleased
    lda fireHeld
    beq LongBranch2
    jmp ReadMove
LongBranch2:
    inc fireHeld
    lda mode
    cmp #1
    beq Toggle
    cmp #2
    bne C1FireStart
    lda flashTimer
    beq C1FireStart
    jmp ReadMove
C1FireStart:
    jsr NewGame
    ldy #3
    jsr EventSound
    rts
Toggle:
    ldx keeper
    lda gates
    eor Masks,x
    sta gates
    and Masks,x
    beq Closing
    ldy #1
    bne ToggleSound
Closing:
    ldy #2
ToggleSound:
    jsr InputSound
    lda pose
    cmp #2
    bne LongBranch3
    jmp ReadMove
LongBranch3:
    lda #1
    sta pose
    lda #POSE_T
    sta poseTimer
    jmp ReadMove
FireReleased:
    lda #0
    sta fireHeld
ReadMove:
    lda mode
    cmp #1
    beq Movement
    jsr E1CNonPlay
    rts
Movement:
    lda SWCHA
    and #$30
    beq Neutral
    cmp #$30
    beq Neutral
    cmp oldDir
    bne MoveNow
    dec moveDelay
    beq LongBranch4
    jmp Tick
LongBranch4:
MoveNow:
    sta oldDir
    lda #MOVE_REPEAT
    sta moveDelay
    lda oldDir
    cmp #$20
    bne Down
    lda keeper
    bne LongBranch5
    jmp Tick
LongBranch5:
    dec keeper
    jmp MoveSound
Down:
    lda keeper
    clc
    adc #1
    cmp active
    bcc LongBranch6
    jmp Tick
LongBranch6:
    sta keeper
MoveSound:
    ldy #0
    jsr InputSound
    jmp Tick
Neutral:
    lda #0
    sta oldDir
    sta moveDelay
Tick:
    IF TV = 0
    inc phase
    lda phase
    cmp #6
    bne RunTick
    lda #0
    sta phase
    rts
RunTick:
    ENDIF
    inc motionPhase
    lda spawnGap
    beq GapReady
    dec spawnGap
GapReady:
    ldx #0
ObjectLoop:
    lda kind,x
    bne Existing
    lda delay,x
    beq Spawn
    dec delay,x
    jmp NextObject
Spawn:
    lda spawnGap
    beq SpawnReady
    jmp NextObject
SpawnReady:
    jmp E1BSpawn
    nop
E1BExpertSpawn:
    cpy #7
    bcc SetGap
    lda motionPhase
    lsr
    lsr
    lsr
    lsr
    lsr
    and #3
    tay
    lda level
    cmp #13
    bcc E1MidGap
    jmp BalanceExpertGap
    ds 3,$EA
E1MidGap:
    lda E1MidGaps,y
SetGap:
    sta spawnGap
    jsr Random
    and #$0F
    bne B1NormalSpawn
    lda level
    cmp #4
    bcc B1NormalSpawn
    lda dirty
    bmi B1NormalSpawn
    ldy #3
B1ExistingBonus:
    lda kind,y
    cmp #7
    bcs B1NormalSpawn
    dey
    bpl B1ExistingBonus
    lda dirty
    ora #$80
    sta dirty
    lda #7
    sta kind,x
    jmp A2SpawnPosition
B1NormalSpawn:
    lda rng
    and #1
    clc
    adc #1
    sta kind,x
    cmp #1
    bne A2SpawnPosition
    lda rng
    lsr
    and #7
    cmp #6
    bcc A2StoreColor
    sbc #6
A2StoreColor:
    sta delay,x
A2SpawnPosition:
    lda #8
    sta pos,x
    jmp NextObject
Existing:
    cmp #4
    bcc Moving
    cmp #7
    bcs Moving
HoldHit:
    dec delay,x
    beq LongBranch7
    jmp E1CHitVisual
LongBranch7:
    jmp Retire
Moving:
    lda speed
    sta stepSpeed
    lda variant
    beq E1BRClassicJump
    ; Level mask selects one of the preserved FLOW phase patterns.
    ldy level
    lda FlowExpertLevelMask,y
    ldy motionPhase
    and FlowPhaseFlags,y
    beq BaseStep
    inc stepSpeed
    jmp BaseStep
E1BRClassicJump:
    jmp E1BClassicMoving
    IF (*-Moving)>58
    ERR
    ENDIF
    ds 58-(*-Moving),$EA
BaseStep:
    lda pos,x
    clc
    adc stepSpeed
    sta pos,x
    cmp #129
    bcc LongBranch8
    jmp Retire
LongBranch8:
    lda kind,x
    cmp #7
    beq LongBranch9
    cmp #3
    bcc LongBranch9
    jmp NextObject
LongBranch9:
    lda pos,x
    cmp #112
    bcs LongBranch10
    jmp NextObject
LongBranch10:
    lda gates
    and Masks,x
    beq ShutGate
    lda kind,x
    cmp #7
    beq B1BonusOpen
    cmp #1
    beq LongBranch11
    jmp Mistake
LongBranch11:
    lda #3
    sta kind,x
    lda #0
    sta addLo
    lda #1
    sta addMid
    ldy #1
    bne Success
ShutGate:
    lda kind,x
    cmp #7
    bne B1MandatoryClosed
    jmp Retire
B1MandatoryClosed:
    cmp #2
    beq LongBranch12
    jmp Mistake
LongBranch12:
    lda #4
    sta kind,x
    lda #112
    sta pos,x
    lda #7
    sta delay,x
    lda #$25
    sta addLo
    lda #0
    sta addMid
    ldy #2
Success:
    jsr EventSound
    jsr AddScore
    lda #COLOR_CARGO
    jsr Flash
    jsr CountOutcome
    jmp NextObject
B1BonusOpen:
    lda #8
    sta kind,x
    lda #$50
    sta addLo
    lda #2
    sta addMid
    ldy #6
    jsr EventSound
    jsr AddScore
    lda #COLOR_CARGO
    jsr Flash
    jmp NextObject
Mistake:
    lda kind,x
    sta errorKind
    lda dirty
    ora #1
    sta dirty
    lda #COLOR_DEBRIS
    jsr Flash
    lda #2
    sta pose
    lda #ERROR_T
    sta poseTimer
    dec lives
    ldy #7
    lda errorKind
    cmp #1
    beq C1MistakeAudio
    iny
C1MistakeAudio:
    jsr EventSound
    jsr CountOutcome
    jsr ClearObjects
    lda lives
    bne ErrorDisplay
    lda #2
    sta mode
    IF TV = 1
    lda #80
    ELSE
    lda #96
    ENDIF
    sta flashTimer
    ldx #3
C1CollapseSlots:
    lda #112
    sta pos,x
    lda #5
    sta kind,x
    dex
    bpl C1CollapseSlots
    jmp E1CFinalSetup
    ds 5,$EA
ErrorDisplay:
    jmp E1CLocalSetup
    ds 14,$EA
Retire:
    lda #0
    sta kind,x
    jsr Random
    and #31
    ldy level
    cpy #8
    bcc NormalDelay
    lsr
    clc
    adc #10
    bne StoreDelay
NormalDelay:
    clc
    adc #15
StoreDelay:
    sta delay,x
NextObject:
    inx
    cpx active
    bcs ObjectsDone
    jmp ObjectLoop
ObjectsDone:
    lda score+2
    cmp sessionBest+2
    bcc BestDone
    bne BestStore
    lda score+1
    cmp sessionBest+1
    bcc BestDone
    bne BestStore
    lda score
    cmp sessionBest
    bcc BestDone
BestStore:
    lda score
    sta sessionBest
    lda score+1
    sta sessionBest+1
    lda score+2
    sta sessionBest+2
BestDone:
    rts
Random:
    lda rng
    lsr
    bcc RandomStore
    eor #$B8
RandomStore:
    sta rng
    rts
Flash:
    cmp #COLOR_DEBRIS
    beq FlashError
    ldy flashTimer
    beq FlashStore
    ldy flashColor
    cpy #COLOR_DEBRIS
    beq FlashDone
FlashStore:
    sta flashColor
    stx flashLane
    lda #POSE_T
    sta flashTimer
FlashDone:
    rts
FlashError:
    sta flashColor
    stx flashLane
    lda #ERROR_T
    sta flashTimer
    rts
CountOutcome:
    dec roundN
    bne RoundDone
    lda #8
    sta roundN
    lda dirty
    and #1
    bne NoBonus
    lda #0
    sta addLo
    lda #5
    sta addMid
    jsr AddScore
    lda #BONUS_T
    sta bonusTimer
    ldy #4
    jsr EventSound
    lda level
    and #3
    bne NoBonus
    lda lives
    cmp #3
    bcs NoBonus
    inc lives
    ldy #5
    jsr EventSound
NoBonus:
    ldy #3
    jsr EventSound
    lda #0
    sta dirty
    lda level
    cmp #255
    beq MaxLevel
    inc level
MaxLevel:
    lda active
    cmp #4
    bcs Faster
    inc active
    rts
Faster:
    jmp E1BFaster
    nop
E1BSpeedCompareDone:
    bcc RoundDone
    lda #2
    sta speed
RoundDone:
    rts
AddScore:
    sed
    clc
    lda score
    adc addLo
    sta score
    lda score+1
    adc addMid
    sta score+1
    lda score+2
    adc #0
    sta score+2
    cld
    bcc ScoreDone
    lda #$99
    sta score
    sta score+1
    sta score+2
ScoreDone:
    rts
InputSound:
    lda InputFreq,y
    sta AUDF0
    lda #4
    sta AUDC0
    lda #5
    sta AUDV0
    lda #INPUT_T
    sta snd0
    rts
EventSound:
    tya
    cmp priority
    bcc EventDone
    sta priority
    lda EventFreq,y
    sta AUDF1
    lda EventCtrl,y
    sta AUDC1
    lda #9
    sta AUDV1
    lda EventLen,y
    sta snd1
EventDone:
    rts
Masks: .byte 1,2,4,8
InitialDelay: .byte 8,40,72,104
InputFreq: .byte 20,8,16
EventFreq: .byte 0,5,13,9,3,1,8,24,18,30
EventCtrl: .byte 0,4,4,4,4,4,12,8,8,8
    IF TV = 1
EventLen: .byte 0,7,7,10,25,18,15,17,17,80
    ELSE
EventLen: .byte 0,8,8,12,30,22,18,20,20,96
    ENDIF
CollapseNoiseFreq: .byte 31,30,28,26,24,22,20,18,16,14,12,10,8,6,4,2
CollapseNoiseVol: .byte 0,1,2,3,4,4,5,6,7,7,8,8,9,10,11,12

E1MidGaps: .byte 10,16,10,14
E1LateGap: .byte 8,12,16,10

E1BSpawn:
    lda variant
    beq E1BClassicSpawn
    lda #12
    ldy level
    jmp E1BExpertSpawn
E1BClassicSpawn:
    ldy level
    lda FlowClassicGap,y
    jmp SetGap
    ds 6,$EA
E1BClassicMoving:
    ldy level
    lda motionPhase
    and #7
    cmp FlowClassicBoost,y
    bcs FlowClassicDone
    inc stepSpeed
FlowClassicDone:
    jmp BaseStep
    ds 6,$EA
E1BFaster:
    lda level
    cmp #11
    bcs E1BRSpeedReady
    ldy variant
    beq E1BRSpeedReady
    cmp #7
E1BRSpeedReady:
    jmp E1BSpeedCompareDone
E1BRLowHalf:
    lda motionPhase
    and #1
    beq E1BRLowDone
    inc stepSpeed
E1BRLowDone:
    jmp BaseStep
    ALIGN 256
E1BGap: .byte 24,24,24,24,24,24,22,22,20,20,18,18,16,16,14,14,12
E1BBoost: .byte 0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3

E1CLocalSetup:
    ldx flashLane
    lda #112
    sta pos,x
    lda #15
    sta delay,x
    lda errorKind
    cmp #2
    bne E1CLocalFish
    lda #6
    bne E1CLocalStore
E1CLocalFish:
    lda #5
E1CLocalStore:
    sta kind,x
    jmp ObjectsDone
E1CHitVisual:
    lda kind,x
    cmp #6
    bne E1CHitDone
    lda pos,x
    clc
    adc #4
    sta pos,x
    cmp #124
    bcc E1CHitDone
    lda #5
    sta kind,x
E1CHitDone:
    jmp NextObject
E1CFinalSetup:
    lda errorKind
    cmp #2
    bne E1CFinalSound
    ldx flashLane
    lda #6
    sta kind,x
E1CFinalSound:
    ldy #9
    jsr EventSound
    jmp ObjectsDone
E1CNonPlay:
    lda mode
    cmp #2
    bne E1CNonPlayDone
    ldx flashLane
    lda kind,x
    cmp #6
    bne E1CNonPlayDone
    lda pos,x
    clc
    adc #4
    sta pos,x
    cmp #124
    bcc E1CNonPlayDone
    lda #5
    sta kind,x
E1CNonPlayDone:
    jmp Random

; Experimental balance tables, page aligned.
BalanceExpertGap:
    cmp #24
    bcc BEGOriginal
    cmp #48
    bcc BEGMid
    cmp #80
    bcc BEGLate
    lda BalanceExpertFinal,y
    jmp SetGap
BEGLate:
    lda BalanceExpertLate,y
    jmp SetGap
BEGMid:
    lda BalanceExpertMid,y
    jmp SetGap
BEGOriginal:
    lda E1LateGap,y
    jmp SetGap
BalanceExpertMid: .byte 8,12,16,10
BalanceExpertLate: .byte 8,12,16,10
BalanceExpertFinal: .byte 8,12,16,10

    ALIGN 256
FlowClassicGap:
    .byte 24,24,24,24,24,24,22,22,20,20,18,18,16,16,14,14
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12
    .byte 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12

    ALIGN 256
FlowClassicBoost:
    .byte 0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3
    .byte 3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3
    .byte 3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
    .byte 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4

    ALIGN 256
FlowExpertLevelMask:
    .byte 0,0,0,0,4,4,4,0,0,1,1,1,1,8,8,8
    .byte 8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8
    .byte 16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16
    .byte 16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16
    .byte 16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16
    .byte 16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32
    .byte 32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32

    ALIGN 256
FlowPhaseFlags:
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,114,116,107,68,2,4,123,116,114,116,107,68,2,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4
    .byte 123,116,122,116,107,68,10,4,123,116,122,116,107,68,10,4

BankUsedEnd:

    IF * > $FFC0
    ERR
    ENDIF
    ORG $FFC0
F6Boot:
    bit $FFF6
    jmp $F000
F6HUD:
    bit $FFF8
    jsr $F000
    bit $FFF7
    rts
F6Logic:
    bit $FFF6
    jsr $F100
    bit $FFF7
    rts
F6Start:
    bit $FFF7
    jmp $F01F
F6Presentation:
    bit $FFF9
    jsr $F000
    bit $FFF8
    rts
    ORG $FFF6
    .byte 0,0,0,0
    .word F6Boot,F6Boot,F6Boot
