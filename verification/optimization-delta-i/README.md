# Independent optimization delta I – evidence delivery

PASS_WITH_LIMITATIONS / RETAIN_I_MINT_LANE. See FINAL_REPORT.md. No product changes.

Complete verified Drive ZIP: https://drive.google.com/file/d/15J1yoySbbcL2NgmVXCrm9nLQFwjhGPMG/view (6732141 bytes; SHA-256 d4a57152e64fccde9c3c7839199e38ccfa7a62f51c5395ee883779c1ba05f5d1; 565 manifest entries; manifest SHA-256 27f11c8a548952e9134d6aba856ed1c454ef167f7717e0780db5c7068b03662c).

GitHub transfer of a single ZIP hit a transport error. All exact archive bytes are published in seven binary parts. From the evidence directory:

```sh
sha256sum -c PART_SHA256SUMS.txt
cat evidence.zip.part-0[0-6] > evidence.zip
sha256sum evidence.zip
unzip -t evidence.zip
mkdir extracted
unzip -q evidence.zip -d extracted
(cd extracted && sha256sum -c SHA256SUMS.txt)
```

Expected SHA-256 of reconstructed ZIP: d4a57152e64fccde9c3c7839199e38ccfa7a62f51c5395ee883779c1ba05f5d1. Full report, reproduction scripts, raw outputs and matrix inside archive. GitHub report blob matches the exact Drive report, SHA-256 2ae0fcedae3daed29a053e3ef098b7af520517646f65d0c28d5b8af059aaed6d.
