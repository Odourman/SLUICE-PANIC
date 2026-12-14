# HEALTH IV — checkpoint, inte slutrapport

Disposition: FINAL_HEALTH_AUDIT_INCONCLUSIVE / INCOMPLETE. Hela arbetsordern återstår. Inga produktändringar eller godkännanden.

## Genomfört i denna session
- MAIN-auktorisation issue #10 kommentar 7715219914 läst; separat auditmandat, kandidatlås och begränsningar bekräftade.
- Kandidat nedladdad från Drive och faktiskt SHA-256-kontrollerad: 16384 byte, 9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde.
- Toolchain-ZIP nedladdad, SHA-256 b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b. Kitets SHA256SUMS-kontroll körd.
- Oberoende listingclosure-ZIP nedladdad, SHA-256 6edcffa239a5b94655f16b4d52be76fe39644cab22557be0c2ecdd6a62f694e4; ZIP CRC-kontroll genomförd. Dess kandidat-ROM är byteidentisk med Drive-ROM.
- De fyra arkiverade genererade källfilerna correction/candidate/a/bank{0..3}.asm har assemblerats på nytt med kitets native DASM, -f3 -DTV=0. Varje ny bank jämfördes byte för byte med arkiverad bank. Den sammanfogade ROM:en är byteidentisk med den nedladdade referensen och har samma SHA-256. Detta är inte ett rent fullständigt generator-till-ROM-bygge.
- Kandidatvalidatorns Git-blob beräknad till 1043a5e5704950f56f8d40f1752447bdde6a1fc4, i enlighet med källregistret.

| Bank | SHA-256 |
|---|---|
| 0 | 01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924 |
| 1 | 1fa126407ec71491c6dc41c1636351aa97101f0817da79f0d28abe139b869a53 |
| 2 | 14896dbdb3e8046c1ec981afff3e373d7ea2b96a495db35655ee055a34bcdba1 |
| 3 | 6af5badcc9beb5286a3a279c72dc62a830879cdb93ac77c112cc9b9464d88fd7 |

## Öppet
- Xvfb och xvfb-run saknas; xauth finns. SMOKE_PASS har inte uppnåtts i denna session. Återställ värdberoenden och använd officiell X11-helper. Historisk smoke är inte ett nytt pass.
- Fullständigt byggförsök med build_imint.py avvisades på Python-profilkontroll. Tillgänglig Python 3.13.5 har annan sys.version-byggsträng än den i det arkiverade kvalificerade lokala kvittot. Ändra inte validatorn; återställ kvalificerad profil eller använd godkänd CI-profil och dokumentera utfallet.
- Direkt git clone misslyckades med lokal TLS-certifikatkedja. GitHub-connectorn kunde läsa commit och skapa denna separata branch.
- Manifestkontroll i fel extraktionsrot resulterade i saknade sökvägar och får inte räknas som godkänd manifestkontroll. Kontrollera korrekt paketeringslayout och samtliga poster.
- Ingen ny emulator-, gameplay-, timing-, RAM-, stack-, RNG-, ljud- eller fullständig kontrollflödesrevision har genomförts. Ingen produktdefekt eller frånvaro av produktdefekt kan därmed fastställas.
- Slutrapport, riktade tester, full täckningsmatris, komplett evidenspaket, Drive-publicering och återläsning återstår. Ingen oberoende verification signoff och ingen release rekommenderas genom denna checkpoint.

Fortsätt hela den officiella arbetsordern utan att förväxla kontrollpunkten med slutleverans. Behåll I_MINT_LANE och tidigare beslut oförändrade.
