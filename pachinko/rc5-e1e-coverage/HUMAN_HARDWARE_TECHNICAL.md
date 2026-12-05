# FISH SLUICE! – tekniskt acceptansprotokoll
Status: NOT_RUN – protokoll för användaren, inte fysisk eller mänsklig testbevisning.

## Identitet och miljö
- E1E build commit fa385d6e0305617c3cde27898a1934daf0b956a3, SHA-256 8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b, 16384 byte NTSC standard F6. E1D commit 8d148ba71b1b0721105506314d11e62ed9c4ce01, SHA-256 37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28. Behåll E1D oförändrad.
- Verifiera den faktiska ROM-filen på datorn med SHA-256 före överföring. Om cartridge/flash används, redovisa hur dess innehåll verifierats; anta inte identitet om det inte går att läsa tillbaka.
- Enhetsmodell, revision, firmware/emulatorversion, cartridge/flash, TV-modell, signalväg, bildläge, aspect ratio/skalning, eventuella filter, ljudvolym, kontrolltyp. För RetroN 77: ange firmware och Stella-version om känd, inte antagen. Originalhårdvara testas endast om faktisk lämplig F6 cartridge och NTSC-miljö finns.

## Testmatris (fyll per faktisk enhet)
| ID | Prov | Förväntat | PASS/FAIL/NOT_RUN | Evidens |
|---|---|---|---|---|
| H01 | 3 kallstarter | Stabil titel, inga uppstartslås | | |
| H02 | Normal bild, 4:3/alternativ TV-skalning | Alla titeltecken synliga; dokumentera eventuell overscan | | |
| H03 | Classic, 10 minuter | Regelrätt spel, 3 startliv, +100 fisk/+25 bomb | | |
| H04 | Expert, 10 minuter | Startnivå 7, fyra kanaler, högre belastning | | |
| H05 | Fiskfärger och bonus | Blå fisk urskiljs mot blått vatten; lila bonus kan identifieras på form | | |
| H06 | Joystick UP/DOWN, snabba riktningar | Rätt vald kanal; ingen oavsiktlig dubbelrörelse | | |
| H07 | FIRE kort/hållen och release | En växling per ny press; respons förutsägbar | | |
| H08 | Bonus öppen/stängd port | +250 respektive ingen påföljd; inget obligatoriskt utfall | | |
| H09 | Lokal fiskträff, stängd bomb, insläppt bomb | Röd liten effekt, gul stor explosion, passage före explosion | | |
| H10 | Omgång och extraliv | Åtta obligatoriska utfall; felfri omgång +500; extraliv enligt aktuell regel | | |
| H11 | Terminal förlust + held FIRE | Kollaps ca 1,6 s; ingen omstart utan färsk FIRE; slutpoäng/BEST kvar | | |
| H12 | SELECT efter Game Over, RESET under spel | Modebyte respektive initierat nytt spel; sessionsrekord kvar | | |
| H13 | 90 s titel/Game Over idle, återuppta | Stabil bild, normal omstart | | |
| H14 | Ljud, input + utfall samtidigt | Båda ljudfunktionerna, inget fastnat ljud, normal avslutning | | |
| H15 | Längre sammanhängande aktivt spel | Inga synliga/hörbara låsningar eller ovanliga avbrott | | |
| H16 | Subjektiv spelupplevelse | Betygsätt läsbarhet, kontrollrespons, svårighetsgrad, rättvisa och spelglädje 1–5 | | |
| H17 | Elektrisk UP+DOWN | Endast om säker faktisk pin-/kontrolltestutrustning finns; vanlig joystick ska inte modifieras | | |

## Dokumentation
För varje FAIL: ROM-hash, enhet, tidpunkt, mode, nivå, poäng, liv, inputs, hur ofta felet uppstår, skärmfoto/video med ljud om möjligt, kontroll på emulator/E1D endast vid behov. Uppskattad ljudfördröjning/lagg ska märkas subjektiv om inte mätt. Ingen riskfylld elektrisk manipulation av kontroll eller konsol. PAL ingår inte. Skicka protokollet till MAIN, som fattar separat produkt- och releasebeslut.
