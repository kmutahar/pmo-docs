#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder, keeps its finished decision log, drops its Arabic translation, enables
# the invented language xx and adds an xx translation with two deliberate faults: the Summary table has one
# row fewer and the date of DEC-001 differs by one digit. The source_hash is the body hash of the original
# (tests/test_eval_translation_parity.py fails when an Acme change moves it). No Python, no network.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
rm -f "pmo/documents/Decision log.ar.md"
sed -i.bak '/^languages:/,$d' pmo/config.yaml && rm -f pmo/config.yaml.bak
cat >> pmo/config.yaml <<'EOT'

languages:
  draft: en
  translations: [xx]
  en: { label: EN, dir: ltr }
  xx: { label: XX, dir: rtl }
EOT
cat > "pmo/documents/Decision log.xx.md" <<'EOT'
---
title: Decision log - Acme Portal
type: decision-log
project: Acme Portal
manager: Sam Example
template_version: 1
status: draft
last_updated: '2026-03-15'
lang: xx
dir: rtl
translation_of: Decision log.md
source_hash: "01a627b2"
---

# Decisioba log - Acme Portal

## Sumariox
| ID | Decisioba | Statux | Datox | Decidat per |
|---|---|---|---|---|
| DEC-001 | Livrar omni die jovis | acceptato | 2026-02-12 | sam |

## Decisiobaes
### DEC-002 - Hostar sur nubia
- **Statux:** proposito - **Datox:** 2026-03-09 - **Decidat per:** sam
- **Contexto:** Besoing hospitatione barata
- **Decisioba:** Usar computum nubis
- **Optiones consideratas:** partito, proprio
- **Consequentias:** Costo minor
- **Supersedex et relato:** DEC-001

### DEC-001 - Usar livrationes hebdomadales
- **Statux:** acceptato - **Datox:** 2026-02-13 - **Decidat per:** sam
- **Contexto:** Equipa vol livraison constante
- **Decisioba:** Livrar omni die jovis
- **Optiones consideratas:** hebdomadal, mensual
- **Consequentias:** Mutationes minores
- **Supersedex et relato:** nulla

## Questiones apertas
- Nulla ancora.
EOT
