# Echte Experimentausführung

Die Website legt Jobs in Supabase an. Die Python-Skripte werden ausschließlich von einem separaten Worker mit Zugriff auf die Qwen-Gewichte ausgeführt. Die Groq-API führt diese Experimente ausdrücklich nicht aus.

## Worker auf dem Forschungsrechner starten

1. Repository auf dem Rechner mit den Modellgewichten auschecken.
2. Python 3.11 und die Pakete aus `requirements-worker.txt` installieren.
3. Umgebungsvariablen setzen:
   - `SUPABASE_URL`: Projekt-URL von KDS-AI-v1
   - `SUPABASE_SERVICE_ROLE_KEY`: Supabase Service-Role-Key (niemals in GitHub, Browser oder Chat posten)
   - `HF_HOME`: lokaler Hugging-Face-Cache mit Qwen-Gewichten
   - `JLENS_DIR`: Verzeichnis mit den vortrainierten J-Lens-Dateien (für Experimente, die J-Lens verwenden)
4. `python worker.py` starten und laufen lassen. Die Website legt danach echte Jobs an; der Worker führt das originale Python-Skript aus. Die Website kann dann Jobs einreihen und deren Status abrufen.

## Grenzen / aktueller Stand

- Die Skripte werden unverändert und als echte Python-Prozesse ausgeführt; Ergebnisse landen in den jeweiligen `runs/exp*`-Verzeichnissen.
- Die Modell- und J-Lens-Pfade sind jetzt über `HF_HOME` und `JLENS_DIR` konfigurierbar. Für die Experimente müssen die jeweiligen Qwen-Gewichte und J-Lens-Dateien lokal vorhanden sein.
- Ein Job kann nur starten, wenn ein Worker online ist. Die bestehenden Skripte setzen MPS voraus; ein normaler Linux-/CPU-Worker oder der beigefügte Docker-Container ist dafür nicht geeignet. Ein 4B-Modell benötigt ausreichend Unified Memory; die 14B-Transportvariante ist besonders speicherintensiv.
- Die Parameter der ursprünglichen Skripte sind derzeit im Code festgelegt; die Weboberfläche startet deren dokumentierte Standardläufe. Parameterisierung folgt erst nach einer sauberen Vereinheitlichung der einzelnen Versuchsprotokolle.
- Die API-Queue ist kein öffentlicher Python-Executor. Der Worker akzeptiert ausschließlich die fest definierte Experiment-Allowlist.
