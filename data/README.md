# Datos de Cibertriaje

Esta carpeta guarda los datos **solo en local**. El `.gitignore` excluye todo `data/` salvo este archivo, así que ningún dataset se sube a GitHub.

Los archivos originales se descargan en `data/raw/<fuente>/<revisión>/`, siempre con una versión fijada, y **no se modifican**: los notebooks solo los leen.

## Fuentes descargadas

Fecha de descarga: **2026-10-25T02:13:30Z** (UTC).

| Fuente | Revisión fijada | Origen | Licencia declarada |
|---|---|---|---|
| Open-MalSec (`tegridydev/open-malsec`), release v2.0 según `MANIFEST.json` | commit `df0418369096daa255a172f591a32927b1fcfb90` | https://huggingface.co/datasets/tegridydev/open-malsec | MIT, según la ficha del dataset. El repositorio **no incluye** un archivo LICENSE |
| VERIS Community Database (`vz-risk/VCDB`) | commit `f6f98c00f66ab35f5b49977a5852ce94a5bb31d1` | https://github.com/vz-risk/VCDB | CC BY-SA 4.0 (`LICENSE.txt`) |

### Por qué se descargó `vcdb.json.zip` y no el repositorio completo

- La API de GitHub informa un tamaño de repositorio de 1.648.085 KB, que incluye el historial.
- `data/joined/vcdb.json.zip` (4.631.957 bytes) es la versión unida que publica VCDB. Según `data/json/README`, se construye a partir de `validated` y `overridden`.
- Su último cambio está en el commit `732aaa9` (2026-07-31), el mismo que el último cambio de `data/json/validated`.
- Según `NOTE.txt`, el archivo unido **excluye unas 5.000 brechas repetitivas de tipo web skimmer**, para no sesgar el conjunto.
- **Discrepancia pendiente:** el archivo unido contiene 10.047 registros y `data/json/validated` tiene 10.597 archivos según la API de GitHub. La diferencia no está explicada en la documentación revisada.

## Archivos y SHA-256

Los SHA-256 de Open-MalSec coinciden además con los que declara su propio `MANIFEST.json` (ver `notebooks/01_eda/02_auditoria_fuentes.ipynb`).

### `raw/open-malsec/df0418369096daa255a172f591a32927b1fcfb90/`

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| MANIFEST.json | 14441 | 109a62895f61b9e961fa529effa0644dd44ebefa78ffd9a551042b6ec2f5927d |
| QUALITY_REPORT.md | 3308 | 447aa7d71b3b805d4f043a4a99aa702c63a06df0aa1fbf9f24abc1c3a26e576a |
| README.md | 9123 | 2975dd8bda655ee6cc81ebe2705f87ca682b5b559ed5d0593aba5cc4c5ef1c36 |
| ai-agents-social-phishing.json | 44975 | 1c0e6853c1282860afcd6b91acb05d2f81d054b4df68c6bd6f3cbef07b7313d9 |
| ai-llm-security-threats.json | 84628 | f96dbc867e628dd9d97d484e452ac1db885b05bcfbbcd1f5e274133b27e291b4 |
| botnet-ddos-misc.json | 55930 | ed5d5f825dc62f54bc1d67a32597b7e0f3b753b1a43ae69e873843011ddecd54 |
| ceo-hr-phish-invoice-scam.json | 50446 | 66b8746745fb5ca7135e21bc89f709394ef10a1f51f155fde2117080c5f07093 |
| cloud-saas-identity-attacks.json | 85988 | 978afd359a6aac669dad9f8e01bd9855eff4c1bcbaca362fb35ff423aa521289 |
| common-malware-vectors.json | 51934 | b6bcbb888a9a9ddb45a04cb8e50d340105e350fd48899227879c5e45925400f0 |
| defi-meme-crypto-token-scams.json | 98400 | 88f21f8071e37097273f7df8356297db774454186e7e895b3a50cbfb5fc95119 |
| discord-social-engineering.json | 100571 | 790db9df8ef3388333f4ff8a06ba90adad92e1133715e004ca8c4287bff15c51 |
| facebook-romance-scams.json | 100140 | 1e8de994f4dc88285520370bf46c1476b9660471fd146e55c541b33793710f0c |
| iot-ot-ics-threats.json | 85222 | 373e8fd0b992a0f722910b295897bde955a9176bd87fe87061a964c275499405 |
| living-off-the-land-lotl.json | 83938 | f8fe33b822766e755128ec76fb7c863e428aa25ab457a7e0b527125afbe125ce |
| mobile-threats-detection.json | 98701 | 79eb413a56dac6aa511fdc4bd788076b5629b68a32b54f83d6fc46f9eec81d3b |
| onlyfans-subscription-fake-scams.json | 97828 | 3f1512669216184b6b8bcf22691d638e52726398ea83cb5f82c22f82904b935d |
| phishing-email-inbound.json | 97445 | d6d3307f0c4bfb9b5a4d23db8ff80d10c1899fd3ee902ae7d431f312c7a58877 |
| ransomware-as-a-service-raas.json | 100168 | ba71934132ee00ea290c4540a3af5e2c80bfc75276395e0ac9c52caa56bb86db |
| ransomware-cases.json | 101870 | 62ff85767fd3e3e79c767aec8976b660afc8741a3728e52ab7bf2aa042a8742b |
| runescape-wow-diablo-mmo-scams.json | 97358 | cb55e4cf8b4eef34c772bb2be8fe4cc6912eab1121de69e8aea6e23663931840 |
| secrets-tokens-credential-exposure.json | 83377 | b705f290056c1cbd97b35399df0922fa07ee8ae1c1f0be6f56a76332dba8356d |
| software-supply-chain-devsecops.json | 86858 | 57212c38fbe9b1add6cc7dd07ef2a2d6cd74ff7e417ec50738a88682f0be4497 |
| web-api-attacks.json | 82453 | 01897c8ffdce12d808db42f318a0600cf479c0caaa3c6ad192974e44472e67ea |

### `raw/vcdb/f6f98c00f66ab35f5b49977a5852ce94a5bb31d1/`

| Archivo | Ruta en el repositorio | Bytes | SHA-256 |
|---|---|---:|---|
| LICENSE.txt | `LICENSE.txt` | 14107 | 55c550adb50e82c87f8aeb6706b6b778e8657cf49593167c9d2bfbc270323182 |
| README.md | `README.md` | 6681 | bc004a3ad4f248c7276a1d887e38c6289184d997374113f924217b69c5e939f9 |
| NOTE.txt | `data/joined/NOTE.txt` | 406 | e75a7de78d4e7e560135602375a8ef07a1113385e8240615b2b83a5dc22b4902 |
| vcdb.json.zip | `data/joined/vcdb.json.zip` | 4631957 | e4be5dd432ccfad16520a6b60dd83e9d47c63b0f3352c26c4d43a5dd774c32c0 |

## Cómo reproducir la descarga

Solo hacen falta `curl` y `sha256sum`; no se instala ningún paquete. Los comandos se ejecutan desde la raíz del repositorio.

```bash
OM=df0418369096daa255a172f591a32927b1fcfb90
VC=f6f98c00f66ab35f5b49977a5852ce94a5bb31d1
mkdir -p "data/raw/open-malsec/$OM" "data/raw/vcdb/$VC"

for f in README.md QUALITY_REPORT.md MANIFEST.json ai-agents-social-phishing.json ai-llm-security-threats.json \
         botnet-ddos-misc.json ceo-hr-phish-invoice-scam.json cloud-saas-identity-attacks.json \
         common-malware-vectors.json defi-meme-crypto-token-scams.json discord-social-engineering.json \
         facebook-romance-scams.json iot-ot-ics-threats.json living-off-the-land-lotl.json \
         mobile-threats-detection.json onlyfans-subscription-fake-scams.json phishing-email-inbound.json \
         ransomware-as-a-service-raas.json ransomware-cases.json runescape-wow-diablo-mmo-scams.json \
         secrets-tokens-credential-exposure.json software-supply-chain-devsecops.json web-api-attacks.json; do
  curl -sfL -o "data/raw/open-malsec/$OM/$f" "https://huggingface.co/datasets/tegridydev/open-malsec/resolve/$OM/$f"
done

for f in LICENSE.txt README.md data/joined/NOTE.txt data/joined/vcdb.json.zip; do
  curl -sfL -o "data/raw/vcdb/$VC/$(basename "$f")" "https://raw.githubusercontent.com/vz-risk/VCDB/$VC/$f"
done

sha256sum data/raw/open-malsec/*/* data/raw/vcdb/*/*
```

El notebook `notebooks/01_eda/02_auditoria_fuentes.ipynb` vuelve a verificar todos los SHA-256 antes de analizar los datos.

## Condiciones de uso adoptadas en el proyecto

- **No se redistribuyen** los datos originales ni los derivados.
- **VCDB (CC BY-SA 4.0):**
  - si en algún momento se publicara un subconjunto derivado, debería llevar la misma licencia y la atribución correspondiente;
  - en el proyecto se usa **solo para evaluar**: no se usa para entrenar ni en los prompts de generación de datos sintéticos;
  - no se publican sus textos; solo identificadores (`incident_id`) y el código que reconstruye el conjunto.
- **Open-MalSec (MIT declarada):** al redistribuir, corresponde citar el dataset (autor `tegridydev`, commit fijado) e incluir el texto de la licencia MIT.
- Estas condiciones son decisiones del proyecto. **No constituyen asesoramiento legal.**
