![RGL Backup Inspector](docs/banner.svg)

# RGL Backup Inspector
[English](README.md) · [Licencja MIT](LICENSE)

Narzędzie tylko do odczytu, korelujące metadane snapshotu Restic z ostatnim wykonaniem usługi systemd. Istnienie snapshotu nie wystarcza: częściowa kopia z kodem 3 nie jest sukcesem.

![Model dowodowy](docs/evidence.svg)

    restic snapshots --json > snapshots.json
    python3 backup_inspector.py --snapshots snapshots.json --service example-backup.service --host example-host --tag daily --path /example

Podstaw własną nazwę hosta, usługi, tag i oczekiwane ścieżki. Wymaga Linux, Python 3.9+, Restic oraz systemd. Flaga --user pozwala użyć bieżącego menedżera usług użytkownika. Nie przechowuje hasła repozytorium.

CORRELATED oznacza zgodność metadanych i okna udanego wykonania. FAILED – błąd usługi, MISMATCH – rozbieżność, STALE – przekroczony wiek, UNKNOWN – brak wiarygodnych danych, RUNNING – brak zakończenia. To nie jest test integralności ani przywracania danych; przywracanie należy sprawdzić osobno. Korelacja nie dowodzi kryptograficznie związku snapshotu z procesem.

    python3 -m unittest -v

Nie udostępniaj rzeczywistych eksportów snapshotów, ponieważ zawierają prywatne ścieżki.
