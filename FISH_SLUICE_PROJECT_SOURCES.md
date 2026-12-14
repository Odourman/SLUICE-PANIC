# FISH SLUICE! – Project Sources / Current Project State
Aktuell kontrollpunkt: 2026-12-14, MAIN II. Status: TECHNICALLY_ACCEPTED_NTSC / HUMAN_ACCEPTANCE_PENDING. Detta är ett index till bindande beslut och verifierad evidens, inte en ny produktpromotion eller arbetsorder.

## 1. Läs först – projektauktoritet
- [GitHub-repository SLUICE-PANIC](https://github.com/Odourman/SLUICE-PANIC) och [issue #10](https://github.com/Odourman/SLUICE-PANIC/issues/10): permanenta MAIN-beslut, rollmandat och handoffs.
- [Google Drive – projektets auktoritativa leveransrot](https://drive.google.com/drive/folders/1-lCLCjOm0g6ku5t2tvw2KrUIPt1S53Q4). [Slutlig spelbarhetsleverans](https://drive.google.com/drive/folders/1R6G0K4eabJVzTtiUq59pHFjVZf4VZT-H).
- [S01 – MAIN:s tekniska adoption](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7542637158) och [S02 – MAIN:s avslut av diagnostiken](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7543278607) styr aktuell status. S02 sätter användarens faktiska provspelning som nästa grind. Inga senare produktbeslut påvisades vid synkroniseringen.
- Vid konflikt: uttryckligt användarbeslut, bindande MAIN inom sitt mandat, exakt accepterad källkod/ROM och kvalificerad verifiering, aktuellt källregister/rollhandoff, historiska rapporter/rådgivande research. Jämför scope, commit, ROM-hash och faktisk evidens. Ett äldre PASS/FAIL är inte ett nytt beslut; en senare specialistrapport får inte själv adoptera eller öppna nästa fas. Memory är inte projektauktoritet.
- [Project instructions](FISH_SLUICE_PROJECT_INSTRUCTIONS.md) kompletterar detta register. README är projektindex, inte byggkällan. Den ursprungliga RC4-migrationen och äldre design/manualer är historiska; använd inte deras last-/skräpterminologi eller PAL-godkännande som aktuellt RC5/NTSC-besked.

## 2. Current Project State – exakt kandidat
| Fält | Aktuellt |
|---|---|
| Spelnamn | FISH SLUICE! (tidigare SLUICE PANIC!) |
| Teknisk utvecklingsbaseline / slutlig NTSC-testkandidat | I_MINT_LANE |
| SHA-256 | `9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde` |
| Format | NTSC, 16 384 byte, standard F6, fyra 4 KiB banker |
| Kvalificerad derivatcommit | `7e5ed500cdc02707ce32974432b17a9e5efe2867` |
| Derivatträd | `ad67f952eb2e89114051f4d9c741255566a76351` |
| Kandidatvalidator | `tools/build_imint_lane.py`, blob `1043a5e5704950f56f8d40f1752447bdde6a1fc4` |
| Oförändrad upstream | `dbc967f484f83f2a05f2a5d2c974bac3db788eab`, `tools/build_imint.py`, v3 |
| Teknik | 91 allokerade RIOT RAM-byte; 13 oallokerade; 24 stackreserv. 262 NTSC-scanlines. Global villkorad synlig kernelgräns 74/76 cykler, inte all-state eller fysisk bevisning. |
| Status | Tekniskt adopterad; automatiserad diagnostik avslutad med begränsningar; mänsklig acceptans och fysisk hårdvaruverifiering ej utförda för exakt kandidat. |
| Release | Ej auktoriserad. Ingen E1F, PAL, merge, tagg eller slutlig kommersiell release. PR #11 draft/unmerged vid kontroll. |

[S03 – Exakt spelbar ROM](https://drive.google.com/file/d/1HvtSfORq750ye7V6blZlpUenI-WH0C78/view). [S04 – Slutlig gameplayvideo](https://drive.google.com/file/d/129dZATfaQS0uRbR7XBwz2ik58OZiA3Lk/view), 5 890 bildrutor, 60 FPS, 98,1667 s, faktisk emulatorvideo med spelljud; SHA-256 `0e461cc8e490928007dddf5440cf97cb72f4aedb68a5fd2e48b341f22615f4aa`. [S05 – Svenskt provspelningsprotokoll](https://drive.google.com/file/d/1eRkHXYNeHPAsP_ZJIJsyX4fC12lUAi0n/view).

### Skyddade referenser
| ROM | Funktion | SHA-256 (NTSC F6, 16 384 byte) | Auktoritet / identitet |
|---|---|---|---|
| I_MINT_LANE | Aktuell testkandidat | `9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde` | S01; tre byte från I_MINT |
| I_MINT | Omedelbar fallback | `c41086b4911f3ab9ad26437a8c810b027dc723ef9a0ef221ce770740c8bdab7f` | [S06 – MAIN adoption](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7522986820) |
| E1E | Historisk tekniskt accepterad fallback | `8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b` | [S07 – E1E acceptans](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7258127169); source `fa385d6e0305617c3cde27898a1934daf0b956a3` |
| E1D | Fryst äldre produkt-/ART-referens | `37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28` | [S08 – E1D freeze](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7256289047); `8d148ba71b1b0721105506314d11e62ed9c4ce01` |
| LATE_RAMP | Experimentell, inte integrerad | `933620520161c4d59b1ca014bd17be5b4463c095d1181bcb04dfd35c3c5ff94a` | [S09 – BALANCE-verifiering](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7458434195); ingen svårighetsökning |

I_MINT är exakt 38 ändrade grafikbyte från E1E (bankdiff 0/34/4/0). I_MINT_LANE är exakt tre ändrade kernelbyte från I_MINT (bank1 F431 A5→A6, F433 C9→E0, F438 9A→9C), totalt 41 mot E1E (0/37/4/0). Ingen annan förändring. TABLE_EQUIV är reserv och får inte integreras utan separat beslut. Historiska RC4 NTSC/PAL och alla tidigare brancher bevaras; RC4 PAL är inte PAL-validering av I_MINT_LANE.

## 3. Spelregler och bevarad design
Fiskar, bomber och sällsynt bonusbläckfisk färdas från vänster till höger. UP/DOWN väljer aktiv slussbana; FIRE växlar vald ports permanenta tillstånd en gång per tryck, före eventuell samtidig rörelse. Öppen port för fisk (+100), stängd port för bomb (+25); fel obligatorisk port kostar ett liv. Bonusbläckfisk genom öppen port ger +250; missad bonus kostar inte liv. Tre liv vid start; Classic startar nivå 1 med två banor (tredje på nivå 2, fjärde på nivå 3), Expert nivå 7 med fyra. Ren runda +500; ren runda på nivå delbar med fyra ger extraliv upp till tre. SELECT ändrar variant utanför aktivt spel, RESET startar vald variant, ny FIRE startar/omstartar. Sessionsrekord BEST bevaras över RESET, inte strömavbrott. Nivåtak 255, poängtak 999999. Läs faktisk ROM-källa och [S10 – slutlig spelbarhetsrapport](https://github.com/Odourman/SLUICE-PANIC/blob/934cd26688213ad3cee0665864c46af039051eca/pachinko/imint-lane-final-playability/FINAL_REPORT.md) för detaljer och testomfattning; äldre RC4-design är inte aktuell manual.

Sex fiskfärger, fyra vattenteman, svarta bomber med grå stubin, rosa/lila bonus, vit slussvakt, förbättrad FIRE START-säkerhetsmarginal. Röd fiskträff och stor gul bombexplosion; kontrollera exakta tillstånd mot aktuell källa/video vid manualarbete. Ingen ny grafik, ljud- eller balansändring auktoriserad. Aktuell ROM behåller E1E:s spelbalans.

## 4. Source ID Registry – teknisk och diagnostisk evidens
| ID | Beslut, källa eller arkiv | Status / funktion |
|---|---|---|
| S11 | [RESEARCH – accepterad rådgivning](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7494690463); [researchpaket](https://drive.google.com/file/d/1Ygu0DiVHRBkQ1Ccqli1coqVbKEOC5ICK/view) | Avslutad. VISUAL/LANE implementerade via separata beslut. TABLE_EQUIV ej integrerad. |
| S12 | [GRAPHICS II – I_MINT designval](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7496366909) | Accepterad design; kontrastkvotens worst case 1,406→3,545, 22/52 individuella par sämre. |
| S13 | [Adopterad I_MINT-byggkälla](https://github.com/Odourman/SLUICE-PANIC/tree/dbc967f484f83f2a05f2a5d2c974bac3db788eab), [slutlig oberoende byggverifiering](https://drive.google.com/file/d/1cV_ktxZ7pl5KEOEgJY8EAchHm4zJw2DJ/view) | v3, kvalificerade lokala/CI-profiler. ZIP SHA `acb64a887a8836bad9f24f844be800e1455dfedba3c8ad19b571c130dac1a17c`, 153 manifestposter. |
| S14 | [Adopterad LANE-byggkälla](https://github.com/Odourman/SLUICE-PANIC/tree/7e5ed500cdc02707ce32974432b17a9e5efe2867), [korrigeringsdokument](https://github.com/Odourman/SLUICE-PANIC/tree/99ea1b87adc7cc3eb1c66facb72d9774c0152681/health/imint-lane/listing-closure) | Exakt kvalificerad lokal derivatväg; ingen ny CI/consumerarkitektur. |
| S15 | [Oberoende LANE-runtime](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7531202604), [runtimearkiv](https://drive.google.com/file/d/1wxXHe397EUNylHMhTVkwzFt81nnOP04n/view) | Runtime PASS_WITH_LIMITATIONS, historiskt formellt FAIL avsåg listingbevis. ZIP SHA `26c1e3086b7f2c9bed08560151fd75eff42a8a7a3cb0b275c450e73f8644cee9`, 879 manifestposter. |
| S16 | [Slutlig oberoende listingclosure](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7535225737), [verifieringspaket](https://drive.google.com/file/d/1VP5gB_mCJ8ykyxFhNPqPJuqJHsB07Z8e/view) | PASS 5/5, LANE-BUILD-001 stängt genom S01. ZIP SHA `6edcffa239a5b94655f16b4d52be76fe39644cab22557be0c2ecdd6a62f694e4`, 924 manifestposter. |
| S17 | [PACHINKO – slutlig diagnostik](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7543179558), [slutpaket](https://drive.google.com/file/d/1_2QbQ7Bh8DJDM-YOIRkSHic8LEzC25E8/view) | PASS_WITH_LIMITATIONS, accepterat genom S02. ZIP SHA `828a7f0e78e40d5e0c21b08f3392182051693fe3f0a61bf5f5753042e3c06a9c`, 157 manifestposter. |
| S18 | [Historisk E1E-täckningsclosure](https://github.com/Odourman/SLUICE-PANIC/issues/10#issuecomment-7437143874) | Tidigare 1 014 000 aktiva E1E-frames och kompletterande testning; inte nya LANE-frames. |
| S19 | [Svenskt acceptansprotokoll i GitHub](https://github.com/Odourman/SLUICE-PANIC/blob/934cd26688213ad3cee0665864c46af039051eca/pachinko/imint-lane-final-playability/HUMAN_ACCEPTANCE_SV.md) | Aktuell användaruppgift, inte genomfört test. |
| S20 | [Gemensam ATARI2600 TOOLCHAIN](https://drive.google.com/drive/folders/1Kk5e-WePyS9Abz8On0nRBGpcWVuBvh4F), [godkänd ZIP](https://drive.google.com/file/d/1ynafxW-TcJlP6iwzGXKZRqyXzIQ43mb7/view), [X11-helper](https://drive.google.com/file/d/1gRmPef2MdPmMY-9YrJYJRSOFPG-vaeNC/view) | Kit SHA `b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b`. DASM 2.20.14.1, Stella 6.7.1, Gopher 0.55.0 i kvalificerad evidens. Kontrollera aktuell godkänd version vid nästa tekniska arbete. |

## 5. Risker och testgränser
- IMINT-BUILD-001, IMINT-BUILD-002, IMINT-BUILD-003 och LANE-BUILD-001: CLOSED_VERIFIED_BOUNDED. SP-VER-011: CLOSED_BOUNDED. Kvalificerade byggprofiler, deterministiskt assemblerformat och betrodd byggvärd; ingen universell OS-attestering.
- Kernel 76→74 cykler global villkorad gräns; lokal lane 76→73. Faktiskt samplad TIA/WSYNC, grafik, RAM, ljud och spelbeteende godkända inom omfattning. Tid flyttas till WSYNC, inte automatiskt overscan-budget. Ingen all-state eller fysisk garanti.
- Slutlig PACHINKO: sex bildbaserade syntetiska sessioner, 14 400 callbacks / 13 685 aktiva. Classic nivå 6 med noll förluster i alla tre profiler. Expert nivå 19/12/11 med 0/5/9 förluster. Faktisk observationsålder 13/19/25 frames och handlingsintervall 8/12/16. Resultaten är inte human acceptans. Fyra förlustvittnen kunde undvikas av alternativa lagliga inputs, men sista alternativ 1 eller 4 frames före förlust är inte bevis för mänsklig rättvisa.
- Central maskinell klassificering fisk/bomb/bonus 2 495/2 495 observationer; port 4 402/4 420, keeper 1 236/1 236, tom kanal 1 363/1 390. Inte full HUD/överlappning eller mänsklig perception. Modellbeskärning upp till 8 pixlar/sida bevarar FIRE START. Röd träffeffekt relativt låg luminanskontrast, OPEN_HUMAN. Ingen spekulativ färgändring.
- Nya Gopher-controllerprov endast partiella (debuggerproblem); tidigare kvalificerad exakt hashbunden Gopher-evidens kvar. Faktiska original Atari/RetroN77, CRT/overscan, elektriska motsatta riktningar och PAL för slutkandidaten NOT_RUN. Human fun/control/fairness/listening NOT_RUN. Inga nya bekräftade materiella produktfel i slutdiagnostiken.

## 6. Roller, arbetsgrindar och nästa steg
| Roll/område | Status |
|---|---|
| RESEARCH, GRAPHICS II, ROM DEVELOPMENT, BALANCE LAB II | CLOSED / ON_DEMAND_STANDBY |
| HEALTH III, VERIFICATION II, PACHINKO II | CLOSED / ON_DEMAND_STANDBY |
| MAIN II | ACTIVE – slutacceptans och projektkoordinering |
| Mänsklig acceptans | PENDING – exakt I_MINT_LANE, spela gärna 10–15 minuter, båda lägena, ingen nivågräns |
| Fysisk acceptans | NOT_RUN – separat om hårdvara finns, ingen falsk kompatibilitetsgaranti |
| ART / PACKAGING / MANUAL | E1D-referens bevarad; slutlig uppdatering till I_MINT_LANE inväntar separat MAIN-beslut efter användaracceptans |
| Slutpaketering / release | Ej auktoriserad; beslut separat efter acceptans och materialgranskning |

Gör ingen ny generell teknisk kampanj. Vid faktiskt spelproblem: triagera och reproducera mot exakt ROM innan MAIN avgränsar eventuell reparation och oberoende verifiering. Vid godkänd användaracceptans: MAIN fastställer produktval, auktoriserar slutlig ART/manual/label/box och först därefter eventuell paketering/release. Ingen påbörjad PAL, TABLE_EQUIV, LATE_RAMP-integration eller officiell E1F.

## 7. Synkroniseringens avgränsning
Vid denna dokumentuppdatering lästes aktuella GitHub-beslut, live brancher, slutlig PACHINKO-handoff och Drive-identiteter. Lokalt tillgängliga slutpaket SHA-256/CRC och 157, 924, 879 respektive 153 manifestposter kontrollerades på nytt. Slutlig ROM och gameplayvideo matchar PACHINKO-paketets faktiska filer och Drive SHA-256. Inga nya native byggen, emulatorer, fysiska eller mänskliga tester har genomförts för denna administrativa synkronisering. Inga gamla artefakter behöver laddas upp på nytt när befintliga Drive-filer redan matchar. Detta källregister ändrar inte status utöver S01/S02.
