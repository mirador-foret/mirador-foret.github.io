# Prévient le propriétaire quand un petit mot attend son accord. Le message ne contient ni prénom ni texte.
import json, os, subprocess, urllib.request
KEY = "AIzaSyB_jV6M64TWqUPWZmAPOhw6o20vKcFlTX0"
URL = f"https://firestore.googleapis.com/v1/projects/mirador-foret/databases/(default)/documents/alertes?pageSize=300&key={KEY}"
SUJET = "mirador-petits-mots-7392"
r = subprocess.run(["gh", "run", "list", "--workflow", "prevenir.yml", "--status", "success", "--limit", "1", "--json", "createdAt", "--jq", ".[0].createdAt // \"\""], capture_output=True, text=True)
depuis = r.stdout.strip()
docs = json.load(urllib.request.urlopen(URL, timeout=30)).get("documents", [])
neufs = [d["fields"]["video"]["stringValue"] for d in docs if d["fields"]["le"]["timestampValue"][:19] > depuis[:19]]
print(len(docs), "en attente,", len(neufs), "depuis", depuis or "toujours")
if neufs:
    j = json.load(open("data.json")); cams = {c["id"]: c.get("name", "") for c in j["cams"]}
    noms = {p["id"]: f'{p["animal"]}, {cams.get(p["cam"], "")}' for p in j["passages"]}
    v = list(dict.fromkeys(noms.get(x, "une vidéo") for x in neufs))[:3]
    titre = "Nouveau petit mot sur Mirador" if len(neufs) == 1 else f"{len(neufs)} nouveaux petits mots sur Mirador"
    corps = "Sous : " + " ; ".join(v) + ". Touche pour le lire."
    page = "https://mirador-foret.github.io/moi.html"
    try:
        q = urllib.request.Request("https://ntfy.sh/", json.dumps({"topic": SUJET, "title": titre, "message": corps, "click": page, "tags": ["speech_balloon"], "priority": 4}).encode(), {"Content-Type": "application/json"})
        print("ntfy", urllib.request.urlopen(q, timeout=30).status)
    except Exception as e:
        print("ntfy refuse :", e)
        subprocess.run(["gh", "issue", "create", "--title", titre, "--body", f"@mirador-foret {corps}\n\n{page}"], check=True)
